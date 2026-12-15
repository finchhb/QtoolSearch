# QtoolSearch - Developer Guide

## Overview

QtoolSearch is a deterministic tool selection system for cutting tools (inserts, drills, mills, holders, etc.) with a web interface and API. It uses a catalog-based search engine (no LLM required for core functionality) with optional LLM review for parameter validation.

## Architecture

```
├── app.py              # Main stdlib HTTP server (chat interface + admin)
├── api.py              # FastAPI REST API (for Streamlit frontend)
├── build_catalog.py    # Universal price list parser (stdlib only)
├── launcher.py         # PyInstaller entry point
├── src/
│   ├── engine.py           # ToolAdvisorEngine - central orchestration
│   ├── engine_factory.py   # Shared engine factory
│   ├── catalog_search.py   # Deterministic search engine (Query + CatalogSearchEngine)
│   ├── classifier/         # Hierarchical v3 classifier
│   ├── hybrid_search.py    # Legacy hybrid search (Rinscom + qtool)
│   ├── llm_client.py       # LLM API client (OpenAI-compatible)
│   ├── reviewer.py         # LLM-based parameter review
│   ├── materials_mapping.py # ISO material/group detection
│   ├── iso5608.py          # ISO 5608 holder code parsing
│   ├── site_catalog.py     # qtool.ru site catalog loader
│   ├── cache.py            # Request-level caching utilities
│   ├── exceptions.py       # Unified exception hierarchy
│   └── ...                 # Other modules
├── scripts/
│   ├── eval.py           # Quality evaluation (test_dataset.json, queries.xlsx)
│   ├── eval_llm.py       # LLM provider benchmarking
│   ├── eval_site.py      # Site catalog search evaluation
│   ├── import_docs.py    # Import company documentation (materials, grades)
│   └── refresh_catalog.py # Download & rebuild qtool.ru catalog
├── tests/                # Unit tests (pytest)
└── data/                 # Catalog CSVs, training examples, configs
```

## Key Components

### ToolAdvisorEngine (`src/engine.py`)
Central engine that:
- Manages multiple catalog sources (qtool, Rinscom, both)
- Coordinates search, analogs, clarification, LLM review
- Thread-safe with `_state_lock` for mutable config (`active_source`, `custom_instructions`)
- Uses `threading.local()` for per-request query text

### CatalogSearchEngine (`src/catalog_search.py`)
Deterministic search with 5 layers:
1. **Normalization** - homoglyphs, layout, separators
2. **Intent parsing** (Query class) - family, codes, attributes, compat
3. **Matching ladder** - exact → compact → prefix → attrs → text
4. **Ranking** - level, stock, price, brand, matched attrs
5. **v3 Classification** - hierarchical catalog tree + URL filtering

### Query Class
Parses user query into structured attributes:
- `family`: insert/drill/mill/holder/accessory/tap/...
- `insert_code` / `holder_code`: ISO 1832/5608 codes
- `attrs`: dict with iso_group, operation, shape, size, radius, grade, etc.
- `compat_*`: compatibility requests ("holder for CNMG1204")

## Running the Application

### Main Server (app.py)
```bash
# Development
python app.py

# With environment variables
ADVISOR_MODE=local ADVISOR_HOST=127.0.0.1 PORT=8000 python app.py

# Public mode (requires ADMIN_TOKEN)
ADVISOR_MODE=public ADMIN_TOKEN=secret python app.py
```

### FastAPI Server (api.py)
```bash
uvicorn api:app --host 0.0.0.0 --port 8001
```

### Streamlit Frontend
```bash
streamlit run streamlit_app.py
```

## Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_catalog_search.py -v

# Run with coverage
python -m pytest tests/ --cov=src --cov-report=html
```

### Test Structure
- `test_catalog_search.py` - Core search engine tests (200+ cases)
- `test_classifier.py` - Hierarchical classifier tests
- `test_iso5608.py` - Holder code parsing tests
- `test_iso_materials.py` - Material/ISO detection tests
- `test_session_context.py` - Session merging logic tests
- `test_admin_access.py` - Admin security tests

## Catalog Management

### Refresh qtool.ru Catalog
```bash
# Download latest xlsx and rebuild
python scripts/refresh_catalog.py

# Rebuild from local xlsx files
python scripts/refresh_catalog.py --rebuild --dir data/uploads
```

### Import Company Documentation
```bash
# Import materials ISO mapping and grade analogs from xlsx
python scripts/import_docs.py /path/to/docs.xlsx
```

### Build Catalogs from Price Lists
```bash
# build_catalog.py uses stdlib only (no pandas/openpyxl required)
python build_catalog.py data/price_sale.xlsx data/catalog_rinscom.csv
python build_catalog.py data/smennie_plastini.xlsx data/catalog_qtool.csv
```

## Configuration

### Environment Variables
| Variable | Default | Description |
|----------|---------|-------------|
| `ADVISOR_MODE` | `local` | `local` or `public` |
| `ADVISOR_HOST` | `127.0.0.1` | Bind address |
| `PORT` | `8000` | Port |
| `ADMIN_TOKEN` | `` | Required for public mode admin |
| `ALLOWED_ORIGINS` | `` | CORS origins (comma-separated) |
| `RATE_LIMIT_PER_MIN` | `20` | Requests per IP per minute |
| `TRUST_PROXY` | `0` | Use X-Forwarded-For |
| `ADVISOR_SYNC_HOURS` | `0` | Auto-sync interval (0=disabled) |
| `LLM_API_KEY` | `` | OpenAI-compatible API key |
| `LLM_BASE_URL` | `` | API base URL |
| `LLM_MODELS` | `` | Comma-separated model names |
| `AUDIT_SAMPLE_RATE` | `0.15` | LLM review sample rate |

### LLM Review
The LLM is used only for **reviewing** parser output, not for primary search:
- Parser always runs first (deterministic)
- LLM reviews parameters (iso_group, operation, grade, etc.)
- If LLM disagrees, it can correct parameters
- Configurable sample rate and daily/hourly limits

## Adding Training Examples

Training examples improve parser accuracy for specific queries:

1. Via admin UI: `/admin` → "Обучить парсер"
2. Via API: `POST /api/admin/train_add`
3. Stored in `data/training_examples.csv`
4. Used for exact match priority and TF-IDF similarity hints

## Code Quality

### Linting
```bash
python -m ruff check .
python -m ruff check . --fix  # Auto-fix
```

### Type Checking
```bash
python -m mypy src --ignore-missing-imports
```

### Pre-commit Hooks
```bash
pre-commit install
pre-commit run --all-files
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Run `pytest tests/` and `ruff check .`
5. Submit a pull request

### Code Style
- Line length: 120 chars
- Double quotes for strings
- Type hints for public APIs
- Docstrings for classes and public methods
- Russian comments for business logic, English for technical

## Common Tasks

### Adding a New Tool Family
1. Add family keywords to `FAMILY_KEYWORDS` in `catalog_search.py`
2. Add category hints to `CATEGORY_HINTS`
3. Add items to test catalog in `tests/test_catalog_search.py`
4. Run tests to verify

### Fixing a Parsing Bug
1. Add test case to appropriate test file
2. Fix parsing logic in `Query._parse()` or classifier
3. Run related tests

### Updating Grade Analogs
1. Edit `data/grades.csv` or use `import_docs.py`
2. Rebuild catalog: `python build_catalog.py ...`
3. Restart server or call `engine.sync_all()`

## Troubleshooting

### Catalog Not Loading
- Check `data/catalog_*.csv` exist
- Run `python scripts/refresh_catalog.py` to rebuild
- Check logs for download errors

### LLM Not Working
- Verify `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODELS` are set
- Check `engine.llm.ping()` via admin UI
- Review `data/review_log.jsonl` for errors

### Search Returns Wrong Results
- Check `Query` parsing with `python -c "from src.catalog_search import Query; q=Query('your query'); print(q.__dict__)"`
- Verify catalog attributes match expected format
- Run `eval_site.py` with golden test cases

## File Structure Reference

```
QtoolSearch/
├── app.py                      # Main HTTP server
├── api.py                      # FastAPI REST API
├── build_catalog.py            # Price list parser (stdlib)
├── launcher.py                 # PyInstaller entry
├── streamlit_app.py            # Streamlit frontend
├── requirements.txt            # Runtime dependencies
├── requirements-dev.txt        # Dev dependencies
├── ruff.toml                   # Linter config
├── .github/workflows/tests.yml # CI pipeline
├── DEVELOPER_GUIDE.md          # This file
├── README.md                   # User documentation
├── LICENSE                     # MIT License
├── data/
│   ├── catalog_qtool.csv       # qtool.ru catalog
│   ├── catalog_rinscom.csv     # Rinscom catalog
│   ├── catalog_both.csv        # Combined catalog
│   ├── training_examples.csv   # Training data
│   ├── grades.csv              # Grade analogs
│   ├── materials_iso.csv       # Material → ISO mapping
│   └── grades_docs.csv         # Grade docs from import_docs
├── scripts/
│   ├── eval.py
│   ├── eval_llm.py
│   ├── eval_site.py
│   ├── import_docs.py
│   └── refresh_catalog.py
├── src/
│   ├── engine.py               # ToolAdvisorEngine
│   ├── engine_factory.py       # Shared factory
│   ├── catalog_search.py       # Search engine
│   ├── classifier/             # v3 hierarchical classifier
│   ├── cache.py                # Request caching
│   ├── exceptions.py           # Custom exceptions
│   └── ...                     # Other modules
└── tests/
    ├── test_catalog_search.py  # Search tests
    ├── test_classifier.py      # Classifier tests
    └── ...                     # Other test files
```

## Version History

See git log for detailed history. Major versions:
- v8.x: Current - stdlib HTTP server + FastAPI + deterministic search
- v5.x: FastAPI + Streamlit + batch parsing
- v4.x: Hybrid search (Rinscom + qtool) with LLM review
- v3.x: Initial catalog search engine