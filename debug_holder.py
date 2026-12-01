from src.catalog_search import holder_insert_compat

# Test with the dashed code from the test
code = "S16Q-SCLCR-12-M-A"
info = holder_insert_compat(code)
print(f'Code: {code}')
print(f'Info: {info}')

# Also test with SKU
code2 = "S16Q-SCLCR-12"
info2 = holder_insert_compat(code2)
print(f'\nCode: {code2}')
print(f'Info: {info2}')