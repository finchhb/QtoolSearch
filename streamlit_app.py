"""
Streamlit UI for QtoolSearch v5 - Qtool.ru branded interface.
Features: resizable textarea, file uploader, auto-formatting, batch export,
copy icons on every product/answer, price source selector, parser training.
"""
import io
import requests
import streamlit as st
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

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

# API base URL
try:
    API_BASE = st.secrets.get("API_BASE", "http://localhost:8001")
except:
    API_BASE = "http://localhost:8001"


# ─── Constants ───
ISO_OPTIONS = {
    "": "— Выберите применяемость (ISO) —",
    "P": "ISO P — Сталь (углеродистая, легированная)",
    "M": "ISO M — Нержавеющая сталь",
    "K": "ISO K — Чугун",
    "N": "ISO N — Алюминий и цветные металлы",
    "S": "ISO S — Жаропрочные сплавы / Титан",
    "H": "ISO H — Закалённая сталь",
}

ISO_LABELS = {
    "P": "P — сталь",
    "M": "M — нержавеющая",
    "K": "K — чугун",
    "N": "N — цветные",
    "S": "S — титан/жаропрочные",
    "H": "H — закалённые",
}

SHAPE_LABELS = {
    "": "— не менять —",
    "C": "C — ромб 80°",
    "D": "D — ромб 55°",
    "T": "T — треугольник 60°",
    "S": "S — квадрат 90°",
    "R": "R — круглая",
}

OPERATION_LABELS = {
    "": "— не менять —",
    "finishing": "чистовая",
    "semi_finishing": "получистовая",
    "roughing": "черновая",
}

MSK = timezone(timedelta(hours=3))


def format_msk(iso_str: str) -> str:
    """Форматирует ISO-дату в MSK (UTC+3) в виде DD.MM.YYYY HH:MM MSK."""
    if not iso_str:
        return "—"
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.astimezone(MSK).strftime("%d.%m.%Y %H:%M MSK")
    except Exception:
        return iso_str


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

html, body, [class*="css"] {
    font-family: 'Golos Text', sans-serif !important;
    background-color: var(--bg-page);
}

header[data-testid="stHeader"] {
    background-color: var(--bg-header) !important;
    border-bottom: 3px solid var(--brand-orange);
}
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}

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

div[data-testid="stCheckbox"] label {
    font-size: 13px !important;
    color: var(--text-secondary) !important;
}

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

.section-title {
    font-size: 16px;
    font-weight: 700;
    color: #132238;
    margin: 24px 0 12px 0;
    padding-bottom: 8px;
    border-bottom: 2px solid #FF5A00;
    display: inline-block;
}

div[data-testid="stDownloadButton"] > button {
    background-color: #132238 !important;
    border-color: #132238 !important;
    color: #FFFFFF !important;
}
div[data-testid="stDownloadButton"] > button:hover {
    background-color: #0D1A2A !important;
    border-color: #0D1A2A !important;
}

details summary {
    font-weight: 600 !important;
    color: var(--text-primary) !important;
}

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

::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: #F1F5F9; }
::-webkit-scrollbar-thumb { background: #CBD5E1; border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: #94A3B8; }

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
.src-btn {
    display: inline-block;
}
.src-btn button {
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.src-btn button:active {
    transform: scale(0.96);
    box-shadow: inset 0 2px 6px rgba(0, 0, 0, 0.15);
}
.src-btn.active button {
    border: 2px solid #15803d !important;
    background: #ecfdf5 !important;
    color: #065f46 !important;
}
.src-badge {
    display: inline-block;
    margin-left: 6px;
    padding: 1px 8px;
    border-radius: 10px;
    background: #15803d;
    color: #FFFFFF;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
}
.src-dates {
    font-size: 11px;
    color: var(--text-secondary);
    margin-top: 6px;
}
.src-date {
    font-weight: 700;
}
.src-date.qtool {
    color: #FF5A00;
}
.src-date.rinscom {
    color: #15803d;
}
.src-date.none {
    color: #94a3b8;
}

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
.training-note {
    font-size: 12px;
    color: var(--text-secondary);
    margin-top: 8px;
}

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
DEFAULTS = {
    "query_text": "",
    "editor_expanded": False,
    "last_uploaded": None,
    "batch_results": None,
    "single_result": None,
    "debug_mode": False,
    "active_sources": ["both"],
    "source_status": None,
    "training_open": False,
    "train_query": "",
    "train_correct_skus": "",
    "train_correct_name": "",
    "train_parsed": {},
    "source_initialized": False,
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ─── Helper Functions ───
def api_request(method: str, path: str, json_data: dict = None, timeout: int = 30):
    """Make a request to the FastAPI backend with consistent error handling."""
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


def api_post_json(path: str, payload: dict, timeout: int = 30):
    """Convenience wrapper for POST JSON via api_request."""
    return api_request("POST", path, json_data=payload, timeout=timeout)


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
        active = data.get("active_source", "both")
        # Convert to list format
        if active == "both":
            st.session_state.active_sources = ["both"]
        elif active in ("qtool", "rinscom"):
            st.session_state.active_sources = [active]
    return data


def switch_sources(sources: list):
    """Switch price sources on backend."""
    data = api_post_json("/api/source/switch", {"sources": sources})
    if data and data.get("ok"):
        st.session_state.active_sources = sources
        st.success(f"✅ Источники переключены: {data.get('message', ', '.join(sources))}")
        st.rerun()
    elif data:
        st.error(f"❌ Ошибка переключения источников: {data.get('message', 'неизвестная ошибка')}")


def sync_prices(source: str = "all"):
    """Sync price lists from backend."""
    with st.spinner("Обновление прайсов..."):
        data = api_post_json("/api/sync", {"source": source})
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

    with st.spinner("Поиск в каталоге..."):
        try:
            sources = st.session_state.active_sources
            if is_batch:
                data = api_post_json("/api/batch-search", {
                    "queries": [i.query for i in items],
                    "debug": st.session_state.get("debug_mode", False),
                    "sources": sources,
                })
            else:
                data = api_post_json("/api/search", {
                    "query": st.session_state.query_text,
                    "debug": st.session_state.get("debug_mode", False),
                    "sources": sources,
                })

            if data:
                if is_batch:
                    st.session_state.batch_results = data
                    st.session_state.single_result = None
                else:
                    st.session_state.single_result = data
                    st.session_state.batch_results = None
        except Exception as e:
            st.error(f"Ошибка поиска: {e}")


def refine_search(base_code: str, iso_group: str, results_container: dict = None, line_num: str = None):
    """Refine insert search by ISO group. Updates results_container if provided."""
    data = api_post_json("/api/search/refine", {
        "base_code": base_code,
        "iso_group": iso_group,
        "limit": 5,
    })
    if data and results_container is not None and line_num is not None:
        for idx, res in enumerate(results_container.get("results", [])):
            if res.get("line_num") == line_num:
                results_container["results"][idx]["matches"] = data.get("matches", [])
                results_container["results"][idx]["selected_iso_group"] = iso_group
                break
        st.session_state.batch_results = results_container
        st.rerun()
    elif data:
        st.success(f"✅ Найдено {data.get('total_found', 0)} пластин по ISO {iso_group}")
    return data


def copy_button(text: str, key: str, label: str = "Позицию"):
    """Render a copy button that copies text to clipboard via browser JS."""
    import streamlit.components.v1 as components
    # Экранируем обратные кавычки и ${ для вставки в шаблонную строку JS
    safe_text = text.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")
    btn_id = f"copy-btn-{key}"
    html = f"""
    <button id="{btn_id}" 
            style="border:1px solid #d1d5db;background:transparent;color:#6b7280;border-radius:6px;padding:4px 8px;cursor:pointer;font-size:12px;display:inline-flex;align-items:center;gap:4px;">
      📋 <span>{label}</span>
    </button>
    <script>
    (function() {{
      const btn = document.getElementById('{btn_id}');
      if (!btn) return;
      btn.onclick = function() {{
        navigator.clipboard.writeText(`{safe_text}`).then(function() {{
          const span = btn.querySelector('span');
          if (span) {{ span.textContent = 'Скопировано!'; span.style.color = '#16a34a'; }}
          setTimeout(function() {{ if (span) {{ span.textContent = '{label}'; span.style.color = '#6b7280'; }} }}, 1200);
        }}, function() {{
          const span = btn.querySelector('span');
          if (span) {{ span.textContent = 'Ошибка'; span.style.color = '#dc2626'; }}
        }});
      }};
    }})();
    </script>
    """
    components.html(html, height=32)


def render_product_card(p: Dict[str, Any], copy_key: str, copy_label: str = "Позицию",
                        show_brand: bool = True, show_stock: bool = True,
                        price_prefix: str = ""):
    """Render a single product card with copy button. Returns None."""
    stock = p.get("stock", 0)
    stock_class = "stock-ok" if stock > 10 else ("stock-low" if stock > 0 else "stock-none")
    stock_text = f"В наличии: {stock} шт." if stock else "Нет в наличии"

    sku = p.get("sku", "—")
    name = p.get("name", "Без названия")
    price_display = p.get("price_display", "—")
    price = p.get("price", 0)
    brand = p.get("brand", "—")
    url = p.get("qtool_url", p.get("url", "#"))
    price_on_request = p.get("price_on_request", False)

    copy_text = f"{name}\nАртикул: {sku}"
    if show_brand:
        copy_text += f"\nБренд: {brand}"
    copy_text += f"\nЦена: {price_display}"
    if show_stock:
        copy_text += f"\nСклад: {stock_text}"
    copy_text += f"\nСсылка: {url}"

    st.markdown(f"""
    <div class="product-card">
        <div class="product-main">
            <div class="product-name">{name}</div>
            <div class="product-meta">
                <span class="mono-badge">{sku}</span>
                {f'<span>Бренд: {brand}</span>' if show_brand else ''}
                {f'<span class="{stock_class} product-stock">{stock_text}</span>' if show_stock else ''}
            </div>
        </div>
        <div style="display: flex; flex-direction: column; align-items: flex-end; gap: 8px; min-width: 180px;">
            <div class="product-price">{price_prefix}{price_display}</div>
            <a href="{url}" target="_blank" style="color: #FF5A00; text-decoration: none; font-size: 13px;">Открыть в каталоге →</a>
        </div>
    </div>
    """, unsafe_allow_html=True)

    col_copy, _ = st.columns([1, 4])
    with col_copy:
        copy_button(copy_text, copy_key, copy_label)


def render_iso_selector(base_code: str, key_prefix: str, current_selection: str = "",
                        on_change=None, callback_args=None):
    """Render ISO group selection dropdown. Returns selected ISO or None."""
    st.markdown(f"### 🎯 Требуется выбор применяемости (ISO) для **{base_code}**")

    selected_iso = st.selectbox(
        f"Применяемость для {base_code}",
        options=list(ISO_OPTIONS.keys()),
        format_func=lambda k: ISO_OPTIONS[k],
        key=f"{key_prefix}_iso_select",
        index=list(ISO_OPTIONS.keys()).index(current_selection) if current_selection in ISO_OPTIONS else 0,
    )

    if selected_iso and selected_iso != current_selection:
        if on_change:
            on_change(selected_iso, **(callback_args or {}))
        else:
            st.info(f"Выбрана применяемость: {ISO_OPTIONS[selected_iso]}")
    return selected_iso


# ─── Result Renderers ───
def render_single_result(result: Dict[str, Any]):
    """Render single query result."""
    if not result:
        return

    products = result.get("items", [])
    total = result.get("total", 0)

    st.markdown(f'<div class="section-title">Результаты: найдено {total}</div>', unsafe_allow_html=True)

    if result.get("group"):
        sub = result.get("sub_category", "")
        st.markdown(f'<div class="intent-pill">🎯 Категория: <strong>{result["group"]}</strong>{" → " + sub if sub else ""}</div>', unsafe_allow_html=True)

    # Копия запроса (вопроса)
    query_text = st.session_state.get("query_text", "")
    if query_text:
        col_q_copy, _ = st.columns([1, 6])
        with col_q_copy:
            copy_button(query_text, key="copy_query_single", label="Запрос")

    # ISO group selection for unknown grade
    if result.get("needs_iso_selection") and result.get("base_code"):
        render_iso_selector(
            result.get("base_code"),
            "single",
            current_selection="",
            on_change=lambda iso, **kw: refine_search(
                result.get("base_code"), iso,
                results_container={"results": [result]},
                line_num="single"
            )
        )
        # Re-read products after potential ISO refinement
        products = result.get("items", [])
        if not products:
            return

    if not products:
        st.info("Совпадений не найдено. Попробуйте изменить запрос.")
        return

    for idx, p in enumerate(products):
        render_product_card(p, copy_key=f"copy_single_{idx}")

    # Копия ответа (итоговая информация о подборе)
    answer_lines = []
    if result.get("group"):
        answer_lines.append(f"Категория: {result['group']}")
        if result.get("sub_category"):
            answer_lines.append(f"Подкатегория: {result['sub_category']}")
    answer_lines.append(f"Найдено позиций: {total}")
    for p in products:
        sku = p.get("sku", "—")
        name = p.get("name", "Без названия")
        price = p.get("price_display", "—")
        stock = p.get("stock", 0)
        answer_lines.append(f"{sku} — {name} | Цена: {price} | В наличии: {stock}")
    answer_text = "\n".join(answer_lines)
    col_a_copy, _ = st.columns([1, 6])
    with col_a_copy:
        copy_button(answer_text, key="copy_answer_single", label="Ответ")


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
        price_display = best.get("price_display", "—")

        st.markdown(f"""
        <tr>
            <td class="mono">{r.get('line_num', '')}</td>
            <td>{r.get('raw_query', '')}</td>
            <td class="mono">{r.get('qty', '') or '—'}</td>
            <td>{r.get('group', '—')}{' → ' + r.get('sub_category', '') if r.get('sub_category') else ''}</td>
            <td class="mono">{best.get('sku', '—')}</td>
            <td>{best.get('name', 'Совпадений не найдено')}</td>
            <td class="mono">{price_display}</td>
            <td><span class="{stock_class} product-stock">{stock if stock else 'нет'}</span></td>
        </tr>
        """, unsafe_allow_html=True)

    st.markdown("</tbody></table>", unsafe_allow_html=True)

    # Expandable details per line with copy icons
    for r in results:
        matches = r.get("matches", [])
        line_num = r.get("line_num", "0")

        # ISO group selection for unknown grade
        if r.get("needs_iso_selection") and r.get("base_code"):
            st.markdown(f"### 🎯 {line_num}. {r.get('raw_query')} — **Требуется выбор применяемости (ISO)**")

            current_iso = st.session_state.get(f"iso_select_{line_num}", "")
            render_iso_selector(
                r.get("base_code"),
                f"batch_{line_num}",
                current_selection=current_iso,
                on_change=lambda iso, **kw: refine_search(
                    r.get("base_code"), iso,
                    results_container=st.session_state.batch_results,
                    line_num=line_num
                )
            )

            if matches:
                with st.expander(f"📋 Варианты ({len(matches)} шт.)", expanded=True):
                    for p in matches[:5]:
                        render_product_card(
                            p,
                            copy_key=f"copy_batch_iso_{line_num}_{matches.index(p)}",
                            show_brand=True,
                            show_stock=True,
                        )
            continue

        if matches:
            with st.expander(f"📋 {line_num}. {r.get('raw_query')} — {len(matches)} вариантов"):
                for p in matches[:5]:
                    render_product_card(
                        p,
                        copy_key=f"copy_batch_{line_num}_{matches.index(p)}",
                        show_brand=True,
                        show_stock=True,
                    )


# ─── Parser Training Interface ───
@st.cache_data(ttl=300)
def _cached_training_count():
    """Cached training example count."""
    return api_request("GET", "/api/training/count")


@st.cache_data(ttl=300)
def _cached_training_csv():
    """Cached training CSV download."""
    return api_request("GET", "/api/training/csv")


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

    parsed = st.session_state.train_parsed

    col1, col2 = st.columns(2)
    with col1:
        correct_iso = st.selectbox(
            "Правильная группа ISO",
            options=["", "P", "M", "K", "N", "S", "H"],
            format_func=lambda x: {"": "— не менять —", **ISO_LABELS}[x],
            index=0 if not parsed.get("iso") else (["", "P", "M", "K", "N", "S", "H"].index(parsed.get("iso", "")) if parsed.get("iso") in ["P", "M", "K", "N", "S", "H"] else 0),
            key="train_iso",
        )
        correct_operation = st.selectbox(
            "Правильный вид обработки",
            options=["", "finishing", "semi_finishing", "roughing"],
            format_func=lambda x: OPERATION_LABELS[x],
            key="train_operation",
        )
        correct_shape = st.selectbox(
            "Форма пластины (ISO)",
            options=["", "C", "D", "V", "E", "M", "T", "W", "S", "R", "H", "O", "P", "L", "A", "B", "K"],
            format_func=lambda x: SHAPE_LABELS.get(x, f"{x} — не менять") if x else "— не менять —",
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
        csv_data = _cached_training_csv()
        if csv_data:
            st.download_button(
                label="⬇ Скачать training_examples.csv",
                data=csv_data,
                file_name="training_examples.csv",
                mime="text/csv",
                use_container_width=True,
            )

    # Show saved examples count (cached)
    count_data = _cached_training_count()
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
with st.container():
    st.markdown('<div class="source-selector">', unsafe_allow_html=True)

    col_src1, col_src2, col_src3, col_src4 = st.columns([1, 1, 1, 2])
    with col_src1:
        qtool_selected = st.checkbox("🏪 Qtool.ru", value="qtool" in st.session_state.active_sources, key="src_qtool")
    with col_src2:
        rinscom_selected = st.checkbox("🏭 Rinscom.com", value="rinscom" in st.session_state.active_sources, key="src_rinscom")
    with col_src3:
        both_selected = st.checkbox("🔀 Оба источника", value="both" in st.session_state.active_sources, key="src_both")
    with col_src4:
        if st.button("⬇ Синхр. прайсов", key="src_sync", use_container_width=True):
            sync_prices("all")

    # Build active sources list
    new_sources = []
    if qtool_selected:
        new_sources.append("qtool")
    if rinscom_selected:
        new_sources.append("rinscom")
    if both_selected:
        new_sources = ["both"]

    if new_sources != st.session_state.active_sources:
        st.session_state.active_sources = new_sources
        switch_sources(new_sources)

    # Status display
    if st.session_state.source_status:
        src = st.session_state.source_status
        price_dates = src.get("price_dates", {})
        qtool_date = format_msk(price_dates.get("qtool", ""))
        
        # Collect all Rinscom dates
        rinscom_dates = []
        for key, value in price_dates.items():
            if key.startswith("rinscom_"):
                name = key.replace("rinscom_", "").replace("_", " ").title()
                formatted = format_msk(value)
                rinscom_dates.append(f"{name}: <b>{formatted}</b>")
        
        rinscom_display = " &nbsp;|&nbsp; ".join(rinscom_dates) if rinscom_dates else f"Rinscom.com: <b>{format_msk(price_dates.get('rinscom', ''))}</b>"
        
        st.markdown(f"""
        <div class="status-indicator">
            <span class="status-dot"></span>
            <span>Источник: <b>{src.get('source_label', src.get('active_source', '—'))}</b> | 
           позиций: <b>{src.get('total', 0)}</b> | в наличии: <b>{src.get('in_stock', 0)}</b></span>
        </div>
        <div class="status-indicator" style="margin-top: 4px;">
            <span style="font-size: 11px; color: #64748B;">qtool.ru: <b>{qtool_date}</b> &nbsp;|&nbsp; {rinscom_display}</span>
        </div>
        """, unsafe_allow_html=True)
    else:
        if st.button("🔄 Обновить статус", key="src_refresh"):
            fetch_source_status()
            st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

# Auto-sync on first load
if not st.session_state.source_initialized:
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
st.caption("QtoolSearch v5.1 · Пакетный парсинг спецификаций · API: FastAPI + Streamlit · Данные: qtool.ru / Rinscom.com")