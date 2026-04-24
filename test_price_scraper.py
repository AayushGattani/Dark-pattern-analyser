import sys
sys.path.insert(0, '.')
from price_scraper import find_cheaper

# Test with a sample product
result = find_cheaper('CeraVe Foaming Cleanser', 1157, 'nykaa')
print('\n=== TEST RESULT ===')
print(f'Cheaper found: {result.get("cheaper_found")}')
if result.get('cheaper_found'):
    alt = result.get('best_alternative', {})
    print(f'Best deal: {alt.get("store")} @ ₹{alt.get("price")}')
    print(f'Savings: ₹{alt.get("savings")}')
else:
    print(f'Message: {result.get("error") or result.get("message")}')
