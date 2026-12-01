import importlib
import sys

# Force reload modules
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])
if 'src.classifier.config' in sys.modules:
    importlib.reload(sys.modules['src.classifier.config'])

from src.catalog_search import CatalogSearchEngine, Query
from src.classifier import config as classifier_config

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
print(f'category_target: {q.category_target}')

# Manually test the filter
if q.category_target:
    url_prefixes = q.category_target.url_prefixes
    exclude_prefixes = q.category_target.exclude_prefixes
    
    leaf_info = None
    if q.category_target.root_group_key and q.category_target.leaf_key:
        leaf_info = classifier_config.config.get_leaf_info(q.category_target.root_group_key, q.category_target.leaf_key)
    category_names = leaf_info.get("category_names", []) if leaf_info else []
    
    print(f'url_prefixes: {url_prefixes}')
    print(f'category_names: {category_names}')
    
    for it in ITEMS:
        url = it.get("url") or ""
        is_catalog_url = any(prefix.strip('/') in url for prefix in url_prefixes) or \
                        any(prefix.strip('/') in url for prefix in exclude_prefixes)
        cat = it.get("category", "")
        print(f'  {it["sku"]}: url={url}, is_catalog_url={is_catalog_url}, cat={cat}')
        
        if not is_catalog_url:
            if category_names:
                match = cat in category_names
                print(f'    category_names match: {match}')
            else:
                leaf_url_parts = []
                for prefix in url_prefixes:
                    parts = [p for p in prefix.strip('/').split('/') if p]
                    if len(parts) >= 2:
                        leaf_url_parts.extend(parts[-2:])
                match = any(part in cat for part in leaf_url_parts) if leaf_url_parts else True
                print(f'    leaf_url_parts: {leaf_url_parts}, match: {match}')

# Test search
res = engine.search("расточная державка под CCMT1204")
print(f'\nSearch results:')
print(f'  family: {res["family"]}')
print(f'  level: {res["level"]}')
print(f'  total_found: {res["total_found"]}')
print(f'  products: {[p["sku"] for p in res["products"]]}')
print(f'  relaxations: {res["relaxations"]}')