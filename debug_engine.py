import importlib
import sys

# Force reload modules
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])

from src.catalog_search import CatalogSearchEngine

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

# Check if _insert_compat is set
for it in engine.items:
    print(f'{it["sku"]}: _insert_compat = {it.get("_insert_compat")}')

# Also check by_family
print(f'\nby_family: {list(engine.by_family.keys())}')
for fam, items in engine.by_family.items():
    print(f'  {fam}: {[it["sku"] for it in items]}')