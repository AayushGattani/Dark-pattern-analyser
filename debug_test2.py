import sys
sys.path.insert(0, '.')

from price_scraper import normalize_price

# Test individually
try:
    result1 = normalize_price("₹2,999")
    print(f"normalize_price('₹2,999') = {result1} (type: {type(result1).__name__})")
    print(f"Expected: 2999")
    print(f"Match: {result1 == 2999}")
except Exception as e:
    print(f"Error: {e}")

print()

try:
    result2 = normalize_price(".99")
    print(f"normalize_price('.99') = {result2} (type: {type(result2).__name__})")
    print(f"Expected: 50.99")
    print(f"Match: {result2 == 50.99}")
except Exception as e:
    print(f"Error: {e}")
