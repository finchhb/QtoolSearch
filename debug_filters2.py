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
print(f'compat_size: {q.compat_size}')
print(f'holder_code: {q.holder_code}')

# Check condition
print(f'\nq.compat_insert or (q.compat_shape and q.compat_size): {q.compat_insert or (q.compat_shape and q.compat_size)}')
print(f'q.holder_code: {q.holder_code}')

# Get filters with debug
fam = q.family
a = q.attrs
out = []

# v3: URL prefix filtering
if q.category_target:
    url_prefixes = q.category_target.url_prefixes
    exclude_prefixes = q.category_target.exclude_prefixes
    leaf_info = None
    if q.category_target.root_group_key and q.category_target.leaf_key:
        from src.classifier import config as classifier_config
        leaf_info = classifier_config.config.get_leaf_info(q.category_target.root_group_key, q.category_target.leaf_key)
    category_names = leaf_info.get("category_names", []) if leaf_info else []
    
    if url_prefixes:
        def url_prefix_filter(it):
            url = it.get("url") or it.get("qtool_url") or ""
            is_catalog_url = any(prefix.strip('/') in url for prefix in url_prefixes) or \
                            any(prefix.strip('/') in url for prefix in exclude_prefixes)
            if not is_catalog_url:
                cat = it.get("category", "")
                if category_names:
                    return cat in category_names
                leaf_url_parts = []
                for prefix in url_prefixes:
                    parts = [p for p in prefix.strip('/').split('/') if p]
                    if len(parts) >= 2:
                        leaf_url_parts.extend(parts[-2:])
                return any(part in cat for part in leaf_url_parts) if leaf_url_parts else True
            included = any(url.startswith(prefix) for prefix in url_prefixes)
            excluded = any(url.startswith(prefix) for prefix in exclude_prefixes)
            return included and not excluded
        out.append(("раздел каталога (URL)", True, url_prefix_filter))

# holder filters
if fam == "holder":
    if q.compat_insert or (q.compat_shape and q.compat_size):
        out.append(("под пластину", True, lambda it: engine._holder_fits(it, q)))
        print("ADDED: под пластину filter")
    if q.holder_code:
        out.append(("код", True, lambda it: engine._code_match(it, q.holder_code)[0] > 0))
        print("ADDED: код filter (holder_code)")

print(f'\nFilters added:')
for name, hard, fn in out:
    print(f'  {name}: hard={hard}')

# Test each filter
print(f'\nFilter results:')
for it in ITEMS:
    print(f'\n{it["sku"]}:')
    for name, hard, fn in out:
        try:
            result = fn(it)
            print(f'  {name}: {result}')
        except Exception as e:
            print(f'  {name}: ERROR - {e}')