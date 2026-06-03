#!/usr/bin/env python3
"""
CAPTCHA Solver E2E Test — CloakBrowser + mimo-v2-omni
Test full pipeline: navigate → screenshot → vision solve → click answer

Usage:
  python3 cloak_test.py                     # Test on 2captcha demo
  python3 cloak_test.py --url <url>         # Test on custom URL
  python3 cloak_test.py --headed            # Show browser (for debugging)
"""

import os
import sys
import json
import time
import base64
import subprocess
from datetime import datetime

# ============================================
# CONFIG
# ============================================
API_KEY = os.environ.get("XIAOMI_API_KEY", "")
API_BASE = os.environ.get("XIAOMI_BASE_URL", "https://token-plan-sgp.xiaomimimo.com/v1")
VISION_MODEL = "mimo-v2-omni"

CAPTCHA_DEMO_URL = "https://2captcha.com/demo/recaptcha-v2"
SCREENSHOT_DIR = os.path.expanduser("~/.hermes/scripts/captcha-solver/screenshots")

# ============================================
# VISION SOLVER (mimo-v2-omni)
# ============================================
def solve_captcha_vision(image_path: str, prompt: str = None) -> dict:
    """Send screenshot to mimo-v2-omni for CAPTCHA solving"""
    if not API_KEY:
        return {"error": "XIAOMI_API_KEY not set"}
    
    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()
    
    if not prompt:
        prompt = """You are a CAPTCHA solver. Look at this screenshot carefully.
If there is a CAPTCHA challenge (reCAPTCHA, hCaptcha, or similar):
1. Identify what type of CAPTCHA it is
2. Describe what you see in the challenge
3. If it's an image grid challenge, list which grid positions match (1-9, left-to-right, top-to-bottom)
4. If it's a checkbox, say "click checkbox"
5. If there's no CAPTCHA visible, say "no captcha detected"

Return your analysis as JSON:
{"captcha_type": "...", "description": "...", "action": "...", "positions": [...]}"""
    
    payload = json.dumps({
        "model": VISION_MODEL,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                {"type": "text", "text": prompt}
            ]
        }],
        "max_tokens": 500,
        "temperature": 0.1
    })
    
    result = subprocess.run([
        "curl", "-s", "-m", "30",
        f"{API_BASE}/chat/completions",
        "-H", f"Authorization: Bearer {API_KEY}",
        "-H", "Content-Type: application/json",
        "-d", payload
    ], capture_output=True, text=True)
    
    try:
        resp = json.loads(result.stdout)
        content = resp["choices"][0]["message"]["content"]
        reasoning = resp["choices"][0]["message"].get("reasoning_content", "")
        usage = resp.get("usage", {})
        
        return {
            "success": True,
            "answer": content,
            "reasoning": reasoning[:200] + "..." if len(reasoning) > 200 else reasoning,
            "tokens": usage.get("total_tokens", 0),
            "image_tokens": usage.get("prompt_tokens_details", {}).get("image_tokens", 0),
            "model": VISION_MODEL
        }
    except Exception as e:
        return {"success": False, "error": str(e), "raw": result.stdout[:300]}


# ============================================
# CLOAKBROWSER CONTROLLER
# ============================================
def test_cloakbrowser(url: str, headed: bool = False):
    """Full E2E test with CloakBrowser"""
    print("=" * 60)
    print("🧪 CAPTCHA Solver E2E Test")
    print(f"   Browser: CloakBrowser (stealth)")
    print(f"   Vision:  {VISION_MODEL}")
    print(f"   URL:     {url}")
    print("=" * 60)
    
    # Step 1: Launch CloakBrowser
    print("\n🚀 Step 1: Launching CloakBrowser...")
    try:
        from cloakbrowser import launch
    except ImportError:
        print("❌ CloakBrowser not installed. Run: pip install cloakbrowser")
        return False
    
    browser_args = {
        "headless": not headed,
        "humanize": True,  # Human-like behavior
    }
    
    # Check for proxy env
    proxy = os.environ.get("HTTP_PROXY") or os.environ.get("HTTPS_PROXY")
    if proxy:
        browser_args["proxy"] = proxy
        print(f"   🌐 Proxy: {proxy}")
    
    try:
        browser = launch(**browser_args)
        page = browser.new_page()
        print("   ✅ Browser launched")
    except Exception as e:
        print(f"   ❌ Failed to launch: {e}")
        return False
    
    # Step 2: Navigate to URL
    print(f"\n🌐 Step 2: Navigating to {url}...")
    try:
        page.goto(url, wait_until="networkidle", timeout=30000)
        time.sleep(2)  # Wait for dynamic content
        print(f"   ✅ Page loaded: {page.title()}")
    except Exception as e:
        print(f"   ❌ Navigation failed: {e}")
        browser.close()
        return False
    
    # Step 3: Screenshot
    print("\n📸 Step 3: Taking screenshot...")
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    screenshot_path = os.path.join(SCREENSHOT_DIR, f"captcha_{timestamp}.png")
    
    try:
        page.screenshot(path=screenshot_path)
        size_kb = os.path.getsize(screenshot_path) / 1024
        print(f"   ✅ Screenshot saved: {screenshot_path} ({size_kb:.1f}KB)")
    except Exception as e:
        print(f"   ❌ Screenshot failed: {e}")
        browser.close()
        return False
    
    # Step 4: Vision solve
    print(f"\n👁️ Step 4: Sending to {VISION_MODEL} for analysis...")
    start = time.time()
    result = solve_captcha_vision(screenshot_path)
    elapsed = time.time() - start
    
    if result.get("success"):
        print(f"   ✅ Analysis complete ({elapsed:.1f}s)")
        print(f"   📊 Tokens: {result['tokens']} (image: {result['image_tokens']})")
        print(f"\n{'='*60}")
        print("🧠 VISION MODEL RESPONSE:")
        print(f"{'='*60}")
        
        try:
            # Try to parse as JSON
            answer = json.loads(result["answer"])
            print(json.dumps(answer, indent=2))
        except:
            print(result["answer"])
        
        if result.get("reasoning"):
            print(f"\n💭 Reasoning: {result['reasoning']}")
    else:
        print(f"   ❌ Vision failed: {result.get('error')}")
        if result.get("raw"):
            print(f"   Raw: {result['raw']}")
    
    # Step 5: Cleanup
    print(f"\n🧹 Step 5: Cleanup...")
    browser.close()
    print("   ✅ Browser closed")
    
    # Summary
    print(f"\n{'='*60}")
    print("📊 TEST SUMMARY")
    print(f"{'='*60}")
    print(f"   ⏱️  Total time: ~{elapsed:.1f}s (vision only)")
    print(f"   📸 Screenshot: {screenshot_path}")
    print(f"   🤖 Model: {VISION_MODEL}")
    print(f"   💰 Cost: $0 (Xiaomi API)")
    
    return result.get("success", False)


# ============================================
# MAIN
# ============================================
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="CAPTCHA Solver E2E Test")
    parser.add_argument("--url", default=CAPTCHA_DEMO_URL, help="URL to test")
    parser.add_argument("--headed", action="store_true", help="Show browser window")
    args = parser.parse_args()
    
    success = test_cloakbrowser(args.url, args.headed)
    sys.exit(0 if success else 1)
