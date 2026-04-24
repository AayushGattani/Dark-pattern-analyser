import requests
import whois
from datetime import datetime, timedelta
import re


# Trusted platforms that don't need detailed checking
TRUSTED_PLATFORMS = [
    "amazon", "flipkart", "google", "microsoft",
    "apple", "myntra", "nykaa", "ebay", "walmart",
    "alibaba", "taobao", "etsy", "paypal", "stripe",
    "booking", "airbnb", "github", "stackoverflow",
    "facebook", "instagram", "linkedin", "twitter",
]


def get_domain_from_url(url_or_domain):
    """Extract domain from URL or return domain as-is"""
    # Remove protocol if present
    domain = url_or_domain.replace("https://", "").replace("http://", "")
    # Remove path if present
    domain = domain.split("/")[0]
    # Remove www if present
    domain = domain.replace("www.", "")
    return domain.lower()


def check_trusted_platform(domain):
    """Check if domain is a known trusted platform"""
    domain_lower = domain.lower()
    for platform in TRUSTED_PLATFORMS:
        if platform in domain_lower:
            print(f"[Trust] Recognized trusted platform: {platform}")
            return True
    return False


def check_domain_age(domain):
    """Check domain registration age using WHOIS"""
    score_penalty = 0
    reason = None

    try:
        print(f"[Trust] Checking domain age for: {domain}")
        domain_info = whois.whois(domain)

        # Get creation date
        creation_date = domain_info.creation_date
        if isinstance(creation_date, list):
            creation_date = creation_date[0]

        if not creation_date:
            print("[Trust] Could not determine domain age")
            return 0, None

        # Calculate domain age
        now = datetime.now()
        if creation_date.tzinfo:
            # Make now timezone-aware for comparison
            now = now.replace(tzinfo=creation_date.tzinfo)

        age_days = (now - creation_date).days
        print(f"[Trust] Domain age: {age_days} days")

        if age_days < 30:
            score_penalty = -40
            reason = f"Very new domain (registered {age_days} days ago)"
        elif age_days < 180:
            score_penalty = -20
            reason = f"Relatively new domain (registered {age_days} days ago)"
        else:
            reason = f"Domain established ({age_days} days old)"

        return score_penalty, reason

    except Exception as e:
        print(f"[Trust] WHOIS lookup failed: {e}")
        # Could not verify, no penalty
        return 0, None


def check_scam_database(domain):
    """Check domain against known scam databases"""
    score_penalty = 0
    reason = None

    try:
        print(f"[Trust] Checking scam databases for: {domain}")

        # Try using ipqualityscore free API
        try:
            response = requests.get(
                f"https://www.ipqualityscore.com/api/json/domain/{domain}",
                params={"strictness": 1},
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                if data.get("fraud_score", 0) > 75:
                    score_penalty = -50
                    reason = "Reported as suspicious on IPQualityScore"
                    print(f"[Trust] Suspicious domain detected: {reason}")
                    return score_penalty, reason
        except Exception as e:
            print(f"[Trust] IPQualityScore check failed: {e}")

        # Try using scamdoc API
        try:
            response = requests.get(
                f"https://www.scamdoc.com/api/domain/{domain}",
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                rating = data.get("rating", 100)
                if rating < 40:  # Low rating = suspicious
                    score_penalty = -50
                    reason = "Flagged on ScamDoc database"
                    print(f"[Trust] Suspicious domain detected: {reason}")
                    return score_penalty, reason
        except Exception as e:
            print(f"[Trust] ScamDoc check failed: {e}")

        print("[Trust] No scam database matches")
        return 0, None

    except Exception as e:
        print(f"[Trust] Error checking scam database: {e}")
        return 0, None


def check_https(domain):
    """Check if domain supports HTTPS"""
    score_penalty = 0
    reason = None

    try:
        print(f"[Trust] Checking HTTPS for: {domain}")
        # Try to access the domain with HTTPS
        response = requests.head(
            f"https://{domain}",
            timeout=5,
            allow_redirects=True
        )
        print(f"[Trust] HTTPS check successful")
        return 0, "Supports HTTPS"

    except requests.exceptions.SSLError:
        print("[Trust] SSL certificate error")
        score_penalty = -30
        reason = "SSL certificate error"
        return score_penalty, reason

    except Exception as e:
        print(f"[Trust] HTTPS check inconclusive: {e}")
        # If we can't check, assume it's okay (could be blocked, DNS issues, etc.)
        return 0, None


def get_trust_score(domain):
    """
    Calculate trust score for a domain
    
    Returns:
        dict: {
            "score": int (0-100),
            "verdict": str ("Trusted", "Moderate", "Suspicious"),
            "color": str ("green", "yellow", "red"),
            "reasons": list[str]
        }
    """
    try:
        print(f"\n[Trust] Calculating trust score for: {domain}")

        # Clean domain
        domain = get_domain_from_url(domain)

        # Initialize score and reasons
        score = 100
        reasons = []

        # Check 1: Known trusted platforms (early exit)
        if check_trusted_platform(domain):
            return {
                "score": 90,
                "verdict": "Trusted",
                "color": "green",
                "reasons": ["Recognized trusted platform"],
            }

        # Check 2: Domain age
        age_penalty, age_reason = check_domain_age(domain)
        score += age_penalty
        if age_reason:
            reasons.append(age_reason)

        # Check 3: Scam database
        scam_penalty, scam_reason = check_scam_database(domain)
        score += scam_penalty
        if scam_reason:
            reasons.append(scam_reason)

        # Check 4: HTTPS
        https_penalty, https_reason = check_https(domain)
        score += https_penalty
        if https_reason:
            reasons.append(https_reason)

        # Clamp score between 0 and 100
        score = max(0, min(100, score))

        # Determine verdict and color
        if score >= 80:
            verdict = "Trusted"
            color = "green"
        elif score >= 50:
            verdict = "Moderate"
            color = "yellow"
        else:
            verdict = "Suspicious"
            color = "red"

        result = {
            "score": score,
            "verdict": verdict,
            "color": color,
            "reasons": reasons,
            "domain": domain,
        }

        print(f"[Trust] Final score: {score} ({verdict})")
        print(f"[Trust] Reasons: {reasons}")

        return result

    except Exception as e:
        print(f"[Trust] Error calculating trust score: {e}")
        return {
            "score": 50,
            "verdict": "Moderate",
            "color": "yellow",
            "reasons": [f"Could not fully verify: {str(e)}"],
            "error": str(e),
        }
