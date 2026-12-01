import importlib, sys
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])
from src.classifier import classify

result = classify("расточная державка под CCMT1204", debug=True)
print('group = ' + repr(result.group))
print('root_group = ' + repr(result.attrs_hint))
if result.category_target:
    print('category_target.root_group = ' + repr(result.category_target.root_group))
    print('category_target.root_group_key = ' + repr(result.category_target.root_group_key))