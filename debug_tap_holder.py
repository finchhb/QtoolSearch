import importlib, sys
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])
from src.catalog_search import Query

q = Query("патрон для метчика М10", set())
print('Query: патрон для метчика М10')
print('  family = ' + repr(q.family))
print('  category_hints = ' + str(q.category_hints))
print('  category_target = ' + str(q.category_target))