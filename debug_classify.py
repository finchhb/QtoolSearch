from src.classifier import classify

# Test full classification with debug
result = classify('расточная державка под CCMT1204', debug=True)
print(f'group: {result.group}')
print(f'confidence: {result.confidence}')
print(f'category_target: {result.category_target}')
if result.category_target:
    print(f'  root_group: {result.category_target.root_group}')
    print(f'  root_group_key: {result.category_target.root_group_key}')
    print(f'  leaf_key: {result.category_target.leaf_key}')
    print(f'  url_prefixes: {result.category_target.url_prefixes}')
print(f'attrs_hint: {result.attrs_hint}')