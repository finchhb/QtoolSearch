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

q = Query("корпус фрезы под пластину APMT1604", engine._insert_prefixes)
print('Query: корпус фрезы под пластину APMT1604')
print('  family:', q.family)
print('  compat_insert:', q.compat_insert)
print('  category_target:', q.category_target)
if q.category_target:
    print('  root_group_key:', q.category_target.root_group_key)
    print('  leaf_key:', q.category_target.leaf_key)
    print('  url_prefixes:', q.category_target.url_prefixes)
    print('  fallback_prefixes:', q.category_target.fallback_prefixes)

# Check leaf info
if q.category_target:
    leaf_info = classifier_config.config.get_leaf_info(q.category_target.root_group_key, q.category_target.leaf_key)
    print('leaf_info category_names:', leaf_info.get('category_names', []))

# Test URL filter
for it in ITEMS:
    url = it.get("url") or ""
    cat = it.get("category", "")
    print(f'\n{it["sku"]}: url={url}, cat={cat}')
    
    url_prefixes = q.category_target.url_prefixes if q.category_target else []
    is_catalog_url = any(prefix.strip('/') in url for prefix in url_prefixes) if url_prefixes else True
    print(f'  is_catalog_url: {is_catalog_url}')
    
    if not is_catalog_url and q.category_target:
        leaf_info = classifier_config.config.get_leaf_info(q.category_target.root_group_key, q.category_target.leaf_key)
        category_names = leaf_info.get("category_names", [])
        print(f'  category_names: {category_names}')
        match = cat in category_names if category_names else True
        print(f'  category match: {match}')

# Run search
res = engine.search("корпус фрезы под пластину APMT1604")
print('\nSearch results:')
print('  family:', res['family'])
print('  products:', [p['sku'] for p in res['products']])
print('  relaxations:', res['relaxations'])