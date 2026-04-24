import sys
sys.path.insert(0, '.')

from price_scraper import normalize_price

# Test individually with explicit results
result1 = normalize_price('₹2,999')
result2 = normalize_price('.99')

print('TEST RESULTS:')
print(f'Test 1: normalize_price("₹2,999")')
print(f'  Result: {result1}')
print(f'  Type: {type(result1)}')
print(f'  Expected: 2999')
print(f'  Match: {result1 == 2999}')
print()
print(f'Test 2: normalize_price(".99")')
print(f'  Result: {result2}')
print(f'  Type: {type(result2)}')
print(f'  Expected: 50.99')
print(f'  Match: {result2 == 50.99}')
