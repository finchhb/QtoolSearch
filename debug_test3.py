import importlib, sys
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])
from src.catalog_search import Query

q = Query("державка 2525 под cnmg1204", set())
print('Query: державка 2525 под cnmg1204')
print('  family = ' + repr(q.family))
print('  category_hints = ' + str(q.category_hints))
print('  category_target = ' + str(q.category_target))
print('  compat_insert = ' + str(q.compat_insert))