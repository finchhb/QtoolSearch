from src.catalog_search import CatalogSearchEngine, Query
from src.site_catalog import load_site_catalog

catalog = load_site_catalog()
engine = CatalogSearchEngine(catalog)

# Test the main issue: BAP 400R 63
q = Query('BAP 400R 63')
print('Query: BAP 400R 63')
print('  family:', q.family)
print('  category_hints:', q.category_hints)
print('  facemill_series:', q.attrs.get('facemill_series'))
print('  diameter_mm:', q.attrs.get('diameter_mm'))

# Test compatibility search
res = engine.search('BAP 400R 63 пластины')
print()
print('Query: BAP 400R 63 пластины')
print('  family:', res['family'])
print('  products:', [p['sku'] for p in res['products'][:10]])
print('  level:', res.get('level'))
print('  follow_ups:', res.get('follow_ups'))