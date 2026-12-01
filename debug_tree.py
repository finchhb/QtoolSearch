from src.classifier.config import config
tree = config.catalog_tree.get('catalog_tree', {})
group = tree['derzhavki']
print('group:', group['root_group'])
print('leaves:', list(group['leaves'].keys()))
for k, v in group['leaves'].items():
    print(f'  {k}: triggers={v.get("triggers", [])}')

# Test find_leaf_by_triggers
low = 'расточная державка под ccmt1204'.lower()
print(f'\nQuery: {low}')
for leaf_key, leaf in group['leaves'].items():
    for trigger in leaf.get('triggers', []):
        if trigger in low:
            print(f'  MATCH: {leaf_key} <- "{trigger}"')
        else:
            print(f'  NO MATCH: {leaf_key} <- "{trigger}" (in query: {trigger in low})')