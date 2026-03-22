"""
Dripcheck tools: get_wardrobe_catalog, get_user_photos, generate_outfit.
Uses Firebase Admin to read Firestore (users/{uid}/wardrobe, users/{uid}.personPhotos).
"""
import json
import logging
from typing import Any

import config

logger = logging.getLogger(__name__)

_firestore = None


def _get_firestore():
    global _firestore
    if _firestore is not None:
        return _firestore
    if not config.FIREBASE_SERVICE_ACCOUNT_KEY:
        return None
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
        if not firebase_admin._apps:
            cred = credentials.Certificate(
                json.loads(config.FIREBASE_SERVICE_ACCOUNT_KEY)
            )
            firebase_admin.initialize_app(cred)
        _firestore = firestore.client()
        return _firestore
    except Exception as e:
        logger.exception("Firebase init: %s", e)
        return None


def get_wardrobe_catalog(uid: str) -> dict[str, Any]:
    """Return list of clothing items for the user from Firestore."""
    db = _get_firestore()
    if db is None:
        return {"result": "error", "message": "Firebase not configured"}
    try:
        snap = db.collection("users").document(uid).collection("wardrobe").get()
        items = [{"id": d.id, **d.to_dict()} for d in snap.docs]
        return {"result": "ok", "items": items, "count": len(items)}
    except Exception as e:
        logger.exception("get_wardrobe_catalog: %s", e)
        return {"result": "error", "message": str(e)}


def get_user_photos(uid: str) -> dict[str, Any]:
    """Return list of base/person photos for the user from Firestore."""
    db = _get_firestore()
    if db is None:
        return {"result": "error", "message": "Firebase not configured"}
    try:
        doc = db.collection("users").document(uid).get()
        data = doc.to_dict() if doc.exists else {}
        photos = data.get("personPhotos") or []
        return {"result": "ok", "photos": photos, "count": len(photos)}
    except Exception as e:
        logger.exception("get_user_photos: %s", e)
        return {"result": "error", "message": str(e)}


def generate_outfit(uid: str, description_or_item_ids: str) -> dict[str, Any]:
    """
    Placeholder: full outfit generation runs in Dripcheck Next.js (orchestrator + GCS).
    Returns a message directing the user to the dashboard.
    """
    return {
        "result": "ok",
        "message": "To generate an outfit image, use the Dripcheck dashboard chat: describe the outfit or pick items from your wardrobe and ask the agent to generate it.",
        "uid": uid,
    }
