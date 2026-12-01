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
print(f'category_hints: {q.category_hints}')
print(f'category_target: {q.category_target}')
if q.category_target:
    print(f'  url_prefixes: {q.category_target.url_prefixes}')
    print(f'  leaf_key: {q.category_target.leaf_key}')

# Test search
res = engine.search("расточная державка под CCMT1204")
print(f'\nSearch results:')
print(f'  family: {res["family"]}')
print(f'  level: {res["level"]}')
print(f'  total_found: {res["total_found"]}')
print(f'  products: {[p["sku"] for p in res["products"]]}')
print(f'  relaxations: {res["relaxations"]}')

# Test filters directly
if q.category_target:
    url_prefixes = q.category_target.url_prefixes
    print(f'\nURL prefixes: {url_prefixes}')
    for it in ITEMS:
        url = it.get("url") or ""
        is_catalog_url = any(prefix.strip('/') in url for prefix in url_prefixes)
        print(f'  {it["sku"]}: url={url}, is_catalog_url={is_catalog_url}')
        if not is_catalog_url:
            cat = it.get("category", "")
            leaf_url_parts = []
            for prefix in url_prefixes:
                parts = [p for p in prefix.strip('/').split('/') if p]
                if len(parts) >= 2:
                    leaf_url_parts.extend(parts[-2:])
            print(f'    cat={cat}, leaf_url_parts={leaf_url_parts}')
            match = any(part in cat for part in leaf_url_parts) if leaf_url_parts else True
            print(f'    match={match}')