"""
Persist screenshots and generated images; list them for the UI.
"""
import re
import time
from pathlib import Path

import config


def _safe_label(label: str) -> str:
    """Make a string safe for use in filenames."""
    s = re.sub(r"[^\w\-.]", "_", label or "unnamed")[:80]
    return s or "unnamed"


def save(jpeg_bytes: bytes, label: str) -> str:
    """Save JPEG bytes under screenshots/ with optional label. Returns filename."""
    name = _safe_label(label)
    ts = int(time.time() * 1000)
    filename = f"{name}_{ts}.jpg"
    path = config.SCREENSHOTS_DIR / filename
    path.write_bytes(jpeg_bytes)
    return filename


def save_generated(image_bytes: bytes, label: str, ext: str = "png") -> str:
    """Save generated image under screenshots/generated/. Returns filename."""
    name = _safe_label(label)
    ts = int(time.time() * 1000)
    filename = f"{name}_{ts}.{ext.lstrip('.')}"
    path = config.GENERATED_DIR / filename
    path.write_bytes(image_bytes)
    return filename


def list_screenshots() -> list[dict]:
    """Return list of {filename, url} for all saved and generated images."""
    out = []
    for d, base in [(config.SCREENSHOTS_DIR, "/screenshots"), (config.GENERATED_DIR, "/screenshots/generated")]:
        if not d.exists():
            continue
        for f in d.iterdir():
            if f.is_file() and f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                out.append({"filename": f.name, "url": f"{base}/{f.name}"})
    return out


def get_path(filename: str) -> Path | None:
    """Resolve a stored filename to full path, or None if not found."""
    for d in (config.SCREENSHOTS_DIR, config.GENERATED_DIR):
        p = d / filename
        if p.is_file():
            return p
    return None
