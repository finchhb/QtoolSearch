import importlib
import sys

# Force reload modules
if 'src.catalog_search' in sys.modules:
    importlib.reload(sys.modules['src.catalog_search'])

from src.catalog_search import Query

# Test query
q = Query("расточная державка под CCMT1204", set())
print(f'family: {q.family}')
print(f'compat_insert: {q.compat_insert}')
print(f'compat_prefix: {q.compat_prefix}')
print(f'compat_shape: {q.compat_shape}')
print(f'compat_size: {q.compat_size}')
print(f'compat_clearance: {q.compat_clearance}')
print(f'compat_hole: {q.compat_hole}')
print(f'compat_requested: {q.compat_requested}')
print(f'holder_compat: {q.holder_compat}')
print(f'holder_compat_code: {q.holder_compat_code}')
print(f'holder_compat_requested: {q.holder_compat_requested}')
print(f'insert_code: {q.insert_code}')
print(f'attrs: {q.attrs}')
print(f'free_tokens: {q.free_tokens}')
print(f'variants: {q.variants}')
print(f'low: {q.low}')
print(f'text: {q.text}')