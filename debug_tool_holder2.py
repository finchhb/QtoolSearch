import importlib, sys
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])
from src.catalog_search import CatalogSearchEngine, Query
from src.classifier import config as classifier_config

ITEMS = [
    {"id": "SBHA12-20", "sku": "SBHA12-20", "name": "SBHA12-20 держатель осевого инструмента токарного станка",
     "brand": "TestBrand", "family": "accessory", "category": "tool_holder", "section": "", "subsection": "",
     "stock": 5, "price": 5000.0, "currency": "RUB", "price_on_request": False, "active": True,
     "url": "https://qtool.ru/item/SBHA12-20", "attrs": {}},
    {"id": "SBHA20-32", "sku": "SBHA20-32", "name": "SBHA20-32 держатель осевого инструмента токарного станка",
     "brand": "TestBrand", "family": "accessory", "category": "tool_holder", "section": "", "subsection": "",
     "stock": 3, "price": 5200.0, "currency": "RUB", "price_on_request": False, "active": True,
     "url": "https://qtool.ru/item/SBHA20-32", "attrs": {}},
]

engine = CatalogSearchEngine(ITEMS)

q = Query("держатель осевого инструмента под хвостовик 20", engine._insert_prefixes)
print('category_target:', q.category_target)
if q.category_target:
    print('  root_group_key:', q.category_target.root_group_key)
    print('  leaf_key:', q.category_target.leaf_key)
    print('  url_prefixes:', q.category_target.url_prefixes)
    print('  fallback_prefixes:', q.category_target.fallback_prefixes)

# Check leaf info
leaf_info = classifier_config.config.get_leaf_info(q.category_target.root_group_key, q.category_target.leaf_key)
print('leaf_info category_names:', leaf_info.get('category_names', []))

# Test URL filter
for it in ITEMS:
    url = it.get("url") or ""
    cat = it.get("category", "")
    print(f'\n{it["sku"]}: url={url}, cat={cat}')
    
    # Check URL filter logic
    url_prefixes = q.category_target.url_prefixes
    is_catalog_url = any(prefix.strip('/') in url for prefix in url_prefixes)
    print(f'  is_catalog_url: {is_catalog_url}')
    
    if not is_catalog_url:
        category_names = leaf_info.get("category_names", [])
        print(f'  category_names: {category_names}')
        match = cat in category_names if category_names else True
        print(f'  category match: {match}')

# Run search
res = engine.search("держатель осевого инструмента под хвостовик 20")
print('\nSearch results:')
print('  family:', res['family'])
print('  products:', [p['sku'] for p in res['products']])
print('  relaxations:', res['relaxations'])