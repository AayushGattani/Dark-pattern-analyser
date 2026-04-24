import requests
import re
from urllib.parse import quote

# Platform name variations to filter out
PLATFORM_ALIASES = {
    "amazon": ["amazon.in", "amazon.com", "amzn.in"],
    "flipkart": ["flipkart.com", "flipkart.co"],
    "myntra": ["myntra.com"],
    "meesho": ["meesho.com"],
    "ajio": ["ajio.com"],
}


def normalize_price(price_str):
    """Extract numeric price from string like '₹2,999' or '$29.99'"""
    try:
        # Remove currency symbols and commas
        cleaned = re.sub(r'[^\d.]', '', price_str)
        if cleaned:
            return float(cleaned)
    except:
        pass
    return None


def get_platform_name(url):
    """Extract platform name from URL"""
    hostname = url.lower() if isinstance(url, str) else ""
    for platform, aliases in PLATFORM_ALIASES.items():
        if any(alias in hostname for alias in aliases):
            return platform
    return None


def extract_store_from_text(text):
    """Extract store name from text"""
    store_keywords = {
        'amazon': ['amazon.in', 'amazon.com', 'amazon', 'amzn'],
        'flipkart': ['flipkart'],
        'snapdeal': ['snapdeal'],
        'meesho': ['meesho'],
        'myntra': ['myntra'],
        'nykaa': ['nykaa'],
        'ajio': ['ajio'],
        'ebay': ['ebay'],
    }
    
    text_lower = text.lower()
    for store, keywords in store_keywords.items():
        for kw in keywords:
            if kw in text_lower:
                return store.title()
    
    return None

def find_cheaper(product_name, current_price, platform):
    """
    Find cheaper alternatives for a product using SerpAPI Google Search
    
    Args:
        product_name (str): Name of the product
        current_price (float): Current price on the user's platform
        platform (str): Current platform (amazon, flipkart, etc)
        
    Returns:
        dict: Results with cheaper_found status and alternatives
    """
    
    # SerpAPI configuration
    SERPAPI_KEY = "86d7daacf5e4a1ec94da5c32313370496203552aa2a62636e9692f9e555ba3cc"
    SERPAPI_URL = "https://serpapi.com/search.json"
    
    try:
        print(f"\n[Price] ========== PRICE SEARCH START (SerpAPI) ==========")
        print(f"[Price] Original product name: {product_name}")
        print(f"[Price] Current Price: ₹{current_price}")
        print(f"[Price] Platform: {platform}")
        
        # Indian ecommerce platforms to search on
        indian_platforms = [
            "amazon.in",
            "flipkart.com", 
            "snapdeal.com",
            "nykaa.com",
            "meesho.com",
            "myntra.com"
        ]
        
        # Build search query with Indian ecommerce platforms
        platforms_query = " OR ".join([f"site:{p}" for p in indian_platforms])
        search_query = f'"{product_name}" {platforms_query}'
        
        print(f"[Price] Search Query: {search_query}")
        
        # Make request to SerpAPI
        params = {
            "q": search_query,
            "api_key": SERPAPI_KEY,
            "engine": "google",
            "tbm": "shop",  # Shopping tab
            "hl": "en",
            "gl": "in",  # India
        }
        
        print(f"[Price] Calling SerpAPI with shopping search...")
        response = requests.get(SERPAPI_URL, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        print(f"[Price] API Response received")
        print(f"[Price] Search metadata: Status={data.get('search_metadata', {}).get('status', 'unknown')}")
        
        # Extract results
        results = []
        
        # Try shopping_results first (more reliable for price comparison)
        shopping_results = data.get("shopping_results", [])
        print(f"[Price] Found {len(shopping_results)} shopping results")
        
        for idx, item in enumerate(shopping_results[:15]):  # Check first 15
            try:
                # Extract fields
                title = item.get("title", "").strip()
                price = item.get("extracted_price")
                source = item.get("source", "").strip()
                link = item.get("link", "").strip()
                
                # Validate data
                if not title or not price or not source:
                    continue
                
                if price <= 0 or price > 1000000:  # Sanity check
                    continue
                
                # Skip if from same platform (try to detect)
                if platform and platform.lower() in link.lower():
                    print(f"[Price] Skipping result from same platform: {source}")
                    continue
                
                result_item = {
                    'name': title[:120],
                    'price': float(price),
                    'store': source,
                    'link': link,
                }
                
                results.append(result_item)
                print(f"[Price] ✓ Found: {source} @ ₹{price:.0f}")
                
                if len(results) >= 10:
                    break
                    
            except Exception as e:
                print(f"[Price] Error processing item: {str(e)[:60]}")
                continue
        
        # If shopping results are empty, try organic results
        if not results:
            print(f"[Price] No shopping results, trying organic results...")
            organic_results = data.get("organic_results", [])
            print(f"[Price] Found {len(organic_results)} organic results")
            
            # This is less reliable but better than nothing
            for idx, item in enumerate(organic_results[:5]):
                try:
                    title = item.get("title", "").strip()
                    snippet = item.get("snippet", "").strip()
                    source = item.get("source", "").strip()
                    link = item.get("link", "").strip()
                    
                    # Try to extract price from snippet (very unreliable)
                    price_match = re.search(r'₹\s*([₹,\d\.]+)', snippet)
                    if not price_match:
                        continue
                    
                    price = normalize_price(price_match.group(1))
                    if not price or price <= 0:
                        continue
                    
                    result_item = {
                        'name': title[:120],
                        'price': float(price),
                        'store': source[:30],
                        'link': link,
                    }
                    
                    results.append(result_item)
                    print(f"[Price] ✓ Found from organic: {source} @ ₹{price:.0f}")
                    
                except Exception as e:
                    print(f"[Price] Error with organic result: {str(e)[:60]}")
                    continue
        
        print(f"[Price] ========== PROCESSING RESULTS ==========")
        print(f"[Price] Total valid products found: {len(results)}")
        
        if not results:
            print(f"[Price] ✗ No products found on Indian ecommerce platforms")
            return {
                "cheaper_found": False,
                "error": "No products found on Indian shopping sites",
                "searched_for": product_name,
            }
        
        # Show all results
        for i, r in enumerate(results):
            print(f"[Price] Result {i+1}: {r['store']} - ₹{r['price']:.0f}")
        
        # Filter for cheaper prices
        print(f"[Price] Filtering for prices < ₹{current_price}...")
        cheaper_results = [r for r in results if r['price'] < current_price]
        
        print(f"[Price] Cheaper alternatives found: {len(cheaper_results)}")
        
        if not cheaper_results:
            print(f"[Price] ✗ All prices are ≥ ₹{current_price}")
            return {
                "cheaper_found": False,
                "current_price": current_price,
                "message": f"No cheaper alternatives found (all ≥ ₹{current_price})",
                "alternatives_found": len(results),
            }
        
        # Sort by price (lowest first)
        cheaper_results.sort(key=lambda x: x['price'])
        best = cheaper_results[0]
        
        savings = current_price - best['price']
        percent_saving = (savings / current_price) * 100
        
        print(f"[Price] ✓ Best deal: {best['store']} @ ₹{best['price']:.0f}")
        print(f"[Price] ✓ Savings: ₹{savings:.0f} ({percent_saving:.1f}%)")
        print(f"[Price] ========== SEARCH COMPLETE ==========\n")
        
        return {
            "cheaper_found": True,
            "current_price": current_price,
            "best_alternative": {
                "store": best['store'],
                "price": best['price'],
                "savings": savings,
                "link": best['link'],
            },
            "all_results": cheaper_results[:5],
        }
        
    except Exception as e:
        print(f"[Price] ✗ CRITICAL ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            "cheaper_found": False,
            "error": f"Search failed: {str(e)[:100]}",
        }
