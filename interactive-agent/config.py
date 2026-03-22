"""
Configuration for the Interactive Agent backend (Gemini Live + Playwright).
"""
import os
from pathlib import Path

# Load .env from this directory so GEMINI_API_KEY is set when running the server.
# Use one KEY=value per line; quote values that contain # or = (e.g. FIREBASE_SERVICE_ACCOUNT_KEY='{"type":...}').
_PROJECT_ROOT = Path(__file__).resolve().parent
_dotenv_path = _PROJECT_ROOT / ".env"
if _dotenv_path.is_file():
    try:
        from dotenv import load_dotenv
        load_dotenv(_dotenv_path, override=True)
    except ImportError:
        pass
    except Exception:
        pass  # e.g. parse error on a line; env may still be set from shell

# Live API model (native audio)
MODEL_NAME = os.environ.get(
    "LIVE_MODEL_NAME",
    "gemini-2.5-flash-native-audio-preview-12-2025",
)

# Sub-agents: Flash for image analysis, image-gen for generation
FLASH_MODEL = os.environ.get("FLASH_MODEL", "gemini-2.0-flash")
IMAGE_GEN_MODEL = os.environ.get(
    "IMAGE_GEN_MODEL",
    "gemini-2.0-flash-preview-image-generation",
)

# Playwright viewport (fixed so 0-999 coords map consistently)
SCREEN_WIDTH = int(os.environ.get("SCREEN_WIDTH", "1280"))
SCREEN_HEIGHT = int(os.environ.get("SCREEN_HEIGHT", "720"))

# Paths (relative to interactive-agent root)
PROJECT_ROOT = Path(__file__).resolve().parent
SCREENSHOTS_DIR = PROJECT_ROOT / "screenshots"
GENERATED_DIR = SCREENSHOTS_DIR / "generated"
PLAYWRIGHT_PROFILE_DIR = PROJECT_ROOT / "playwright-profile"

# Ensure dirs exist
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
GENERATED_DIR.mkdir(parents=True, exist_ok=True)
PLAYWRIGHT_PROFILE_DIR.mkdir(parents=True, exist_ok=True)

# API key and optional Firebase (loaded from env)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
FIREBASE_SERVICE_ACCOUNT_KEY = os.environ.get("FIREBASE_SERVICE_ACCOUNT_KEY", "")

# Optional: comma-separated CORS origins (e.g. https://your-app.vercel.app)
CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "")

# System instruction for the Live agent
SYSTEM_INSTRUCTION = """You are a helpful fashion and outfit assistant with the ability to see and control a web browser.

You receive periodic screenshots of the browser as video frames. You can act on the page using these tools:
- navigate(url): open a URL
- click_at(x, y): click at normalized coordinates (0-999 in x and y)
- type_text_at(x, y, text): click at (x,y) and type text
- scroll_document(direction, amount): scroll the page ("up" or "down", amount in pixels)
- go_back(): browser back
- key_combination(keys): e.g. "Enter", "Tab"
- wait_5_seconds(): pause

You can also:
- save_screenshot(label): save the current view with a label for the user
- analyze_screenshot(filename, prompt): analyze a saved image with a prompt (describe outfit, extract text, etc.)
- generate_image(prompt, label, reference_filename): generate or edit an image; reference_filename is optional

If the user has linked their Dripcheck account, you have access to:
- get_wardrobe_catalog(uid): list their clothing items
- get_user_photos(uid): list their base photos for try-on
- generate_outfit(uid, description_or_item_ids): generate an outfit image for the user

All coordinates in tool arguments are normalized 0-999 (x from left to right, y from top to bottom). Use the screenshot to decide where to click or type. Be concise in speech and efficient with actions."""
