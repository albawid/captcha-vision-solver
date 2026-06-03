# 🤖 CAPTCHA Vision Solver

Zero-cost CAPTCHA solving using AI vision model (mimo-v2-omni) instead of paid APIs.

## How It Works

```
Playwright Stealth → Screenshot CAPTCHA → Vision Model → Solve
```

**Dual-model architecture:**
- **mimo-v2-omni** — Vision model that sees and answers CAPTCHA challenges
- **mimo-v2.5-pro** — Reasoning model for strategy and planning

## Features

- ✅ Zero cost (uses Xiaomi API)
- ✅ reCAPTCHA v2 image grid solving
- ✅ Playwright stealth browser automation
- ✅ Multiple CAPTCHA type support (reCAPTCHA, hCaptcha, text)
- ✅ Solve logging and analytics

## Quick Start

```bash
pip install httpx playwright
playwright install chromium
export XIAOMI_API_KEY="your-key"

# Demo
python3 scripts/captcha_pipeline.py demo

# Solve
python3 scripts/captcha_pipeline.py solve screenshot.png recaptcha_v2
```

## File Structure

```
├── SKILL.md                       # Full skill documentation
├── scripts/
│   ├── captcha_pipeline.py        # Main solver (dual-model)
│   └── cloak_test.py              # CloakBrowser E2E test
└── README.md
```

## Test Results

- **reCAPTCHA v2 demo:** ✅ Correctly identified motorcycle positions [4,5,7]
- **Cost per solve:** $0
- **Speed:** ~5-10 seconds per analysis

## Limitations

- Auto-click not yet implemented (returns positions only)
- reCAPTCHA v2 only (v3 score-based not tested)
- Cloudflare Turnstile NOT solvable (different mechanism)

## License

MIT
