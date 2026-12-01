import importlib, sys
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])
from src.catalog_search import CatalogSearchEngine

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

# Test BAP 400R 63 fix
res = engine.search("BAP 400R 63")
print('Query: BAP 400R 63')
print('  family:', res['family'])
print('  products:', [p['sku'] for p in res['products']])

res = engine.search("корпус фрезы под пластину APMT1604")
print('\nQuery: корпус фрезы под пластину APMT1604')
print('  family:', res['family'])
print('  products:', [p['sku'] for p in res['products']])

res = engine.search("фреза под пластину APMT1604")
print('\nQuery: фреза под пластину APMT1604')
print('  family:', res['family'])
print('  products:', [p['sku'] for p in res['products']])