#!/usr/bin/env python3
"""
CAPTCHA Solver Pipeline - Hybrid Model Architecture
Main Agent: mimo-v2.5-pro (reasoning, planning)
Vision Agent: mimo-v2-omni (CAPTCHA solving via vision)

Cara pakai:
  python3 captcha_pipeline.py solve /path/to/captcha_screenshot.png
  python3 captcha_pipeline.py demo
"""

import sys
import os
import json
import base64
import httpx
from datetime import datetime

# ============================================
# CONFIG
# ============================================
API_KEY = os.environ.get("XIAOMI_API_KEY", "")
API_BASE = os.environ.get("XIAOMI_BASE_URL", "https://token-plan-sgp.xiaomimimo.com/v1")

MAIN_MODEL = "mimo-v2.5-pro"    # reasoning, planning
VISION_MODEL = "mimo-v2-omni"   # CAPTCHA solving

CAPTCHA_LOG = os.path.expanduser("~/.hermes/data/captcha-solves.json")

# ============================================
# CAPTCHA TYPE DETECTION
# ============================================
CAPTCHA_PROMPTS = {
    "recaptcha_v2": """You are a CAPTCHA solver. Look at this reCAPTCHA v2 image grid.
Identify which images match the given challenge (e.g., "select all squares with traffic lights").
Return ONLY a JSON array of grid positions: [1,3,7] (1-9, left-to-right, top-to-bottom).
If unsure, return your best guess.""",

    "hcaptcha": """You are a CAPTCHA solver. Look at this hCaptcha image grid.
Identify which images match the challenge description.
Return ONLY a JSON array of matching image positions: [1,2,5].
If unsure, return your best guess.""",

    "text": """You are a CAPTCHA solver. Read the distorted text/numbers in this image.
Return ONLY the characters you see, nothing else.
Example: "aB3xK7" """,

    "generic": """You are a CAPTCHA solver. Analyze this image carefully.
Describe what challenge is presented and provide the solution.
Be concise - return ONLY the answer."""
}

# ============================================
# VISION MODEL CALLER
# ============================================
def solve_with_vision_model(image_path: str, captcha_type: str = "generic") -> dict:
    """
    Kirim screenshot CAPTCHA ke mimo-v2-omni untuk diselesaikan.
    Menggunakan vision capability model.
    """
    if not os.path.exists(image_path):
        return {"error": f"File not found: {image_path}"}
    
    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()
    
    prompt = CAPTCHA_PROMPTS.get(captcha_type, CAPTCHA_PROMPTS["generic"])
    
    payload = {
        "model": VISION_MODEL,
        "messages": [{
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{img_b64}"
                    }
                },
                {
                    "type": "text",
                    "text": prompt
                }
            ]
        }],
        "max_tokens": 200,
        "temperature": 0.1  # low temp = more deterministic
    }
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        resp = httpx.post(
            f"{API_BASE}/chat/completions",
            json=payload,
            headers=headers,
            timeout=30
        )
        resp.raise_for_status()
        result = resp.json()
        answer = result["choices"][0]["message"]["content"].strip()
        
        # Log solve
        log_solve(image_path, captcha_type, answer, True)
        
        return {
            "success": True,
            "model": VISION_MODEL,
            "captcha_type": captcha_type,
            "answer": answer,
            "raw_response": result
        }
    
    except Exception as e:
        log_solve(image_path, captcha_type, str(e), False)
        return {"success": False, "error": str(e)}


# ============================================
# PLANNING MODEL CALLER (untuk strategi)
# ============================================
def plan_with_main_model(captcha_context: str) -> dict:
    """
    Pakai mimo-v2.5-pro untuk merencanakan strategi solve.
    Misal: deteksi tipe CAPTCHA, pilih approach, dll.
    """
    payload = {
        "model": MAIN_MODEL,
        "messages": [{
            "role": "system",
            "content": "You are a CAPTCHA strategy planner. Given a page context, determine what type of CAPTCHA is present and the best solving approach."
        }, {
            "role": "user",
            "content": f"Page context: {captcha_context}\n\nWhat CAPTCHA type is this and what's the best approach?"
        }],
        "max_tokens": 300,
        "temperature": 0.3
    }
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        resp = httpx.post(
            f"{API_BASE}/chat/completions",
            json=payload,
            headers=headers,
            timeout=30
        )
        resp.raise_for_status()
        result = resp.json()
        return {
            "success": True,
            "model": MAIN_MODEL,
            "plan": result["choices"][0]["message"]["content"].strip()
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


# ============================================
# LOGGING
# ============================================
def log_solve(image_path: str, captcha_type: str, answer: str, success: bool):
    """Log setiap solve attempt untuk analytics"""
    os.makedirs(os.path.dirname(CAPTCHA_LOG), exist_ok=True)
    
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "image": image_path,
        "type": captcha_type,
        "answer": answer,
        "success": success,
        "model": VISION_MODEL
    }
    
    try:
        if os.path.exists(CAPTCHA_LOG):
            with open(CAPTCHA_LOG, 'r') as f:
                data = json.load(f)
        else:
            data = {"solves": [], "stats": {"total": 0, "success": 0, "failed": 0}}
        
        data["solves"].append(log_entry)
        data["stats"]["total"] += 1
        if success:
            data["stats"]["success"] += 1
        else:
            data["stats"]["failed"] += 1
        
        with open(CAPTCHA_LOG, 'w') as f:
            json.dump(data, f, indent=2)
    except:
        pass


# ============================================
# DEMO MODE
# ============================================
def demo():
    """Demo simulasi arsitektur dual-model"""
    print("""
╔═══════════════════════════════════════════════════════════╗
║  🤖 CAPTCHA Solver Pipeline - Hybrid Model Architecture  ║
╠═══════════════════════════════════════════════════════════╣
║                                                           ║
║  ┌─────────────────────────────────────────────────┐     ║
║  │         Airdrop Registration Page               │     ║
║  │  ┌───────────────────────────────────────────┐  │     ║
║  │  │  [Email] [Password] [Submit]              │  │     ║
║  │  │  ┌─────────────────────────────┐          │  │     ║
║  │  │  │  ☐ I'm not a robot          │ ← CAPTCHA│  │     ║
║  │  │  │    [Click to verify]        │          │  │     ║
║  │  │  └─────────────────────────────┘          │  │     ║
║  │  └───────────────────────────────────────────┘  │     ║
║  └─────────────────────────────────────────────────┘     ║
║                         │                                 ║
║                         ▼ 1. Screenshot CAPTCHA           ║
║              ┌──────────────────────┐                     ║
║              │   Playwright Stealth │                     ║
║              │   (screenshot)       │                     ║
║              └──────────┬───────────┘                     ║
║                         │                                 ║
║                         ▼ 2. Kirim ke Vision Model        ║
║              ┌──────────────────────┐                     ║
║              │   mimo-v2-omni       │ ← Vision only       ║
║              │   (lihat & jawab)    │   (ringan)          ║
║              └──────────┬───────────┘                     ║
║                         │                                 ║
║                         ▼ 3. Terima solusi                ║
║              ┌──────────────────────┐                     ║
║              │   mimo-v2.5-pro      │ ← Main reasoning    ║
║              │   (evaluasi & input) │   (otak utama)      ║
║              └──────────┬───────────┘                     ║
║                         │                                 ║
║                         ▼ 4. Submit form                  ║
║              ┌──────────────────────┐                     ║
║              │   Playwright Stealth │                     ║
║              │   (fill & submit)    │                     ║
║              └──────────┬───────────┘                     ║
║                         │                                 ║
║                         ▼ 5. Verifikasi email             ║
║              ┌──────────────────────┐                     ║
║              │   Himalaya (Gmail)   │                     ║
║              │   (cek inbox)        │                     ║
║              └──────────┬───────────┘                     ║
║                         │                                 ║
║                         ▼ 6. Log ke recap                 ║
║              ┌──────────────────────┐                     ║
║              │   airdrop-recap.json │                     ║
║              └──────────────────────┘                     ║
║                                                           ║
╠═══════════════════════════════════════════════════════════╣
║  💡 Key Insight:                                          ║
║  - mimo-v2.5-pro = otak (strategi, reasoning)            ║
║  - mimo-v2-omni  = mata (lihat CAPTCHA, jawab)           ║
║  - Playwright    = tangan (klik, type, submit)            ║
║  - Himalaya      = telinga (terima email verifikasi)      ║
║  - $0 cost (pakai model Xiaomi yang sama API)             ║
╚═══════════════════════════════════════════════════════════╝
""")
    
    print("📊 Flow per airdrop:")
    print("  1. 🌐 Playwright buka halaman registrasi")
    print("  2. 📝 Isi form (email, username, address)")
    print("  3. 📸 Screenshot CAPTCHA area")
    print("  4. 👁️  mimo-v2-omni lihat & jawab CAPTCHA (~2-5 detik)")
    print("  5. ✅ mimo-v2.5-pro evaluasi jawaban & input")
    print("  6. 📨 Himalaya cek inbox untuk verifikasi link")
    print("  7. 📋 Update airdrop-recap.json")
    print()
    print("💰 Cost: $0 (pakai API Xiaomi yang sama)")
    print("⏱️  Estimasi: ~30-60 detik per airdrop")
    print("🧠 RAM impact: ~120MB (Playwright saja, model di cloud)")


# ============================================
# MAIN
# ============================================
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python3 captcha_pipeline.py solve <image_path> [captcha_type]")
        print("  python3 captcha_pipeline.py demo")
        print()
        print("captcha_type: recaptcha_v2 | hcaptcha | text | generic")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == "demo":
        demo()
    
    elif cmd == "solve":
        if len(sys.argv) < 3:
            print("❌ Need image path: python3 captcha_pipeline.py solve <image>")
            sys.exit(1)
        
        image_path = sys.argv[2]
        captcha_type = sys.argv[3] if len(sys.argv) > 3 else "generic"
        
        print(f"🔍 Solving CAPTCHA: {captcha_type}")
        print(f"📸 Image: {image_path}")
        print(f"👁️  Model: {VISION_MODEL}")
        print()
        
        result = solve_with_vision_model(image_path, captcha_type)
        print(json.dumps(result, indent=2))
    
    else:
        print(f"❌ Unknown command: {cmd}")
