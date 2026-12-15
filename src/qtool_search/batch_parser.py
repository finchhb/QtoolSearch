"""
Batch parser module for QtoolSearch v5.
Handles multiline text cleaning, Excel/CSV parsing, and batch result export.
Includes v5 features: Cyrillic normalization, 'Количество' removal, ISO clamp cross-matching.
"""
import io
import re
from dataclasses import dataclass
from typing import List, Optional

import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill


STOP_HEADERS_RE = re.compile(
    r"^(№|n|п/п|наименование|номенклатура|инструмент|описание|товар|обозначение|марка|позиция|кол-во|количество|ед\.?\s*изм\.?|цена|сумма|итого|всего)$",
    re.IGNORECASE,
)

TRAILING_QTY_PRICE_RE = re.compile(
    r"\s+\d+(?:[\s.,]\d+)*\s*(?:шт|упак|компл|набор|ед|руб|р|₽)\.?\s*$",
    re.IGNORECASE,
)

LEADING_BULLET_RE = re.compile(r"^\s*(?:\d+[\.\)\-:]|[\-\*\•])\s+")

NAME_HEADER_KEYWORDS = ("наименование", "номенклатура", "инструмент", "описание", "товар", "обозначение", "марка", "item", "name")
QTY_HEADER_KEYWORDS = ("кол-во", "количество", "шт", "qty", "заказ", "потребность")

# v5: Кириллица -> латиница для кодов инструментов (омоглифы и раскладка)
CYR_TO_LAT = str.maketrans(
    "АВЕКМНОРСТХУавекмнорстху",
    "ABEKMHOPCTXYabekmhopctxy"
)

# v5: Регулярка для удаления слова "Количество" с предшествующим дефисом/тире
TRAILING_QTY_WORD_RE = re.compile(
    r"[\s\-–—]+количество\b.*$",
    re.IGNORECASE,
)

# v5: Паттерн сплава (grade suffix) - 1-4 буквы + 3-4 цифры + опционально буква/цифра
GRADE_SUFFIX_RE = re.compile(r"[-–]([A-Z]{1,4}\d{3,4}[A-Z0-9]*)$")


@dataclass
class BatchItem:
    index: int
    query: str
    qty: Optional[int] = None


def clean_single_line(raw_line: str) -> str:
    """Clean a single line from table/text input."""
    line = raw_line.strip()
    if not line:
        return ""

    # v5: Remove "Количество" suffix (e.g., " - Количество 20 шт", " - Количество")
    line = TRAILING_QTY_WORD_RE.sub("", line).strip()

    # v5: Normalize Cyrillic letters in ISO codes to Latin (e.g., "М" -> "M", "С" -> "C")
    # This handles cases like "DCLNR2525М12" where М is Cyrillic
    tokens = line.split()
    normalized_tokens = []
    for tok in tokens:
        # If token contains digits and looks like a tool code (has letters + digits)
        if re.search(r"\d", tok) and re.search(r"[A-Za-zА-Яа-яЁё]{2,}", tok):
            # Translate Cyrillic omoglyphs to Latin
            tok = tok.translate(CYR_TO_LAT).upper()
        normalized_tokens.append(tok)
    line = " ".join(normalized_tokens)

    # If line has tabs (copied from Excel)
    if "\t" in line:
        cells = [c.strip() for c in line.split("\t") if c.strip()]
        text_cells = [
            c for c in cells
            if not re.match(r"^\d+(?:[\s.,]\d+)*\s*(?:шт|упак|компл|руб|₽)?$", c, re.IGNORECASE)
        ]
        line = " ".join(text_cells)

    line = LEADING_BULLET_RE.sub("", line).strip()
    line = TRAILING_QTY_PRICE_RE.sub("", line).strip()

    if len(line) < 2 or STOP_HEADERS_RE.match(line):
        return ""

    return line


def parse_multiline_text(raw_text: str) -> List[BatchItem]:
    """Parse multiline text input into BatchItem list."""
    items: List[BatchItem] = []
    for raw_line in raw_text.splitlines():
        cleaned = clean_single_line(raw_line)
        if cleaned:
            items.append(BatchItem(index=len(items) + 1, query=cleaned))
    return items


def format_items_as_numbered_text(items: List[BatchItem]) -> str:
    """Format BatchItem list as numbered text for display."""
    if not items:
        return ""
    if len(items) == 1:
        return items[0].query
    return "\n".join(f"{item.index}. {item.query}" for item in items)


def parse_uploaded_table(file_bytes: bytes, filename: str) -> List[BatchItem]:
    """Parse uploaded Excel/CSV file into BatchItem list."""
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    
    if ext in ("xlsx", "xls"):
        df = pd.read_excel(io.BytesIO(file_bytes), header=None, nrows=500)
    elif ext == "csv":
        for enc in ("utf-8-sig", "cp1251", "utf-8"):
            try:
                df = pd.read_csv(io.BytesIO(file_bytes), header=None, sep=None, engine="python", encoding=enc, nrows=500)
                break
            except Exception:
                continue
        else:
            raise ValueError("Не удалось определить кодировку CSV-файла")
    else:
        raise ValueError(f"Неподдерживаемый формат файла: .{ext}")

    df = df.dropna(how="all").reset_index(drop=True)
    if df.empty:
        return []

    name_col_idx: Optional[int] = None
    qty_col_idx: Optional[int] = None
    header_row_idx: int = -1

    # 1. Search for header row in first 10 rows
    for r_idx in range(min(10, len(df))):
        row_vals = [str(v).strip().lower() if pd.notna(v) else "" for v in df.iloc[r_idx]]
        for c_idx, val in enumerate(row_vals):
            if any(k in val for k in NAME_HEADER_KEYWORDS) and name_col_idx is None:
                name_col_idx = c_idx
                header_row_idx = r_idx
            elif any(k in val for k in QTY_HEADER_KEYWORDS) and qty_col_idx is None:
                qty_col_idx = c_idx

    # 2. If header not found, find column with highest average text length
    if name_col_idx is None:
        best_score = -1.0
        for c_idx in range(df.shape[1]):
            col_series = df.iloc[:, c_idx].dropna().astype(str).str.strip()
            if col_series.empty:
                continue
            non_numeric = col_series[~col_series.str.match(r"^[\d\s.,\-]+$")]
            if len(non_numeric) < len(col_series) * 0.4:
                continue
            avg_len = non_numeric.str.len().mean()
            if avg_len > best_score:
                best_score = avg_len
                name_col_idx = c_idx

    if name_col_idx is None:
        name_col_idx = 0

    start_row = header_row_idx + 1 if header_row_idx >= 0 else 0
    items: List[BatchItem] = []

    for r_idx in range(start_row, len(df)):
        raw_name = df.iloc[r_idx, name_col_idx]
        if pd.isna(raw_name):
            continue
        cleaned = clean_single_line(str(raw_name))
        if not cleaned:
            continue

        qty_val: Optional[int] = None
        if qty_col_idx is not None and pd.notna(df.iloc[r_idx, qty_col_idx]):
            qty_str = re.sub(r"[^\d]", "", str(df.iloc[r_idx, qty_col_idx]))
            if qty_str:
                qty_val = int(qty_str)

        items.append(BatchItem(index=len(items) + 1, query=cleaned, qty=qty_val))

    return items


def export_batch_results_to_xlsx(batch_results: List[dict]) -> bytes:
    """Generate Excel file with batch search results."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Подбор Qtool.ru"

    headers = [
        "№", "Запрос клиента", "Запрошено (шт)", "Категория",
        "Артикул Qtool", "Наименование в каталоге", "Бренд",
        "Цена (₽)", "В наличии (шт)", "Ссылка", "Выбранная применяемость (ISO)"
    ]
    ws.append(headers)

    header_fill = PatternFill(start_color="132238", end_color="132238", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font

    for row in batch_results:
        matches = row.get("matches") or []
        best = matches[0] if matches else {}
        # v5: Get selected ISO group if available
        selected_iso = row.get("selected_iso_group", "")
        ws.append([
            row.get("line_num"),
            row.get("raw_query"),
            row.get("qty") or "",
            row.get("group") or "Не определено",
            best.get("sku", "—"),
            best.get("name", "Совпадений не найдено"),
            best.get("brand", ""),
            best.get("price", ""),
            best.get("stock", ""),
            best.get("url", ""),
            selected_iso,
        ])

    # Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# v5: Helper functions for grade stripping and ISO clamp cross-matching

def normalize_iso_codes_in_text(text: str) -> str:
    """Normalize Cyrillic letters in tool codes to Latin.
    
    Example: "DCLNR2525М12" -> "DCLNR2525M12"
    """
    tokens = text.split()
    result = []
    for tok in tokens:
        # If token contains digits and looks like a tool code
        if re.search(r"\d", tok) and re.search(r"[A-Za-zА-Яа-яЁё]{2,}", tok):
            tok = tok.translate(CYR_TO_LAT).upper()
        result.append(tok)
    return " ".join(result)


def split_insert_code_and_grade(code: str) -> tuple[str, str | None]:
    """Split insert code from unknown grade suffix.
    
    Example: "MGMN200-M-HS8133" -> ("MGMN200-M", "HS8133")
    Example: "CNMG120408-KT3150" -> ("CNMG120408", "KT3150") if KT3150 not in catalog grades
    
    Returns (base_code, grade_suffix_or_None)
    """
    if not code:
        return code, None
    
    m = GRADE_SUFFIX_RE.search(code.upper())
    if m:
        grade = m.group(1)
        base_code = code[:m.start()].rstrip("-–")
        return base_code, grade
    return code, None


def is_known_qtool_grade(grade: str) -> bool:
    """Check if grade is a known Qtool.ru catalog grade."""
    known_grades = {
        "KT3150", "KT8286", "KT3263B", "KT8254", "KT8296",
        "KT3263", "KT8125", "KT8255", "KT8305", "KT8320",
        "KT3250", "KT3260", "KT3280", "KT3290", "KT3300",
    }
    # Competitor grades (should return False to trigger ISO selection)
    competitor_grades = {"SD2136", "HR8125", "HS5125", "HS8133"}
    if grade.upper() in competitor_grades:
        return False
    return grade.upper() in known_grades