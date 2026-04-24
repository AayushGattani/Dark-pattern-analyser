import requests
from PIL import Image
from io import BytesIO
import subprocess
import os
import tempfile

# Set the Tesseract binary path
tesseract_path = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Verify Tesseract is installed
if not os.path.exists(tesseract_path):
    print(f"[OCR] ⚠️  Warning: Tesseract not found at {tesseract_path}")
    print("[OCR] Checking alternative locations...")
    
    # Try to find tesseract in Program Files
    alternatives = [
        r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        r'C:\Program Files\Tesseract-OCR\tesseract.exe',
    ]
    
    for alt_path in alternatives:
        if os.path.exists(alt_path):
            tesseract_path = alt_path
            print(f"[OCR] ✅ Found Tesseract at: {tesseract_path}")
            break
    else:
        print("[OCR] ❌ Tesseract not found! Install from: https://github.com/UB-Mannheim/tesseract/wiki")
else:
    print(f"[OCR] ✅ Tesseract found at: {tesseract_path}")


def extract_text_from_image(image_url):
    """
    Extract text from an image URL using Tesseract OCR via subprocess
    
    Args:
        image_url (str): URL of the image to extract text from
        
    Returns:
        str: Extracted text, or empty string if extraction fails
    """
    try:
        print(f"[OCR] Downloading image from: {image_url}")
        
        # Add User-Agent header to avoid 403 Forbidden from websites that block bots
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        # Download the image
        response = requests.get(image_url, timeout=10, headers=headers)
        response.raise_for_status()
        
        print(f"[OCR] Image downloaded, size: {len(response.content)} bytes")
        print(f"[OCR] Content-Type: {response.headers.get('content-type', 'unknown')}")
        
        # Check if response is actually an image
        content_type = response.headers.get('content-type', '').lower()
        if 'text/html' in content_type:
            raise ValueError("URL returned HTML, not an image. Please provide a direct image URL (right-click image → Copy image link)")
        
        # Open image with Pillow to validate
        img = Image.open(BytesIO(response.content))
        print(f"[OCR] Image opened, size: {img.size}, format: {img.format}")
        
        # Save to temp file and call Tesseract directly
        print("[OCR] Running Tesseract OCR...")
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
            tmp.write(response.content)
            tmp_path = tmp.name
        
        result = subprocess.run(
            [tesseract_path, tmp_path, 'stdout'],
            capture_output=True,
            text=True,
            encoding='utf-8',  # Explicitly use UTF-8 instead of Windows default (cp1252)
            errors='replace',  # Replace any un-decodable bytes with ? instead of crashing
            timeout=30
        )
        
        os.unlink(tmp_path)
        
        if result.returncode != 0:
            print(f"[OCR] ❌ Tesseract error: {result.stderr}")
            return ""
        
        # Handle case where stdout might still be None or empty
        if not result.stdout:
            print(f"[OCR] ❌ Tesseract returned no text (return code: {result.returncode})")
            return ""
        
        extracted_text = result.stdout.strip()
        print(f"[OCR] Text extracted, length: {len(extracted_text)} chars")
        
        # Clean the result: strip whitespace and remove empty lines
        lines = extracted_text.split('\n')
        cleaned_lines = [line.strip() for line in lines if line.strip()]
        result_text = '\n'.join(cleaned_lines)
        
        print(f"[OCR] ✅ Cleaned result: {len(result_text)} chars")
        return result_text
        
    except Exception as e:
        print(f"[OCR] ❌ Error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return ""
