from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import re
from ocr_engine import extract_text_from_image
from price_scraper import find_cheaper
from trust_score import get_trust_score

app = FastAPI()

# Add CORS middleware to allow Chrome extension to call it
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins (can be restricted to extension URL later)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global model storage
classifier_model = None

# Dark pattern categories
DARK_PATTERN_CATEGORIES = [
    "Scarcity",
    "Urgency",
    "Social Proof",
    "Misdirection",
    "Obstruction",
    "Sneaking",
    "Forced Action"
]


# Request models
class AnalyzeRequest(BaseModel):
    text: str


class OCRRequest(BaseModel):
    image_url: str


class PriceRequest(BaseModel):
    product_name: str
    current_price: float


class TrustRequest(BaseModel):
    domain: str


def clean_text(text):
    """Clean and normalize text"""
    if not text:
        return ""
    # Convert to lowercase
    text = text.lower()
    # Remove special characters but keep spaces
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def generate_explanation(category, text):
    """
    Generate a friendly, human-readable explanation of why this is a dark pattern
    Uses predefined explanations for each category
    """
    explanations = {
        "Scarcity": "This text creates a false sense of shortage to pressure you into buying quickly without comparing prices.",
        "Urgency": "This text uses artificial time pressure to make you buy impulsively without careful consideration.",
        "Social Proof": "This text falsely suggests that many others are buying to make you feel like you should too.",
        "Misdirection": "This text highlights certain features while hiding less favorable information from you.",
        "Obstruction": "This text makes it unnecessarily hard for you to do something you want, like cancel or find alternatives.",
        "Sneaking": "This text hides costs, subscriptions, or other important information until late in the process.",
        "Forced Action": "This text requires you to do something unrelated to your main goal, like subscribe to a newsletter."
    }
    
    if category in explanations:
        return explanations[category]
    
    return f"This text uses '{category}' techniques to influence your decision."


def classify_text(text):
    """
    Classify text using the loaded model
    Returns dict with category, confidence, is_dark_pattern flag, and explanation
    """
    global classifier_model
    
    if not text or not text.strip():
        return {
            "category": "Unknown",
            "confidence": 0,
            "is_dark_pattern": False,
            "explanation": ""
        }
    
    cleaned_text = clean_text(text)
    
    # If model failed to load, return default
    if classifier_model is None:
        return {
            "category": "Unknown",
            "confidence": 0,
            "is_dark_pattern": False,
            "explanation": ""
        }
    
    try:
        # Run zero-shot classification
        result = classifier_model(
            cleaned_text,
            DARK_PATTERN_CATEGORIES,
            multi_class=False
        )
        
        category = result['labels'][0]  # Top category
        confidence = result['scores'][0]  # Confidence of top category
        
        # Consider it a dark pattern if confidence > 0.5
        is_dark_pattern = confidence > 0.5
        
        # Generate explanation
        explanation = ""
        if is_dark_pattern:
            explanation = generate_explanation(category, text)
        
        return {
            "category": category,
            "confidence": round(confidence, 2),
            "is_dark_pattern": is_dark_pattern,
            "explanation": explanation
        }
    except Exception as e:
        print(f"Error during classification: {e}")
        return {
            "category": "Unknown",
            "confidence": 0,
            "is_dark_pattern": False,
            "explanation": ""
        }


@app.on_event("startup")
async def load_model():
    """Load the classification model on startup"""
    global classifier_model
    try:
        print("Model loading...")
        from transformers import pipeline
        # Using zero-shot classification for flexible dark pattern detection
        classifier_model = pipeline(
            "zero-shot-classification",
            model="facebook/bart-large-mnli"
        )
        print("Model ready! ✅")
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        classifier_model = None


@app.get("/health")
def health():
    return {"status": "running"}


@app.post("/analyze")
def analyze(request: AnalyzeRequest):
    """Analyze text for dark patterns"""
    classification = classify_text(request.text)
    
    return {
        "category": classification["category"],
        "confidence": classification["confidence"],
        "is_dark_pattern": classification["is_dark_pattern"],
        "explanation": classification["explanation"],
        "raw_text": request.text
    }


@app.post("/ocr")
def ocr(request: OCRRequest):
    """Extract text from image and classify for dark patterns"""
    # Extract text from image
    extracted_text = extract_text_from_image(request.image_url)
    
    # If no text extracted, return empty response
    if not extracted_text:
        return {
            "extracted_text": "",
            "category": "Unknown",
            "confidence": 0,
            "is_dark_pattern": False,
            "explanation": ""
        }
    
    # Classify the extracted text
    classification = classify_text(extracted_text)
    
    return {
        "extracted_text": extracted_text,
        "category": classification["category"],
        "confidence": classification["confidence"],
        "is_dark_pattern": classification["is_dark_pattern"],
        "explanation": classification["explanation"]
    }


@app.post("/price")
def price(request: PriceRequest):
    """Find cheaper alternatives for a product"""
    print(f"\n[SERVER-DEBUG] /price endpoint called")
    print(f"[SERVER-DEBUG] Product name: {request.product_name}")
    print(f"[SERVER-DEBUG] Current price: {request.current_price}")
    
    if not request.product_name or request.current_price <= 0:
        print(f"[SERVER-DEBUG] Invalid input - returning no results")
        return {
            "cheaper_found": False,
            "error": "Invalid product name or price"
        }
    
    # Search for cheaper alternatives
    print(f"[SERVER-DEBUG] Calling find_cheaper()")
    result = find_cheaper(
        product_name=request.product_name,
        current_price=request.current_price,
        platform="general"  # Default platform if not specified
    )
    
    print(f"[SERVER-DEBUG] find_cheaper() returned: {result}")
    return result


@app.post("/trust")
def trust(request: TrustRequest):
    """Calculate trust score for a domain"""
    if not request.domain:
        return {
            "score": 0,
            "verdict": "Suspicious",
            "color": "red",
            "reasons": ["No domain provided"],
        }

    return get_trust_score(request.domain)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
