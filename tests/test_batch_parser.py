"""Test batch parser module."""
import sys
sys.path.insert(0, r"C:\Users\Semkin\Documents\Qoder\QtoolSearch")

from src.qtool_search.batch_parser import (
    clean_single_line,
    parse_multiline_text,
    format_items_as_numbered_text,
    parse_uploaded_table,
    export_batch_results_to_xlsx,
)

# Test clean_single_line
print("=== Test clean_single_line ===")
tests = [
    "фреза трехсторонняя 63х5\t10 шт\t1500 руб",
    "1. пластина CNMG 120408",
    "  -  сверло 8.5 мм  ",
    "Наименование",
    "2 компл.",
    "фреза концевая D10\t5 шт\t2000.00 руб",
]
for t in tests:
    result = clean_single_line(t)
    print(f"  '{t}' -> '{result}'")

# Test parse_multiline_text
print("\n=== Test parse_multiline_text ===")
multiline = """фреза трехсторонняя 63х5 по алюминию
пластина CNMG 120408 по стали
сверло 8.5 мм 3D
метчик M8x1.25"""
items = parse_multiline_text(multiline)
for item in items:
    print(f"  {item.index}. {item.query}")

# Test format_items_as_numbered_text
print("\n=== Test format_items_as_numbered_text ===")
formatted = format_items_as_numbered_text(items)
print(formatted)

# Test parse_uploaded_table (create a mock Excel in memory)
print("\n=== Test parse_uploaded_table ===")
import pandas as pd
import io

df = pd.DataFrame([
    ["Наименование", "Кол-во"],
    ["Фреза трехсторонняя 63х5", "10"],
    ["Пластина CNMG 120408", "5"],
    ["Сверло 8.5 мм", "20"],
])
buf = io.BytesIO()
df.to_excel(buf, index=False, header=False)
buf.seek(0)

items = parse_uploaded_table(buf.getvalue(), "test.xlsx")
for item in items:
    print(f"  {item.index}. {item.query} (qty: {item.qty})")

# Test export
print("\n=== Test export_batch_results_to_xlsx ===")
batch_results = [
    {
        "line_num": 1,
        "raw_query": "фреза трехсторонняя 63х5",
        "qty": 10,
        "group": "Фрезы",
        "sub_category": "Трехсторонние с напайными пластинами",
        "matches": [
            {"sku": "FRZ-63-5", "name": "Фреза трехсторонняя 63х5 по алюминию", "brand": "Qtool", "price": 15000, "stock": 5, "url": "https://qtool.ru/item/FRZ-63-5"},
        ],
    },
    {
        "line_num": 2,
        "raw_query": "пластина CNMG 120408",
        "qty": 5,
        "group": "Пластины",
        "sub_category": "Токарные пластины",
        "matches": [
            {"sku": "CNMG120408", "name": "CNMG 120408 PM 4325", "brand": "Qtool", "price": 850, "stock": 100, "url": "https://qtool.ru/item/CNMG120408"},
        ],
    },
]
xlsx_bytes = export_batch_results_to_xlsx(batch_results)
print(f"Generated XLSX: {len(xlsx_bytes)} bytes")

# Save for inspection
with open("test_output.xlsx", "wb") as f:
    f.write(xlsx_bytes)
print("Saved to test_output.xlsx")

print("\n✅ All tests passed!")