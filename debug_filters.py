import importlib
import sys

# Force reload modules
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])

from src.catalog_search import CatalogSearchEngine, Query

# Create test engine with test items
ITEMS = [
    {"id": "S16Q-SCLCR-12", "sku": "S16Q-SCLCR-12", "name": "S16Q-SCLCR-12-M-A Державка расточная",
     "brand": "TestBrand", "family": "holder", "category": "holder_internal", "section": "", "subsection": "",
     "stock": 10, "price": 1000.0, "currency": "RUB", "price_on_request": False, "active": True,
     "url": "https://qtool.ru/item/S16Q-SCLCR-12", "attrs": {"holder_code": "S16Q-SCLCR-12-M-A"}},
    {"id": "PCLNR2525M12", "sku": "PCLNR2525M12", "name": "PCLNR2525M12 Державка для наружного точения",
     "brand": "TestBrand", "family": "holder", "category": "holder_external", "section": "", "subsection": "",
     "stock": 10, "price": 1000.0, "currency": "RUB", "price_on_request": False, "active": True,
     "url": "https://qtool.ru/item/PCLNR2525M12", "attrs": {"holder_code": "PCLNR2525M12"}},
]

engine = CatalogSearchEngine(ITEMS)

# Test query
q = Query("расточная державка под CCMT1204", engine._insert_prefixes)
print(f'family: {q.family}')
print(f'compat_insert: {q.compat_insert}')
print(f'compat_shape: {q.compat_shape}')
print(f'compat_clearance: {q.compat_clearance}')
print(f'compat_size: {q.compat_size}')

# Get filters
filters = engine._filters(q, q.family)
print(f'\nFilters:')
for name, hard, fn in filters:
    print(f'  {name}: hard={hard}')

# Test each filter on each item
print(f'\nFilter results:')
for it in ITEMS:
    print(f'\n{it["sku"]}:')
    for name, hard, fn in filters:
        try:
            result = fn(it)
            print(f'  {name}: {result}')
        except Exception as e:
            print(f'  {name}: ERROR - {e}')

# Now test the actual search
res = engine.search("расточная державка под CCMT1204")
print(f'\nSearch results:')
print(f'  family: {res["family"]}')
print(f'  level: {res["level"]}')
print(f'  total_found: {res["total_found"]}')
print(f'  products: {[p["sku"] for p in res["products"]]}')
print(f'  relaxations: {res["relaxations"]}')