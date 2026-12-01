import importlib, sys
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])
from src.catalog_search import Query

# Test query from test_insert_for_holder_reverse
q = Query("пластина под державку MCLNR2020K12", set())
print('Query: пластина под державку MCLNR2020K12')
print('  family = ' + repr(q.family))
print('  category_hints = ' + str(q.category_hints))
print('  category_target = ' + str(q.category_target))
print('  v3_result.group = ' + str(q.category_target.root_group if q.category_target else 'None'))
print('  v3_result.group_key = ' + str(q.category_target.root_group_key if q.category_target else 'None'))