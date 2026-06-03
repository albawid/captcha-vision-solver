name: captcha-vision-solver
description: >
  CAPTCHA solver using AI vision model (mimo-v2-omni) — zero cost, self-contained.
  Tested pipeline: Playwright stealth → screenshot → vision model → solve.
version: 1.0.0
author: Albawid's Maid Bot
license: MIT
triggers:
  - user asks to solve CAPTCHA
  - user asks about captcha bypass
  - user mentions reCAPTCHA, hCaptcha, Cloudflare Turnstile
  - airdrop automation needs CAPTCHA solving
---

# CAPTCHA Vision Solver (mimo-v2-omni)

Zero-cost CAPTCHA solving using AI vision model instead of paid APIs (2captcha, etc).

## Status: EXPERIMENTAL (2026-05-28)

- ✅ mimo-v2-omni vision reads CAPTCHA images accurately
- ✅ Playwright stealth navigates and screenshots correctly
- ✅ E2E pipeline works on reCAPTCHA v2 demo
- ⚠️ CloakBrowser binary SIGTRAP on STB (kernel/ARM issue) — use regular Playwright instead
- ⚠️ Auto-click (clicking correct grid positions) NOT yet implemented

## Architecture

```
Browser (Playwright stealth)
  → Navigate to target page
  → Click reCAPTCHA checkbox
  → Screenshot the image challenge
  → Send to mimo-v2-omni vision
  → Model returns grid positions (e.g., [4,5,7])
  → Click matching tiles
  → Submit
```

## Working Components

### 1. mimo-v2-omni Vision (VERIFIED)

- **API:** OpenAI-compatible endpoint
- **Cost:** $0 (same Xiaomi API as mimo-v2.5-pro)
- **Speed:** ~5-10s per analysis, ~2000 tokens
- **Accuracy:** Correctly identified reCAPTCHA challenge + grid positions in testing

### 2. Playwright Stealth (VERIFIED)

```python
from playwright.sync_api import sync_playwright

pw = sync_playwright().start()
browser = pw.chromium.launch(
    headless=True,
    args=['--no-sandbox', '--disable-blink-features=AutomationControlled']
)
context = browser.new_context(
    viewport={'width': 1280, 'height': 900},
    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36',
)
page = context.new_page()
page.add_init_script('Object.defineProperty(navigator, "webdriver", {get: () => undefined});')
```

## Vision Prompt Template

```
This is a reCAPTCHA v2 image challenge. What is the challenge asking?
(e.g., "select all squares with traffic lights")
Describe each image in the 3x3 grid (positions 1-9, left-to-right, top-to-bottom).
Which positions match the challenge?
Return ONLY a JSON array of matching positions: [1,3,7]
```

## Scripts

- `scripts/captcha_pipeline.py` — Main solver (dual-model architecture)
- `scripts/cloak_test.py` — CloakBrowser E2E test

## E2E Test Results (2026-05-28)

- **URL:** `https://recaptcha-demo.appspot.com/recaptcha-v2-checkbox.php`
- **Challenge:** "Select all squares with motorcycles"
- **Vision answer:** Positions 4, 5, 7 (correct — front wheel, body/seat, front wheel)

## Known Limitations

1. **No auto-click yet** — vision returns positions but script doesn't click them
2. **reCAPTCHA v2 only** — v3 (score-based) and hCaptcha not tested
3. **Rate limiting** — Google may block after multiple solves from same IP
4. **Image challenge varies** — sometimes 4x4 grid, sometimes single image
5. **Cloudflare Turnstile** — NOT solvable via vision (fingerprinting-based)

## Setup

```bash
# Install dependencies
pip install httpx playwright
playwright install chromium

# Set API key
export XIAOMI_API_KEY="your-api-key"

# Run demo
python3 scripts/captcha_pipeline.py demo

# Solve a CAPTCHA screenshot
python3 scripts/captcha_pipeline.py solve /path/to/captcha.png recaptcha_v2
```
