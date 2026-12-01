import importlib, sys
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])
from src.catalog_search import Query

q = Query("расточная державка под CCMT1204", set())
print('q.family = ' + repr(q.family))
print('q.family == "holder": ' + str(q.family == "holder"))