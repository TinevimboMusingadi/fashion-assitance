"""
Sub-agents: Flash for image analysis, image-gen model for generation.
Uses standard generate_content API (non-Live).
"""
import base64
import logging
from pathlib import Path

from google import genai
from google.genai import types

import config
import screenshot_store

logger = logging.getLogger(__name__)

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


def analyze_image(image_filename: str, prompt: str) -> str:
    """
    Load a saved screenshot and ask Flash to analyze it with the given prompt.
    Returns the model's text response.
    """
    path = screenshot_store.get_path(image_filename)
    if path is None or not path.is_file():
        return f"Error: image file not found: {image_filename}"
    client = _get_client()
    image_bytes = path.read_bytes()
    b64 = base64.standard_b64encode(image_bytes).decode("ascii")
    mime = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    response = client.models.generate_content(
        model=config.FLASH_MODEL,
        contents=[
            types.Content(
                role="user",
                parts=[
                    types.Part.from_bytes(data=image_bytes, mime_type=mime),
                    types.Part.from_text(text=prompt),
                ],
            )
        ],
    )
    if not response.text:
        return "No text in response."
    return response.text


def generate_image(
    prompt: str,
    label: str,
    reference_filename: str | None = None,
) -> dict:
    """
    Generate or edit an image with the image-gen model.
    Saves to screenshot_store and returns {filename, url, text}.
    """
    client = _get_client()
    parts = [types.Part.from_text(text=prompt)]
    if reference_filename:
        path = screenshot_store.get_path(reference_filename)
        if path and path.is_file():
            ref_bytes = path.read_bytes()
            mime = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
            parts.insert(0, types.Part.from_bytes(data=ref_bytes, mime_type=mime))
    try:
        response = client.models.generate_content(
            model=config.IMAGE_GEN_MODEL,
            contents=[types.Content(role="user", parts=parts)],
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"],
            ),
        )
    except Exception as e:
        logger.exception("generate_image: %s", e)
        return {"filename": "", "url": "", "text": f"Error: {e}"}
    text = (response.text or "").strip()
    # Extract first image part
    filename = ""
    url = ""
    if response.candidates:
        for part in response.candidates[0].content.parts:
            if getattr(part, "inline_data", None):
                data = part.inline_data.data
                if isinstance(data, str):
                    data = base64.b64decode(data)
                ext = "png"
                if getattr(part.inline_data, "mime_type", "").startswith("image/jpeg"):
                    ext = "jpg"
                filename = screenshot_store.save_generated(data, label, ext)
                url = f"/screenshots/generated/{filename}"
                break
    return {"filename": filename, "url": url, "text": text}
