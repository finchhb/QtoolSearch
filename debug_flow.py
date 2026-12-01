import importlib, sys
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])
from src.catalog_search import CatalogSearchEngine, Query

ITEMS = [
    {'id': 'S16Q-SCLCR-12', 'sku': 'S16Q-SCLCR-12', 'name': 'S16Q-SCLCR-12-M-A Державка расточная', 'brand': 'TestBrand', 'family': 'holder', 'category': 'holder_internal', 'section': '', 'subsection': '', 'stock': 10, 'price': 1000.0, 'currency': 'RUB', 'price_on_request': False, 'active': True, 'url': 'https://qtool.ru/item/S16Q-SCLCR-12', 'attrs': {'holder_code': 'S16Q-SCLCR-12-M-A'}},
    {'id': 'PCLNR2525M12', 'sku': 'PCLNR2525M12', 'name': 'PCLNR2525M12 Державка для наружного точения', 'brand': 'TestBrand', 'family': 'holder', 'category': 'holder_external', 'section': '', 'subsection': '', 'stock': 10, 'price': 1000.0, 'currency': 'RUB', 'price_on_request': False, 'active': True, 'url': 'https://qtool.ru/item/PCLNR2525M12', 'attrs': {'holder_code': 'PCLNR2525M12'}},
]

engine = CatalogSearchEngine(ITEMS)

# Monkey-patch _filters to debug
original_filters = engine._filters
def debug_filters(q, fam):
    print('_filters called with fam=' + str(fam))
    print('  q.family=' + str(q.family))
    print('  q.compat_insert=' + str(q.compat_insert))
    print('  q.holder_code=' + str(q.holder_code))
    result = original_filters(q, fam)
    print('  returned filters: ' + str([(n, h) for n, h, _ in result]))
    return result
engine._filters = debug_filters

res = engine.search('расточная державка под CCMT1204')
print('Result: family=' + str(res['family']) + ', level=' + str(res['level']) + ', products=' + str([p['sku'] for p in res['products']]))