import sys
import re

test_str = "$50.99"
print(f"Input string: {test_str}")
print(f"Input repr: {repr(test_str)}")

# Manual implementation
cleaned = re.sub(r"[^\d.]", "", test_str)
print(f"After regex: {cleaned}")
result = float(cleaned) if cleaned else None
print(f"Result: {result}")
