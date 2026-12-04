"""
Streamlit UI for QtoolSearch v5 - Qtool.ru branded interface.
Features: resizable textarea, file uploader, auto-formatting, batch export,
copy icons on every product/answer, price source selector, parser training.
"""
import streamlit as st
import requests
import io
from typing import List, Dict, Any

# Import batch parser for local processing
from src.qtool_search.batch_parser import (
    parse_uploaded_table,
    parse_multiline_text,
    format_items_as_numbered_text,
    export_batch_results_to_xlsx,
)

# Page config
st.set_page_config(
    page_title="QtoolSearch — Умный подбор инструмента",
    page_icon="🛠️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# API base URL (can be overridden via env var or secrets)
try:
    API_BASE = st.secrets.get("API_BASE", "http://localhost:8001")
except:
    API_BASE = "http://localhost:8001"


# ─── CSS: Qtool.ru фирменный стиль ───
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Golos+Text:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
    --bg-page: #F4F6F9;
    --bg-header: #132238;
    --brand-orange: #FF5A00;
    --brand-orange-hover: #E04E00;
    --brand-blue: #1D4ED8;
    --border-color: #CBD5E1;
    --text-primary: #111827;
    --text-secondary: #475569;
}

/* Global fonts */
html, body, [class*="css"] {
    font-family: 'Golos Text', sans-serif !important;
    background-color: var(--bg-page);
}

/* Hide default Streamlit header */
header[data-testid="stHeader"] {
    background-color: var(--bg-header) !important;
    border-bottom: 3px solid var(--brand-orange);
}
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}

/* Qtool banner */
.qtool-banner {
    background-color: #132238;
    color: #FFFFFF;
    padding: 16px 24px;
    border-radius: 8px;
    border-bottom: 3px solid #FF5A00;
    margin-bottom: 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
.qtool-banner h1 {
    margin: 0;
    font-size: 22px;
    font-weight: 700;
    color: #FFFFFF;
}
.qtool-banner span.accent {
    color: #FF5A00;
}
.qtool-banner .sub {
    font-size: 13px;
    color: #CBD5E1;
    margin-top: 4px;
}
.qtool-banner a {
    color: #FF5A00 !important;
    text-decoration: none;
    font-size: 13px;
}
.qtool-banner a:hover {
    text-decoration: underline;
}

/* Textarea - resizable, larger */
div[data-testid="stTextArea"] textarea {
    font-family: 'Golos Text', sans-serif !important;
    font-size: 15px !important;
    line-height: 1.55 !important;
    background-color: #FFFFFF !important;
    border: 2px solid #CBD5E1 !important;
    border-radius: 8px !important;
    padding: 14px 16px !important;
    resize: vertical !important;
    min-height: 135px !important;
}
div[data-testid="stTextArea"] textarea:focus {
    border-color: #FF5A00 !important;
    box-shadow: 0 0 0 2px rgba(255, 90, 0, 0.15) !important;
}
div[data-testid="stTextArea"] label {
    font-size: 13px !important;
    color: var(--text-secondary) !important;
    font-weight: 500 !important;
}

/* Primary button - Qtool orange */
div.stButton > button[kind="primary"] {
    background-color: #FF5A00 !important;
    border-color: #FF5A00 !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.5rem !important;
    border-radius: 6px !important;
    font-family: 'Golos Text', sans-serif !important;
    font-size: 14px !important;
}
div.stButton > button[kind="primary"]:hover {
    background-color: #E04E00 !important;
    border-color: #E04E00 !important;
}

/* Secondary buttons */
div.stButton > button:not([kind="primary"]) {
    background-color: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    color: var(--text-primary) !important;
    font-weight: 500 !important;
    padding: 0.5rem 1rem !important;
    border-radius: 6px !important;
    font-family: 'Golos Text', sans-serif !important;
    font-size: 13px !important;
}
div.stButton > button:not([kind="primary"]):hover {
    background-color: #F4F6F9 !important;
    border-color: #94A3B8 !important;
}

/* File uploader */
div[data-testid="stFileUploader"] {
    background-color: #FFFFFF !important;
    border: 2px dashed #CBD5E1 !important;
    border-radius: 8px !important;
    padding: 16px !important;
}
div[data-testid="stFileUploader"]:hover {
    border-color: #FF5A00 !important;
}
div[data-testid="stFileUploader"] label {
    color: var(--text-secondary) !important;
    font-size: 13px !important;
}

/* Checkbox */
div[data-testid="stCheckbox"] label {
    font-size: 13px !important;
    color: var(--text-secondary) !important;
}

/* Product card */
.product-card {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 14px 18px;
    margin-bottom: 8px;
    display: flex;
    flex-wrap: wrap;
    gap: 12px 24px;
    align-items: flex-start;
    position: relative;
}
.product-card:hover {
    border-color: #94A3B8;
}
.product-main {
    flex: 1;
    min-width: 280px;
}
.product-name {
    font-weight: 600;
    font-size: 15px;
    color: var(--text-primary);
    margin-bottom: 4px;
}
.product-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    font-size: 12.5px;
    color: var(--text-secondary);
}
.mono-badge {
    font-family: 'JetBrains Mono', monospace;
    font-size: 12.5px;
    background: #EAEFF5;
    padding: 3px 8px;
    border-radius: 4px;
    font-weight: 600;
    color: #111827;
    white-space: nowrap;
}
.product-price {
    font-family: 'JetBrains Mono', monospace;
    font-size: 16px;
    font-weight: 700;
    color: #132238;
    white-space: nowrap;
}
.product-stock {
    font-size: 12.5px;
    padding: 2px 8px;
    border-radius: 4px;
    white-space: nowrap;
}
.stock-ok { background: #DCFCE7; color: #166534; }
.stock-low { background: #FEF3C7; color: #92400E; }
.stock-none { background: #FEE2E2; color: #991B1B; }

/* Intent pill */
.intent-pill {
    background: #EFF6FF;
    border: 1px solid #BFDBFE;
    border-left: 4px solid #1D4ED8;
    padding: 10px 16px;
    border-radius: 6px;
    margin: 14px 0;
    font-size: 14px;
    color: #1E40AF;
}

/* Batch results table */
.batch-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}
.batch-table th {
    background: #132238;
    color: #FFFFFF;
    font-weight: 600;
    padding: 10px 12px;
    text-align: left;
    font-family: 'Golos Text', sans-serif;
}
.batch-table td {
    padding: 10px 12px;
    border-bottom: 1px solid #E5E7EB;
    color: var(--text-primary);
}
.batch-table tr:hover td {
    background: #F9FAFC;
}
.batch-table .mono {
    font-family: 'JetBrains Mono', monospace;
    font-size: 12.5px;
}

/* Section headers */
.section-title {
    font-size: 16px;
    font-weight: 700;
    color: #132238;
    margin: 24px 0 12px 0;
    padding-bottom: 8px;
    border-bottom: 2px solid #FF5A00;
    display: inline-block;
}

/* Download button */
div[data-testid="stDownloadButton"] > button {
    background-color: #132238 !important;
    border-color: #132238 !important;
    color: #FFFFFF !important;
}
div[data-testid="stDownloadButton"] > button:hover {
    background-color: #0D1A2A !important;
    border-color: #0D1A2A !important;
}

/* Expander */
details summary {
    font-weight: 600 !important;
    color: var(--text-primary) !important;
}

/* Metric cards */
div[data-testid="metric-container"] {
    background: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 8px !important;
    padding: 16px !important;
}
div[data-testid="metric-container"] label {
    color: var(--text-secondary) !important;
    font-size: 12px !important;
}
div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    font-family: 'JetBrains Mono', monospace !important;
    color: #132238 !important;
}

/* Scrollbar */
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: #F1F5F9; }
::-webkit-scrollbar-thumb { background: #CBD5E1; border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: #94A3B8; }

/* Copy button - small icon button on product cards */
.copy-btn {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
    color: var(--text-secondary);
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    margin-left: 8px;
}
.copy-btn:hover {
    background: #FF5A00;
    border-color: #FF5A00;
    color: #FFFFFF;
}
.copy-btn.copied {
    background: #15803d;
    border-color: #15803d;
    color: #FFFFFF;
}

/* Source selector */
.source-selector {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 12px 0;
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
}
.source-badge {
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    padding: 4px 10px;
    border-radius: 4px;
    background: #EAEFF5;
    color: #132238;
    font-weight: 600;
}
.source-badge.active {
    background: #FF5A00;
    color: #FFFFFF;
}

/* Training section */
.training-section {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 16px 20px;
    margin: 20px 0;
}
.training-section h3 {
    margin: 0 0 12px 0;
    font-size: 16px;
    color: #132238;
}
.training-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
}
.training-note {
    font-size: 12px;
    color: var(--text-secondary);
    margin-top: 8px;
}

/* Status indicator */
.status-indicator {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 12px;
    color: var(--text-secondary);
    margin-bottom: 8px;
}
.status-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #15803d;
}
.status-dot.syncing {
    background: #FF5A00;
    animation: pulse 1.5s infinite;
}
@keyframes pulse {
    0% { opacity: 1; }
    50% { opacity: 0.5; }
    100% { opacity: 1; }
}
</style>
""", unsafe_allow_html=True)


# ─── Session State Initialization ───
if "query_text" not in st.session_state:
    st.session_state.query_text = ""
if "editor_expanded" not in st.session_state:
    st.session_state.editor_expanded = False
if "last_uploaded" not in st.session_state:
    st.session_state.last_uploaded = None
if "batch_results" not in st.session_state:
    st.session_state.batch_results = None
if "single_result" not in st.session_state:
    st.session_state.single_result = None
if "debug_mode" not in st.session_state:
    st.session_state.debug_mode = False
if "active_source" not in st.session_state:
    st.session_state.active_source = "both"
if "source_status" not in st.session_state:
    st.session_state.source_status = None
if "training_open" not in st.session_state:
    st.session_state.training_open = False
if "train_query" not in st.session_state:
    st.session_state.train_query = ""
if "train_correct_skus" not in st.session_state:
    st.session_state.train_correct_skus = ""
if "train_correct_name" not in st.session_state:
    st.session_state.train_correct_name = ""
if "train_parsed" not in st.session_state:
    st.session_state.train_parsed = {}


# ─── Helper Functions ───
def api_request(method: str, path: str, json_data: dict = None, timeout: int = 30):
    """Make a request to the FastAPI backend."""
    url = f"{API_BASE}{path}"
    try:
        if method == "GET":
            resp = requests.get(url, timeout=timeout)
        else:
            resp = requests.post(url, json=json_data or {}, timeout=timeout)
        resp.raise_for_status()
        try:
            return resp.json()
        except ValueError:
            st.error(f"❌ API вернул не-JSON ответ (статус {resp.status_code}). Убедитесь, что сервер запущен с актуальным кодом api.py.")
            return None
    except requests.exceptions.ConnectionError:
        st.error(f"❌ Не удалось подключиться к API по адресу {API_BASE}. Убедитесь, что FastAPI сервер запущен.")
        return None
    except Exception as e:
        st.error(f"Ошибка API: {e}")
        return None


def handle_auto_format():
    """Clean and number the query text."""
    items = parse_multiline_text(st.session_state.query_text)
    st.session_state.query_text = format_items_as_numbered_text(items)


def handle_file_upload(uploaded_file):
    """Process uploaded Excel/CSV file."""
    if uploaded_file is None:
        return
    if st.session_state.get("last_uploaded") == uploaded_file.name:
        return
    try:
        parsed_items = parse_uploaded_table(uploaded_file.getvalue(), uploaded_file.name)
        st.session_state.query_text = format_items_as_numbered_text(parsed_items)
        st.session_state.last_uploaded = uploaded_file.name
        if len(parsed_items) > 3:
            st.session_state.editor_expanded = True
        st.success(f"✅ Загружено {len(parsed_items)} позиций из {uploaded_file.name}")
        st.rerun()
    except Exception as e:
        st.error(f"Ошибка при чтении файла: {e}")


def fetch_source_status():
    """Get current source status from backend."""
    data = api_request("GET", "/api/source/status")
    if data:
        st.session_state.source_status = data
        st.session_state.active_source = data.get("active_source", "both")
    return data


def switch_source(source: str):
    """Switch price source on backend."""
    data = api_request("POST", "/api/source/switch", {"source": source})
    if data and data.get("ok"):
        st.session_state.active_source = source
        st.success(f"✅ Источник переключён: {data.get('message', source)}")
        st.rerun()
    elif data:
        st.error(f"❌ Ошибка переключения источника: {data.get('message', 'неизвестная ошибка')}")


def sync_prices(source: str = "all"):
    """Sync price lists from backend."""
    data = api_request("POST", "/api/sync", {"source": source})
    if data and data.get("ok"):
        st.success(f"✅ {data.get('message', 'Прайсы обновлены')}")
        fetch_source_status()
        st.rerun()
    elif data:
        st.error(f"❌ Ошибка синхронизации: {data.get('message', 'неизвестная ошибка')}")


def run_search():
    """Execute search via FastAPI."""
    if not st.session_state.query_text.strip():
        st.warning("Введите запрос для поиска")
        return

    items = parse_multiline_text(st.session_state.query_text)
    is_batch = len(items) > 1

    with st.spinner("Поиск в каталоге Qtool.ru..."):
        try:
            if is_batch:
                response = requests.post(
                    f"{API_BASE}/api/batch-search",
                    json={"queries": [i.query for i in items], "debug": st.session_state.get("debug_mode", False)},
                    timeout=30
                )
            else:
                response = requests.post(
                    f"{API_BASE}/api/search",
                    json={"query": st.session_state.query_text, "debug": st.session_state.get("debug_mode", False)},
                    timeout=30
                )
            response.raise_for_status()
            data = response.json()

            if is_batch:
                st.session_state.batch_results = data
                st.session_state.single_result = None
            else:
                st.session_state.single_result = data
                st.session_state.batch_results = None

        except requests.exceptions.ConnectionError:
            st.error(f"❌ Не удалось подключиться к API. Убедитесь, что FastAPI сервер запущен на {API_BASE}.")
        except Exception as e:
            st.error(f"Ошибка поиска: {e}")


def copy_button(text: str, key: str, label: str = "Скопировать"):
    """Render a copy button that copies text to clipboard via Streamlit."""
    if st.button(f"📋 {label}", key=key, use_container_width=False):
        st.session_state["_copy_text"] = text
        st.session_state["_copy_key"] = key
        st.info(f"✅ Скопировано: {text[:80]}{'...' if len(text) > 80 else ''}")


def render_single_result(result: Dict[str, Any]):
    """Render single query result."""
    if not result:
        return

    products = result.get("items", [])
    total = result.get("total", 0)

    st.markdown(f'<div class="section-title">Результаты: найдено {total}</div>', unsafe_allow_html=True)

    if result.get("group"):
        st.markdown(f'<div class="intent-pill">🎯 Категория: <strong>{result["group"]}</strong>{" → " + result.get("sub_category", "") if result.get("sub_category") else ""}</div>', unsafe_allow_html=True)

    # v5: ISO group selection for unknown grade in single search
    if result.get("needs_iso_selection") and result.get("base_code"):
        st.markdown(f"### 🎯 Требуется выбор применяемости (ISO) для **{result.get('base_code')}**")

        iso_options = {
            "": "— Выберите применяемость (ISO) —",
            "P": "ISO P — Сталь (углеродистая, легированная)",
            "M": "ISO M — Нержавеющая сталь",
            "K": "ISO K — Чугун",
            "N": "ISO N — Алюминий и цветные металлы",
            "S": "ISO S — Жаропрочные сплавы / Титан",
            "H": "ISO H — Закалённая сталь",
        }

        selected_iso = st.selectbox(
            f"Применяемость для {result.get('base_code')}",
            options=list(iso_options.keys()),
            format_func=lambda k: iso_options[k],
            key="single_iso_select",
        )

        if selected_iso:
            with st.spinner(f"Поиск пластин {result.get('base_code')} по ISO {selected_iso}..."):
                try:
                    response = requests.post(
                        f"{API_BASE}/api/search/refine",
                        json={
                            "base_code": result.get("base_code"),
                            "iso_group": selected_iso,
                            "limit": 5
                        },
                        timeout=30
                    )
                    response.raise_for_status()
                    refine_data = response.json()
                    products = refine_data.get("matches", [])
                    st.success(f"✅ Найдено {refine_data.get('total_found', 0)} пластин по ISO {selected_iso}")
                except Exception as e:
                    st.error(f"Ошибка при уточнении поиска: {e}")

    if not products:
        st.info("Совпадений не найдено. Попробуйте изменить запрос.")
        return

    for idx, p in enumerate(products):
        stock = p.get("stock", 0)
        stock_class = "stock-ok" if stock > 10 else ("stock-low" if stock > 0 else "stock-none")
        stock_text = f"В наличии: {stock} шт." if stock else "Нет в наличии"

        sku = p.get("sku", "—")
        name = p.get("name", "Без названия")
        price = p.get("price", 0)
        brand = p.get("brand", "—")
        url = p.get("qtool_url", p.get("url", "#"))

        # Build copy text for this position
        copy_text = f"{name}\nАртикул: {sku}\nБренд: {brand}\nЦена: {price:,.0f} ₽\nСклад: {stock_text}\nСсылка: {url}"

        st.markdown(f"""
        <div class="product-card">
            <div class="product-main">
                <div class="product-name">{name}</div>
                <div class="product-meta">
                    <span class="mono-badge">{sku}</span>
                    <span>Бренд: {brand}</span>
                    <span class="{stock_class} product-stock">{stock_text}</span>
                </div>
            </div>
            <div style="display: flex; flex-direction: column; align-items: flex-end; gap: 8px; min-width: 180px;">
                <div class="product-price">{price:,.0f} ₽</div>
                <a href="{url}" target="_blank" style="color: #FF5A00; text-decoration: none; font-size: 13px;">Открыть в каталоге →</a>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Copy button under each product card
        col_copy, _ = st.columns([1, 4])
        with col_copy:
            copy_button(copy_text, f"copy_single_{idx}", "Позицию")


def render_batch_results(data: Dict[str, Any]):
    """Render batch query results with export option."""
    if not data or "results" not in data:
        return

    results = data.get("results", [])
    total_lines = len(results)
    total_matches = sum(len(r.get("matches", [])) for r in results)

    st.markdown(f'<div class="section-title">Пакетный подбор: {total_lines} позиций, {total_matches} совпадений</div>', unsafe_allow_html=True)

    # Export button
    xlsx_bytes = export_batch_results_to_xlsx(results)
    st.download_button(
        label="📥 Скачать подбор в Excel (.xlsx)",
        data=xlsx_bytes,
        file_name="qtool_spec_result.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

    st.markdown("---")

    # Summary table
    st.markdown("""
    <table class="batch-table">
        <thead>
            <tr>
                <th style="width: 50px;">№</th>
                <th>Запрос</th>
                <th style="width: 100px;">Кол-во</th>
                <th style="width: 180px;">Категория</th>
                <th style="width: 140px;">Лучший артикул</th>
                <th>Наименование</th>
                <th style="width: 100px;">Цена</th>
                <th style="width: 100px;">Склад</th>
            </tr>
        </thead>
        <tbody>
    """, unsafe_allow_html=True)

    for r in results:
        matches = r.get("matches", [])
        best = matches[0] if matches else {}
        stock = best.get("stock", 0)
        stock_class = "stock-ok" if stock > 10 else ("stock-low" if stock > 0 else "stock-none")

        st.markdown(f"""
        <tr>
            <td class="mono">{r.get('line_num', '')}</td>
            <td>{r.get('raw_query', '')}</td>
            <td class="mono">{r.get('qty', '') or '—'}</td>
            <td>{r.get('group', '—')}{' → ' + r.get('sub_category', '') if r.get('sub_category') else ''}</td>
            <td class="mono">{best.get('sku', '—')}</td>
            <td>{best.get('name', 'Совпадений не найдено')}</td>
            <td class="mono">{best.get('price', '') or '—'} ₽</td>
            <td><span class="{stock_class} product-stock">{stock if stock else 'нет'}</span></td>
        </tr>
        """, unsafe_allow_html=True)

    st.markdown("</tbody></table>", unsafe_allow_html=True)

    # Expandable details per line with copy icons
    for r in results:
        matches = r.get("matches", [])

        # v5: ISO group selection for unknown grade
        if r.get("needs_iso_selection") and r.get("base_code"):
            st.markdown(f"### 🎯 {r.get('line_num')}. {r.get('raw_query')} — **Требуется выбор применяемости (ISO)**")

            iso_options = {
                "": "— Выберите применяемость (ISO) —",
                "P": "ISO P — Сталь (углеродистая, легированная)",
                "M": "ISO M — Нержавеющая сталь",
                "K": "ISO K — Чугун",
                "N": "ISO N — Алюминий и цветные металлы",
                "S": "ISO S — Жаропрочные сплавы / Титан",
                "H": "ISO H — Закалённая сталь",
            }

            select_key = f"iso_select_{r.get('line_num', '0')}"
            current_selection = st.session_state.get(select_key, "")

            selected_iso = st.selectbox(
                f"Применяемость для {r.get('base_code')}",
                options=list(iso_options.keys()),
                format_func=lambda k: iso_options[k],
                key=select_key,
                index=list(iso_options.keys()).index(current_selection) if current_selection in iso_options else 0,
            )

            if selected_iso and selected_iso != current_selection:
                with st.spinner(f"Поиск пластин {r.get('base_code')} по ISO {selected_iso}..."):
                    try:
                        response = requests.post(
                            f"{API_BASE}/api/search/refine",
                            json={
                                "base_code": r.get("base_code"),
                                "iso_group": selected_iso,
                                "limit": 5
                            },
                            timeout=30
                        )
                        response.raise_for_status()
                        refine_data = response.json()

                        if "batch_results" in st.session_state and st.session_state.batch_results:
                            for idx, res in enumerate(st.session_state.batch_results.get("results", [])):
                                if res.get("line_num") == r.get("line_num"):
                                    st.session_state.batch_results["results"][idx]["matches"] = refine_data.get("matches", [])
                                    st.session_state.batch_results["results"][idx]["selected_iso_group"] = selected_iso
                                    break

                        st.success(f"✅ Найдено {refine_data.get('total_found', 0)} пластин по ISO {selected_iso}")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Ошибка при уточнении поиска: {e}")

            if matches:
                with st.expander(f"📋 Варианты ({len(matches)} шт.)", expanded=True):
                    for p in matches[:5]:
                        stock = p.get("stock", 0)
                        stock_class = "stock-ok" if stock > 10 else ("stock-low" if stock > 0 else "stock-none")
                        sku = p.get("sku", "—")
                        name = p.get("name", "Без названия")
                        copy_text = f"{name}\nАртикул: {sku}\nЦена: {p.get('price', 0):,.0f} ₽\nСклад: {stock} шт."
                        st.markdown(f"""
                        <div class="product-card">
                            <div class="product-main">
                                <div class="product-name">{name}</div>
                                <div class="product-meta">
                                    <span class="mono-badge">{sku}</span>
                                    <span>Бренд: {p.get('brand', '—')}</span>
                                    <span class="{stock_class} product-stock">В наличии: {stock} шт.</span>
                                </div>
                            </div>
                            <div style="display: flex; flex-direction: column; align-items: flex-end; gap: 8px; min-width: 180px;">
                                <div class="product-price">{p.get('price', 0):,.0f} ₽</div>
                                <a href="{p.get('qtool_url', p.get('url', '#'))}" target="_blank" style="color: #FF5A00; text-decoration: none; font-size: 13px;">Открыть →</a>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                        col_copy, _ = st.columns([1, 4])
                        with col_copy:
                            copy_button(copy_text, f"copy_batch_iso_{r.get('line_num', '0')}_{matches.index(p)}", "Позицию")
            continue

        if matches:
            with st.expander(f"📋 {r.get('line_num')}. {r.get('raw_query')} — {len(matches)} вариантов"):
                for p in matches[:5]:
                    stock = p.get("stock", 0)
                    stock_class = "stock-ok" if stock > 10 else ("stock-low" if stock > 0 else "stock-none")
                    sku = p.get("sku", "—")
                    name = p.get("name", "Без названия")
                    copy_text = f"{name}\nАртикул: {sku}\nЦена: {p.get('price', 0):,.0f} ₽\nСклад: {stock} шт."
                    st.markdown(f"""
                    <div class="product-card">
                        <div class="product-main">
                            <div class="product-name">{name}</div>
                            <div class="product-meta">
                                <span class="mono-badge">{sku}</span>
                                <span>Бренд: {p.get('brand', '—')}</span>
                                <span class="{stock_class} product-stock">В наличии: {stock} шт.</span>
                            </div>
                        </div>
                        <div style="display: flex; flex-direction: column; align-items: flex-end; gap: 8px; min-width: 180px;">
                            <div class="product-price">{p.get('price', 0):,.0f} ₽</div>
                            <a href="{p.get('qtool_url', p.get('url', '#'))}" target="_blank" style="color: #FF5A00; text-decoration: none; font-size: 13px;">Открыть →</a>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    col_copy, _ = st.columns([1, 4])
                    with col_copy:
                        copy_button(copy_text, f"copy_batch_{r.get('line_num', '0')}_{matches.index(p)}", "Позицию")


# ─── Parser Training Interface ───
def render_training_interface():
    """Render the parser training interface with correct answers window."""
    st.markdown('<div class="training-section">', unsafe_allow_html=True)
    st.markdown('<h3>🎓 Обучение парсера</h3>', unsafe_allow_html=True)

    st.markdown("""
    <div class="training-note">
        Введите запрос клиента, укажите правильные параметры и артикулы.
        Парсер запомнит пример и будет подсказывать правильные ответы на похожие запросы.
    </div>
    """, unsafe_allow_html=True)

    # Query input
    train_query = st.text_area(
        "Текст запроса клиента",
        value=st.session_state.train_query,
        height=80,
        placeholder="Например: ромб 80 размер 12 чистовая по нержавейке 12Х18Н10Т",
        key="train_query_input",
    )
    st.session_state.train_query = train_query

    col_test, col_parse = st.columns([1, 1])
    with col_test:
        if st.button("🔍 Проверить разбор парсером", use_container_width=True):
            if not train_query.strip():
                st.warning("Введите текст запроса")
            else:
                data = api_request("POST", "/api/training/test", {"query": train_query})
                if data:
                    st.session_state.train_parsed = data.get("parsed", {})
                    st.success("Разбор выполнен")
                    st.json(data.get("parsed", {}))

    with col_parse:
        if st.button("🧹 Очистить поля обучения", use_container_width=True):
            st.session_state.train_query = ""
            st.session_state.train_correct_skus = ""
            st.session_state.train_correct_name = ""
            st.session_state.train_parsed = {}
            st.rerun()

    # Correct answers window
    st.markdown("### ✅ Указать правильный ответ")
    st.markdown("Заполните эталонные значения для этого запроса:")

    # Auto-fill from parsed result
    parsed = st.session_state.train_parsed

    col1, col2 = st.columns(2)
    with col1:
        correct_iso = st.selectbox(
            "Правильная группа ISO",
            options=["", "P", "M", "K", "N", "S", "H"],
            format_func=lambda x: {"": "— не менять —", "P": "P — сталь", "M": "M — нержавеющая", "K": "K — чугун", "N": "N — цветные", "S": "S — титан/жаропрочные", "H": "H — закалённые"}[x],
            index=0 if not parsed.get("iso") else ["", "P", "M", "K", "N", "S", "H"].index(parsed.get("iso", "")) if parsed.get("iso") in ["P", "M", "K", "N", "S", "H"] else 0,
            key="train_iso",
        )
        correct_operation = st.selectbox(
            "Правильный вид обработки",
            options=["", "finishing", "semi_finishing", "roughing"],
            format_func=lambda x: {"": "— не менять —", "finishing": "чистовая", "semi_finishing": "получистовая", "roughing": "черновая"}[x],
            key="train_operation",
        )
        correct_shape = st.selectbox(
            "Форма пластины (ISO)",
            options=["", "C", "D", "V", "E", "M", "T", "W", "S", "R", "H", "O", "P", "L", "A", "B", "K"],
            format_func=lambda x: {"": "— не менять —", "C": "C — ромб 80°", "D": "D — ромб 55°", "T": "T — треугольник 60°", "S": "S — квадрат 90°", "R": "R — круглая"}.get(x, f"{x} — не менять") if x else "— не менять —",
            key="train_shape",
        )

    with col2:
        correct_size = st.text_input(
            "Размер (код кромки, напр. 12)",
            value=str(parsed.get("size", "")) if parsed.get("size") else "",
            key="train_size",
        )
        correct_radius = st.selectbox(
            "Радиус вершины, мм",
            options=["", "0.2", "0.4", "0.8", "1.2", "1.6", "2.4"],
            key="train_radius",
        )

    # Correct answers: SKU and position name
    st.markdown("#### Правильные артикулы и наименование позиции")
    col3, col4 = st.columns(2)
    with col3:
        correct_skus = st.text_area(
            "Артикулы (через запятую или с новой строки)",
            value=st.session_state.train_correct_skus,
            height=70,
            placeholder="CNMG 120408 DM YBC252; CNMG 120408 LF6018",
            key="train_correct_skus_input",
        )
        st.session_state.train_correct_skus = correct_skus
    with col4:
        correct_name = st.text_input(
            "Имя позиции (наименование из каталога)",
            value=st.session_state.train_correct_name,
            placeholder="Полное наименование позиции из каталога",
            key="train_correct_name_input",
        )
        st.session_state.train_correct_name = correct_name

    comment = st.text_input(
        "Комментарий технолога",
        placeholder="Почему выбран этот сплав/стружколом",
        key="train_comment",
    )

    col_save, col_dl = st.columns([1, 1])
    with col_save:
        if st.button("💾 Сохранить пример в базу обучения", type="primary", use_container_width=True):
            if not train_query.strip():
                st.warning("Введите текст запроса для обучения")
            else:
                payload = {
                    "query": train_query,
                    "correct_iso": correct_iso,
                    "correct_operation": correct_operation,
                    "correct_shape": correct_shape,
                    "correct_size": correct_size,
                    "correct_radius": correct_radius,
                    "correct_skus": correct_skus,
                    "comment": comment,
                    "parsed": parsed,
                }
                data = api_request("POST", "/api/training/add", payload)
                if data and data.get("ok"):
                    st.success(f"✅ Пример сохранён (ID: {data.get('id', '')})")
                    st.session_state.train_query = ""
                    st.session_state.train_correct_skus = ""
                    st.session_state.train_correct_name = ""
                    st.session_state.train_parsed = {}
                    st.rerun()
                elif data:
                    st.error(f"❌ Ошибка сохранения: {data.get('message', 'неизвестная ошибка')}")

    with col_dl:
        data = api_request("GET", "/api/training/csv")
        if data:
            st.download_button(
                label="⬇ Скачать training_examples.csv",
                data=data,
                file_name="training_examples.csv",
                mime="text/csv",
                use_container_width=True,
            )

    # Show saved examples count
    count_data = api_request("GET", "/api/training/count")
    if count_data:
        st.markdown(f'<div class="training-note">📊 Сохранено примеров обучения: <b>{count_data.get("count", 0)}</b></div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)


# ─── Main UI ───

# Qtool Banner
st.markdown("""
<div class="qtool-banner">
    <div>
        <h1>QTOOL<span class="accent">.RU</span> — Умный подбор инструмента</h1>
        <div class="sub">Одиночный запрос или пакетный разбор спецификаций из Excel / CSV</div>
    </div>
    <a href="https://qtool.ru" target="_blank">Перейти в каталог ↗</a>
</div>
""", unsafe_allow_html=True)

# Source selector + status
st.markdown('<div class="source-selector">', unsafe_allow_html=True)

col_src1, col_src2, col_src3, col_src4, col_src5 = st.columns([1, 1, 1, 1, 2])
with col_src1:
    if st.button("🏪 Qtool.ru", key="src_qtool", use_container_width=True,
                 type="primary" if st.session_state.active_source == "qtool" else "secondary"):
        switch_source("qtool")
with col_src2:
    if st.button("🏭 Rinscom.com", key="src_rinscom", use_container_width=True,
                 type="primary" if st.session_state.active_source == "rinscom" else "secondary"):
        switch_source("rinscom")
with col_src3:
    if st.button("🔀 Оба источника", key="src_both", use_container_width=True,
                 type="primary" if st.session_state.active_source == "both" else "secondary"):
        switch_source("both")
with col_src4:
    if st.button("⬇ Синхр. прайсов", key="src_sync", use_container_width=True):
        sync_prices("all")
with col_src5:
    if st.session_state.source_status:
        src = st.session_state.source_status
        st.markdown(f"""
        <div class="status-indicator">
            <span class="status-dot"></span>
            <span>Источник: <b>{src.get('source_label', src.get('active_source', '—'))}</b> | 
           позиций: <b>{src.get('total', 0)}</b> | в наличии: <b>{src.get('in_stock', 0)}</b></span>
        </div>
        """, unsafe_allow_html=True)
    else:
        if st.button("🔄 Обновить статус", key="src_refresh"):
            fetch_source_status()
            st.rerun()

st.markdown('</div>', unsafe_allow_html=True)

# Auto-sync on first load
if "source_initialized" not in st.session_state:
    fetch_source_status()
    st.session_state.source_initialized = True

# File uploader (compact, at top)
col_upload, col_info = st.columns([3, 2])
with col_upload:
    uploaded_file = st.file_uploader(
        "📎 Прикрепить таблицу со спецификацией (.xlsx, .xls, .csv)",
        type=["xlsx", "xls", "csv"],
        label_visibility="collapsed",
        key="file_uploader",
    )
    if uploaded_file is not None:
        handle_file_upload(uploaded_file)

with col_info:
    if st.session_state.last_uploaded:
        st.caption(f"📄 Последний файл: {st.session_state.last_uploaded}")

# Search input area
editor_height = 320 if st.session_state.editor_expanded else 135

query_val = st.text_area(
    "Поисковый запрос или список позиций",
    key="query_text",
    height=editor_height,
    label_visibility="collapsed",
    placeholder="Введите запрос (например: фреза трехсторонняя с напайными пластинами 63х5 по алюминию)\nИли вставьте сразу несколько строк из Excel / Word — нажмите «Очистить и пронумеровать»...",
)

# Control buttons under textarea
c1, c2, c3, c4, c5 = st.columns([1.6, 1.5, 1.1, 1.3, 1.5])
with c1:
    st.button("✨ Очистить и пронумеровать", on_click=handle_auto_format, use_container_width=True)
with c2:
    toggle_label = "↕ Свернуть поле" if st.session_state.editor_expanded else "↕ Развернуть поле"
    if st.button(toggle_label, use_container_width=True):
        st.session_state.editor_expanded = not st.session_state.editor_expanded
        st.rerun()
with c3:
    if st.button("✕ Очистить", use_container_width=True):
        st.session_state.query_text = ""
        st.session_state.pop("last_uploaded", None)
        st.session_state.batch_results = None
        st.session_state.single_result = None
        st.rerun()
with c4:
    st.session_state.debug_mode = st.checkbox("Trace (отладка)", value=False)
with c5:
    if st.button("Найти инструмент", type="primary", use_container_width=True):
        run_search()

# Quick examples
st.markdown("##### Быстрые примеры:")
ex1, ex2, ex3, ex4 = st.columns([2.2, 1.6, 2.2, 2.5])
with ex1:
    if st.button("Пример: Фреза 3-сторонняя 63×5", use_container_width=True):
        st.session_state.query_text = "фреза трехсторонняя с напайными пластинами диаметром 63 ширина 5мм по алюминию"
        st.rerun()
with ex2:
    if st.button("Пример: CNMG 120408", use_container_width=True):
        st.session_state.query_text = "пластина CNMG 120408 по стали"
        st.rerun()
with ex3:
    if st.button("Пример: Список из 3 позиций", use_container_width=True):
        st.session_state.query_text = "1. Фреза концевая D10 4F по алюминию\n2. Пластина APMT 1604 PDER\n3. Метчик машинный М8х1.25"
        st.rerun()
with ex4:
    if st.button("Пример: Корпусная фреза под APMT1604", use_container_width=True):
        st.session_state.query_text = "корпус фрезы под пластину APMT1604 диаметр 100"
        st.rerun()

# Results area
st.markdown("---")

if st.session_state.batch_results:
    render_batch_results(st.session_state.batch_results)
elif st.session_state.single_result:
    render_single_result(st.session_state.single_result)
else:
    # Empty state
    st.markdown("""
    <div style="text-align: center; padding: 60px 20px; color: #64748B;">
        <div style="font-size: 48px; margin-bottom: 16px;">🔍</div>
        <h3 style="color: #334155; margin-bottom: 8px;">Начните поиск инструмента</h3>
        <p style="font-size: 15px;">Введите запрос выше или загрузите спецификацию из Excel/CSV.<br>Поддерживаются: коды пластин, наименования, параметры обработки.</p>
    </div>
    """, unsafe_allow_html=True)

# Parser training interface (collapsible)
with st.expander("🎓 Обучение парсера — добавить эталонный пример", expanded=False):
    render_training_interface()

# Footer
st.markdown("---")
st.caption("QtoolSearch v5 · Пакетный парсинг спецификаций · API: FastAPI + Streamlit · Данные: qtool.ru / Rinscom.com")
