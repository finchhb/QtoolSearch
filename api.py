"""
FastAPI endpoints for QtoolSearch v5 - Qtool.ru branded interface.
Provides /api/parse-file, /api/search (single + batch), /api/export-xlsx, /api/search/refine
"""
import sys
import logging
from pathlib import Path
from typing import Any, Dict, Optional, List, Tuple

from fastapi import FastAPI, File, UploadFile, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Import existing engine and classifier
from src.catalog_search import Query
from src.classifier.classifier import classify
from src.engine import ToolAdvisorEngine
from src.engine_factory import create_engine
from src.exceptions import QtoolSearchError, ValidationError
from src.qtool_search.batch_parser import (
    export_batch_results_to_xlsx,
    format_items_as_numbered_text,
    is_known_qtool_grade,
    parse_multiline_text,
    parse_uploaded_table,
    split_insert_code_and_grade,
)
from src import training

logger = logging.getLogger("qtool.api")


class SearchRequest(BaseModel):
    query: str
    debug: bool = False
    limit: int = 5


class BatchSearchRequest(BaseModel):
    queries: list[str]
    debug: bool = False
    limit: int = 5


class ExportRequest(BaseModel):
    results: list[dict[str, Any]]


# v5: Refine search request for ISO group selection
class RefineSearchRequest(BaseModel):
    base_code: str
    iso_group: str  # P, M, K, N, S, H
    limit: int = 5


class SourceSwitchRequest(BaseModel):
    source: str  # "qtool" | "rinscom" | "both"


class SyncRequest(BaseModel):
    source: str = "all"  # "all" | "qtool" | "rinscom"


class TrainAddRequest(BaseModel):
    query: str
    correct_iso: str = ""
    correct_operation: str = ""
    correct_shape: str = ""
    correct_size: str = ""
    correct_radius: str = ""
    correct_skus: str = ""
    comment: str = ""
    parsed: Optional[Dict[str, Any]] = None


class TrainTestRequest(BaseModel):
    query: str


app = FastAPI(title="QtoolSearch API", version="5.0.0")

# CORS for Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to Streamlit domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------------
# Global exception handlers for unified error responses
# ------------------------------------------------------------------
@app.exception_handler(QtoolSearchError)
async def qtool_search_exception_handler(request, exc: QtoolSearchError):
    status_code = 500
    if exc.code in ("VALIDATION_ERROR", "NOT_FOUND"):
        status_code = 400
    elif exc.code == "RATE_LIMIT":
        status_code = 429
    elif exc.code == "AUTH_ERROR":
        status_code = 401
    elif exc.code == "PERMISSION_ERROR":
        status_code = 403
    return JSONResponse(
        status_code=status_code,
        content=exc.to_dict(),
    )


@app.exception_handler(ValidationError)
async def validation_exception_handler(request, exc: ValidationError):
    return JSONResponse(
        status_code=400,
        content=exc.to_dict(),
    )


# ------------------------------------------------------------------
# Global engine instance
# ------------------------------------------------------------------
engine: Optional[ToolAdvisorEngine] = None


def get_engine() -> ToolAdvisorEngine:
    global engine
    if engine is None:
        engine = create_engine(auto_sync_rinscom=False)
    return engine


def get_insert_prefixes() -> set:
    """Get insert prefixes from the site catalog engine."""
    eng = get_engine()
    site_engine = eng.get_site_engine()
    if site_engine and hasattr(site_engine, '_insert_prefixes'):
        return site_engine._insert_prefixes
    return set()


# ------------------------------------------------------------------
# Shared search helper (deduplicated across single/batch endpoints)
# ------------------------------------------------------------------
def _run_single_search(query_text: str, eng: ToolAdvisorEngine, insert_prefixes: set,
                       limit: int = 5, debug: bool = False) -> Dict[str, Any]:
    """
    Run a single query search and return a standardized result dict.
    Handles classification, Query construction, site search, and ISO grade detection.
    """
    items = parse_multiline_text(query_text)
    if not items:
        return {
            "mode": "single",
            "items": [],
            "total": 0,
            "group": "",
            "sub_category": None,
            "needs_iso_selection": False,
            "base_code": None,
            "trace": None,
        }

    item = items[0]
    classification = classify(item.query)
    q = Query(item.query, insert_prefixes)
    q.family = classification.group
    if classification.category_target:
        q.category_target = classification.category_target
    if classification.attrs_hint:
        q.attrs.update(classification.attrs_hint)
    if classification.inferred_attrs:
        q.attrs.update(classification.inferred_attrs)

    site_engine = eng.get_site_engine()
    if site_engine:
        search_result = site_engine.search(q.text, limit=limit)
    else:
        search_result = {"products": [], "total_found": 0}
    products = search_result.get("products", [])

    # Check for unknown grade and flag needs_iso_selection
    needs_iso_selection = False
    base_code = None
    for p in products:
        if p.get("family") == "insert":
            attrs = p.get("attrs", {})
            query_grade = q.attrs.get("grade")
            if query_grade and attrs.get("grade") and query_grade != attrs.get("grade"):
                base_code, unknown_grade = split_insert_code_and_grade(item.query)
                if unknown_grade and not is_known_qtool_grade(unknown_grade):
                    needs_iso_selection = True
                    break

    return {
        "mode": "single",
        "group": getattr(classification, 'root_group', classification.group),
        "sub_category": classification.category_target.sub_category if classification.category_target else None,
        "items": products,
        "total": search_result.get("total_found", 0),
        "trace": classification.debug_info if debug else None,
        "needs_iso_selection": needs_iso_selection,
        "base_code": base_code,
    }


def _run_batch_queries(queries: List[str], eng: ToolAdvisorEngine, insert_prefixes: set,
                       limit: int = 5, debug: bool = False) -> List[Dict[str, Any]]:
    """Run multiple queries and return standardized batch results."""
    site_engine = eng.get_site_engine()
    batch_results = []

    for idx, query_text in enumerate(queries, 1):
        try:
            classification = classify(query_text)
            q = Query(query_text, insert_prefixes)
            q.family = classification.group
            if classification.category_target:
                q.category_target = classification.category_target
            if classification.attrs_hint:
                q.attrs.update(classification.attrs_hint)
            if classification.inferred_attrs:
                q.attrs.update(classification.inferred_attrs)

            if site_engine:
                search_result = site_engine.search(query_text, limit=limit)
            else:
                search_result = {"products": [], "total_found": 0}
            products = search_result.get("products", [])

            # Check for unknown grade
            needs_iso_selection = False
            base_code = None
            for p in products:
                if p.get("family") == "insert":
                    attrs = p.get("attrs", {})
                    query_grade = q.attrs.get("grade")
                    if query_grade and attrs.get("grade") and query_grade != attrs.get("grade"):
                        base_code, unknown_grade = split_insert_code_and_grade(query_text)
                        if unknown_grade and not is_known_qtool_grade(unknown_grade):
                            needs_iso_selection = True
                            break

            batch_results.append({
                "line_num": idx,
                "raw_query": query_text,
                "qty": None,
                "group": classification.group,
                "sub_category": classification.category_target.sub_category if classification.category_target else None,
                "matches": products,
                "needs_iso_selection": needs_iso_selection,
                "base_code": base_code,
            })
        except Exception as e:
            logger.error(f"Error processing query '{query_text}': {e}")
            batch_results.append({
                "line_num": idx,
                "raw_query": query_text,
                "qty": None,
                "group": "error",
                "sub_category": None,
                "matches": [],
                "needs_iso_selection": False,
                "base_code": None,
                "error": str(e),
            })

    return batch_results


# ------------------------------------------------------------------
# Startup
# ------------------------------------------------------------------
@app.on_event("startup")
async def startup_event():
    """Initialize engine on startup."""
    get_engine()


@app.on_event("startup")
async def startup_sync_all():
    """Автозагрузка всех прайсов на старте (если кэши ещё не собраны)."""
    import os as _os
    eng = get_engine()
    if not _os.path.exists("data/catalog_qtool.csv") and not _os.path.exists("data/catalog_rinscom.csv"):
        try:
            eng.rebuild_both()
        except Exception as e:
            print(f"[startup sync] не удалось автоматически собрать каталоги: {e}")


# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------
@app.get("/healthz")
async def healthz():
    return {"ok": True, "version": "5.0.0"}


@app.get("/api/status")
async def api_status():
    """Get catalog status."""
    eng = get_engine()
    st = eng.get_catalog_stats()
    return {
        "total": st["total"],
        "in_stock": st["in_stock"],
        "by_family": st.get("by_family") or {},
        "source": st.get("active_source"),
        "source_label": st.get("source_label", ""),
    }


@app.post("/api/parse-file")
async def api_parse_file(file: UploadFile = File(...)):
    """Parse uploaded Excel/CSV file and return cleaned items."""
    content = await file.read()
    try:
        items = parse_uploaded_table(content, file.filename or "spec.xlsx")
    except ValueError as e:
        raise ValidationError(str(e))

    return {
        "items": [{"index": i.index, "query": i.query, "qty": i.qty} for i in items],
        "formatted_text": format_items_as_numbered_text(items),
        "total_count": len(items),
    }


@app.post("/api/search")
async def api_search(req: SearchRequest):
    """
    Search endpoint supporting both single and batch queries.
    If query contains multiple lines (2+), processes as batch.
    """
    items = parse_multiline_text(req.query)
    if not items:
        return {"mode": "single", "items": [], "total": 0}

    eng = get_engine()
    insert_prefixes = get_insert_prefixes()

    # Single query
    if len(items) == 1:
        result = _run_single_search(req.query, eng, insert_prefixes,
                                     limit=req.limit, debug=req.debug)
        return result

    # Batch query (2+ lines)
    batch_results = _run_batch_queries(
        [i.query for i in items], eng, insert_prefixes,
        limit=req.limit, debug=req.debug
    )
    # Attach qty from parsed items
    for res, item in zip(batch_results, items):
        res["qty"] = item.qty

    return {"mode": "batch", "results": batch_results}


@app.post("/api/batch-search")
async def api_batch_search(req: BatchSearchRequest):
    """Explicit batch search endpoint with pre-parsed queries."""
    if not req.queries:
        return {"mode": "batch", "results": []}

    eng = get_engine()
    insert_prefixes = get_insert_prefixes()

    batch_results = _run_batch_queries(
        req.queries, eng, insert_prefixes,
        limit=req.limit, debug=req.debug
    )

    return {"mode": "batch", "results": batch_results}


# v5: Refine search endpoint - filter inserts by ISO applicability group
@app.post("/api/search/refine")
async def api_refine_search(req: RefineSearchRequest):
    """Refine insert search by ISO applicability group.

    Filters catalog inserts matching base_code by ISO group (P/M/K/N/S/H).
    """
    eng = get_engine()
    site_engine = eng.get_site_engine()
    insert_prefixes = get_insert_prefixes()

    if not site_engine:
        return {
            "matches": [],
            "base_code": req.base_code,
            "iso_group": req.iso_group.upper(),
            "total_found": 0,
        }

    q = Query(req.base_code, insert_prefixes)
    q.family = "insert"
    q.attrs["iso_group"] = req.iso_group.upper()

    search_result = site_engine.search(q.text, limit=req.limit)
    products = search_result.get("products", [])

    # Filter by ISO group in product attrs
    iso_target = req.iso_group.upper()
    filtered = [
        p for p in products
        if str((p.get("attrs") or {}).get("iso_group") or "").upper() == iso_target
        or iso_target in str((p.get("attrs") or {}).get("secondary_iso") or "").upper()
    ]

    return {
        "matches": filtered[:req.limit],
        "base_code": req.base_code,
        "iso_group": iso_target,
        "total_found": len(filtered),
    }


@app.post("/api/export-xlsx")
async def api_export_xlsx(payload: ExportRequest):
    """Export batch results to Excel file."""
    xlsx_bytes = export_batch_results_to_xlsx(payload.results)
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=qtool_spec_result.xlsx"},
    )


# ------------------------------------------------------------------
# Source switching (qtool / rinscom / both)
# ------------------------------------------------------------------
@app.post("/api/source/switch")
async def api_source_switch(req: SourceSwitchRequest):
    """Переключить активный источник каталога: qtool | rinscom | both."""
    eng = get_engine()
    ok, msg, st = eng.switch_source(req.source)
    return {"ok": ok, "message": msg, "stats": st}


@app.get("/api/source/status")
async def api_source_status():
    """Получить текущий источник и статистику каталога."""
    eng = get_engine()
    st = eng.get_catalog_stats()
    return {
        "active_source": st.get("active_source"),
        "source_label": st.get("source_label", ""),
        "total": st.get("total", 0),
        "in_stock": st.get("in_stock", 0),
        "in_both_stores": st.get("in_both_stores", 0),
        "by_family": st.get("by_family") or {},
        "price_date_qtool": st.get("price_date_qtool"),
        "price_date_rinscom": st.get("price_date_rinscom"),
        "price_source_date": st.get("price_source_date"),
    }


# ------------------------------------------------------------------
# Auto-sync price lists
# ------------------------------------------------------------------
@app.post("/api/sync")
async def api_sync(req: SyncRequest):
    """Скачать и пересобрать прайс-лист(ы): all | qtool | rinscom."""
    eng = get_engine()
    source = req.source or "all"
    if source == "qtool":
        ok, msg, st = eng.sync_price_from_qtool()
    elif source == "rinscom":
        ok, msg, st = eng.sync_price_from_rinscom()
    else:
        ok, msg, st = eng.rebuild_both()
    return {"ok": ok, "message": msg, "stats": st}


# ------------------------------------------------------------------
# Training endpoints (parser training from UI)
# ------------------------------------------------------------------
@app.post("/api/training/add")
async def api_training_add(req: TrainAddRequest):
    """Сохранить пример обучения парсера."""
    n = training.add_example(
        query=req.query,
        correct_iso=req.correct_iso,
        correct_operation=req.correct_operation,
        correct_skus=req.correct_skus,
        comment=req.comment,
        correct_shape=req.correct_shape,
        correct_size=req.correct_size,
        correct_radius=req.correct_radius,
        parser=req.parsed,
    )
    return {"ok": True, "id": n.get("id", ""), "message": "Пример сохранён"}


@app.post("/api/training/test")
async def api_training_test(req: TrainTestRequest):
    """Проверить разбор запроса парсером."""
    eng = get_engine()
    res = eng.process_query(req.query)
    return {
        "ok": True,
        "parsed": res.get("parsed", {}),
        "response_text": res.get("response_text", ""),
        "decision": res.get("decision", ""),
    }


@app.get("/api/training/list")
async def api_training_list():
    """Список сохранённых примеров обучения."""
    rows = training.list_examples(limit=200)
    return {"examples": rows, "count": len(rows)}


@app.get("/api/training/count")
async def api_training_count():
    """Количество примеров обучения."""
    return {"count": training.count()}


@app.post("/api/training/delete")
async def api_training_delete(body: Dict[str, Any]):
    """Удалить пример обучения по ID."""
    ex_id = str(body.get("id", ""))
    ok = training.delete_example(ex_id)
    return {"ok": ok}


@app.get("/api/training/csv")
async def api_training_csv():
    """Скачать таблицу примеров обучения в CSV."""
    from fastapi.responses import StreamingResponse
    import io, csv

    rows = training.list_examples(limit=10000)
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=training.FIELDS,
        delimiter=";",
        extrasaction="ignore",
    )
    writer.writeheader()
    writer.writerows(rows)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="training_examples.csv"'},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)