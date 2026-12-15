from src.catalog_search import Query

test_cases = [
    'CNMG 120408',
    'DCGT 11',
    'APMT 1604',
    'WNMG 08',
    'SCLCR 2525',
    'MCLNR 2020',
    'BAP 400R 63',
    'KM12 50',
    'EMR 63',
]

for tc in test_cases:
    q = Query(tc)
    print(f'{tc}: family={q.family}, hints={q.category_hints}, insert_code={q.insert_code}, holder_code={q.holder_code}, series={q.attrs.get("facemill_series")}')