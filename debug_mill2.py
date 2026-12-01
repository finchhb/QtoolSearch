import importlib, sys
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])
from src.catalog_search import CatalogSearchEngine, Query
from src.classifier import config as classifier_config

ITEMS = [
    {"id": "BAP400R-63", "sku": "BAP400R-63", "name": "BAP 400R 63-22-4T под APMT1604** корпусная фреза",
     "brand": "TestBrand", "family": "mill", "category": "face_mill", "section": "", "subsection": "",
     "stock": 10, "price": 1000.0, "currency": "RUB", "price_on_request": False, "active": True,
     "url": "https://qtool.ru/item/BAP400R-63", "attrs": {"diameter_mm": 63.0, "bore_mm": 22.0, "teeth": 4}},
    {"id": "BAP400R-125", "sku": "BAP400R-125", "name": "BAP 400R 125-40-7T под APMT1604** корпусная фреза",
     "brand": "TestBrand", "family": "mill", "category": "face_mill", "section": "", "subsection": "",
     "stock": 10, "price": 1000.0, "currency": "RUB", "price_on_request": False, "active": True,
     "url": "https://qtool.ru/item/BAP400R-125", "attrs": {"diameter_mm": 125.0, "bore_mm": 40.0, "teeth": 7}},
]

engine = CatalogSearchEngine(ITEMS)

# Test "фреза под APMT1604"
q = Query("фреза под APMT1604", engine._insert_prefixes)
print('Query: фреза под APMT1604')
print('  family:', q.family)
print('  compat_insert:', q.compat_insert)
print('  category_target:', q.category_target)
if q.category_target:
    print('  leaf_key:', q.category_target.leaf_key)

res = engine.search("фреза под APMT1604")
print('\nSearch: фреза под APMT1604')
print('  products:', [p['sku'] for p in res['products']])
print('  level:', res['level'])
print('  relaxations:', res['relaxations'])

# Test "фреза 120 под APMT"
q2 = Query("фреза 120 под APMT", engine._insert_prefixes)
print('\nQuery: фреза 120 под APMT')
print('  family:', q2.family)
print('  compat_insert:', q2.compat_insert)
print('  attrs:', q2.attrs)

res2 = engine.search("фреза 120 под APMT")
print('\nSearch: фреза 120 под APMT')
print('  products:', [p['sku'] for p in res2['products']])
print('  level:', res2['level'])
print('  relaxations:', res2['relaxations'])