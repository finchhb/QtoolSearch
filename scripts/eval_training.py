"""scripts/eval_training.py - Валидация поиска QtoolSearch на обучающих примерах.

Прогоняет все запросы из data/training_examples.csv через поисковый движок
CatalogSearchEngine и сравнивает результаты с эталонными артикулами (kolonka correct_skus).

Выводит в консоль:
- Hit Rate для Топ-1, Топ-5, Топ-10
- Список промахов (misses)
- Список неверных результатов (wrong)

Сохраняет отчет в файл eval_report.md.
"""

import csv
import os
import sys

# Добавляем корень проекта в путь, чтобы импортировать src.*
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.catalog_search import CatalogSearchEngine  # noqa: E402

CSV_PATH = os.path.join("data", "training_examples.csv")
REPORT_PATH = os.path.join("eval_report.md")


def load_training_rows(csv_path: str):
    """Читает training_examples.csv (разделитель ;) и возвращает список строк."""
    rows = []
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for r in reader:
            if (r.get("query") or "").strip():
                rows.append(r)
    return rows


def evaluate(engine: CatalogSearchEngine, csv_path: str = CSV_PATH):
    """Запускает валидацию и возвращает статистику."""
    rows = load_training_rows(csv_path)

    total = 0
    hits_top_1 = 0
    hits_top_5 = 0
    hits_top_10 = 0
    misses = []
    wrongs = []

    for row in rows:
        query = (row.get("query") or "").strip()
        expected_raw = row.get("correct_skus") or ""

        # Пропускаем строки без эталонных ответов
        if not expected_raw.strip():
            continue

        # Парсим эталонные артикулы (разделены ; )
        expected_skus = [s.strip() for s in expected_raw.split(";") if s.strip()]

        # Вызов поискового движка
        result = engine.search(query, limit=10, in_stock_only=True)
        result_skus = [p.get("sku", "") for p in result.get("products", [])]

        total += 1

        found_top_1 = any(sku in result_skus[:1] for sku in expected_skus)
        found_top_5 = any(sku in result_skus[:5] for sku in expected_skus)
        found_top_10 = any(sku in result_skus[:10] for sku in expected_skus)

        if found_top_1:
            hits_top_1 += 1
            hits_top_5 += 1
            hits_top_10 += 1
        elif found_top_5:
            hits_top_5 += 1
            hits_top_10 += 1
        elif found_top_10:
            hits_top_10 += 1
        else:
            misses.append({
                "query": query,
                "expected": expected_skus,
                "got": result_skus[:5],
                "level": result.get("level", ""),
                "family": result.get("family", ""),
            })
            wrongs.append({
                "query": query,
                "expected": expected_skus,
                "got": result_skus[:10],
            })

    stats = {
        "total": total,
        "hits_top_1": hits_top_1,
        "hits_top_5": hits_top_5,
        "hits_top_10": hits_top_10,
        "misses": misses,
        "wrongs": wrongs,
    }
    return stats


def print_report(stats):
    """Выводит отчет в консоль."""
    total = stats["total"]
    if total == 0:
        print("Нет запросов для валидации.")
        return

    p1 = stats["hits_top_1"] / total * 100
    p5 = stats["hits_top_5"] / total * 100
    p10 = stats["hits_top_10"] / total * 100

    print(f"Всего запросов: {total}")
    print(f"Точность в Топ-1: {p1:.2f}%")
    print(f"Точность в Топ-5: {p5:.2f}%")
    print(f"Точность в Топ-10: {p10:.2f}%")
    print(f"Промахи (не найдено в топ-10): {len(stats['misses'])}")
    print(f"Неверные результаты: {len(stats['wrongs'])}")

    if stats["misses"]:
        print("\n--- Промахи (не найдено в топ-10) ---")
        for m in stats["misses"]:
            print(f"\nЗапрос: {m['query']}")
            print(f"  Ожидалось: {m['expected']}")
            print(f"  Получено: {m['got']}")
            print(f"  Уровень: {m['level']}, группа: {m['family']}")


def save_report(stats, report_path: str = REPORT_PATH):
    """Сохраняет отчет в markdown-файл."""
    total = stats["total"]
    lines = [
        "# Отчет валидации training_examples.csv",
        "",
        f"Всего запросов: {total}",
        "",
        "| Метрика | Значение |",
        "|---------|----------|",
    ]
    if total > 0:
        p1 = stats["hits_top_1"] / total * 100
        p5 = stats["hits_top_5"] / total * 100
        p10 = stats["hits_top_10"] / total * 100
        lines.extend([
            f"| Топ-1 | {p1:.2f}% |",
            f"| Топ-5 | {p5:.2f}% |",
            f"| Топ-10 | {p10:.2f}% |",
            f"| Промахи (не в топ-10) | {len(stats['misses'])} |",
            f"| Неверные результаты | {len(stats['wrongs'])} |",
        ])
    lines.extend(["", "## Промахи", ""])

    if stats["misses"]:
        lines.append("| Запрос | Ожидалось | Получено | Уровень | Группа |")
        lines.append("|--------|-----------|----------|---------|--------|")
        for m in stats["misses"]:
            lines.append(
                f"| {m['query']} | {', '.join(m['expected'])} | "
                f"{', '.join(m['got'])} | {m['level']} | {m['family']} |"
            )
    else:
        lines.append("Промахов не найдено.")

    lines.extend(["", "## Все результаты", ""])
    if stats["wrongs"]:
        lines.append("| Запрос | Ожидалось | Получено (топ-10) |")
        lines.append("|--------|-----------|-------------------|")
        for w in stats["wrongs"]:
            lines.append(
                f"| {w['query']} | {', '.join(w['expected'])} | {', '.join(w['got'])} |"
            )
    else:
        lines.append("Неверных результатов не найдено.")

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"\nОтчет сохранен в {report_path}")


def main():
    engine = CatalogSearchEngine()
    loaded = engine.reload()
    print(f"Загружено позиций из каталога сайта: {loaded}")

    stats = evaluate(engine)
    print_report(stats)
    save_report(stats)


if __name__ == "__main__":
    main()
