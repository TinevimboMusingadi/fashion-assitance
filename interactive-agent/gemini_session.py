"""
Gemini Live API session: connect, send audio/screenshots, receive loop, tool response.
"""
import asyncio
import logging
from typing import Any, Callable, Awaitable

from google import genai
from google.genai import types

import config

logger = logging.getLogger(__name__)

# Browser control tools (0-999 normalized coordinates)
_BROWSER_FUNCTIONS = [
    {
        "name": "navigate",
        "description": "Navigate the browser to a URL.",
        "parameters": {
            "type": "object",
            "properties": {"url": {"type": "string", "description": "Full URL to open"}},
            "required": ["url"],
        },
    },
    {
        "name": "click_at",
        "description": "Click at normalized coordinates (0-999, x left to right, y top to bottom).",
        "parameters": {
            "type": "object",
            "properties": {
                "x": {"type": "integer", "description": "X coordinate 0-999"},
                "y": {"type": "integer", "description": "Y coordinate 0-999"},
            },
            "required": ["x", "y"],
        },
    },
    {
        "name": "type_text_at",
        "description": "Click at (x,y) and type the given text.",
        "parameters": {
            "type": "object",
            "properties": {
                "x": {"type": "integer"},
                "y": {"type": "integer"},
                "text": {"type": "string"},
            },
            "required": ["x", "y", "text"],
        },
    },
    {
        "name": "scroll_document",
        "description": "Scroll the page.",
        "parameters": {
            "type": "object",
            "properties": {
                "direction": {"type": "string", "enum": ["up", "down"]},
                "amount": {"type": "integer", "description": "Pixels to scroll"},
            },
            "required": ["direction", "amount"],
        },
    },
    {"name": "go_back", "description": "Browser back button."},
    {
        "name": "key_combination",
        "description": "Press key(s), e.g. Enter, Tab.",
        "parameters": {
            "type": "object",
            "properties": {"keys": {"type": "string"}},
            "required": ["keys"],
        },
    },
    {"name": "wait_5_seconds", "description": "Pause for 5 seconds."},
]

# Sub-agent and Dripcheck tools
_SUBAGENT_FUNCTIONS = [
    {
        "name": "save_screenshot",
        "description": "Save the current browser view with a label for the user.",
        "parameters": {
            "type": "object",
            "properties": {"label": {"type": "string"}},
            "required": ["label"],
        },
    },
    {
        "name": "analyze_screenshot",
        "description": "Analyze a saved screenshot with a prompt (e.g. describe outfit, extract text).",
        "parameters": {
            "type": "object",
            "properties": {
                "filename": {"type": "string"},
                "prompt": {"type": "string"},
            },
            "required": ["filename", "prompt"],
        },
    },
    {
        "name": "generate_image",
        "description": "Generate or edit an image. reference_filename is optional.",
        "parameters": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string"},
                "label": {"type": "string"},
                "reference_filename": {"type": "string"},
            },
            "required": ["prompt", "label"],
        },
    },
    {
        "name": "get_wardrobe_catalog",
        "description": "Get the user's wardrobe catalog (clothing items). Requires uid.",
        "parameters": {
            "type": "object",
            "properties": {"uid": {"type": "string"}},
            "required": ["uid"],
        },
    },
    {
        "name": "get_user_photos",
        "description": "Get the user's base photos for try-on. Requires uid.",
        "parameters": {
            "type": "object",
            "properties": {"uid": {"type": "string"}},
            "required": ["uid"],
        },
    },
    {
        "name": "generate_outfit",
        "description": "Generate an outfit image for the user. Requires uid and description or item IDs.",
        "parameters": {
            "type": "object",
            "properties": {
                "uid": {"type": "string"},
                "description_or_item_ids": {"type": "string"},
            },
            "required": ["uid", "description_or_item_ids"],
        },
    },
]


def _tools_config():
    """Build tools list for Live API config."""
    decls = []
    for f in _BROWSER_FUNCTIONS + _SUBAGENT_FUNCTIONS:
        decl = {"name": f["name"]}
        if f.get("description"):
            decl["description"] = f["description"]
        if f.get("parameters"):
            decl["parameters"] = f["parameters"]
        decls.append(decl)
    return [{"function_declarations": decls}]


class GeminiSession:
    """Wraps a Gemini Live WebSocket session with send/receive and callbacks."""

    def __init__(
        self,
        on_audio: Callable[[bytes], Awaitable[None]] | None = None,
        on_tool_call: Callable[[Any], Awaitable[None]] | None = None,
        on_transcription: Callable[[str, str], Awaitable[None]] | None = None,
        on_status: Callable[[str], Awaitable[None]] | None = None,
    ):
        self._on_audio = on_audio
        self._on_tool_call = on_tool_call
        self._on_transcription = on_transcription
        self._on_status = on_status
        self._client = None
        self._live_context = None
        self._session = None
        self._running = False

    async def connect(self) -> None:
        """Open Live API connection and store session."""
        if not (config.GEMINI_API_KEY or "").strip():
            raise ValueError(
                "GEMINI_API_KEY is not set. Add it to interactive-agent/.env or set the env var."
            )
        self._client = genai.Client(api_key=config.GEMINI_API_KEY)
        config_dict = {
            "response_modalities": ["AUDIO"],
            "tools": _tools_config(),
            "system_instruction": config.SYSTEM_INSTRUCTION,
        }
        # Optional: enable transcriptions
        config_dict["output_audio_transcription"] = {}
        self._live_context = self._client.aio.live.connect(
            model=config.MODEL_NAME,
            config=config_dict,
        )
        self._session = await self._live_context.__aenter__()
        self._running = True
        logger.info("Gemini Live session connected")

    async def disconnect(self) -> None:
        """Close the Live session and client."""
        self._running = False
        if self._live_context is not None:
            try:
                await self._live_context.__aexit__(None, None, None)
            except Exception as e:
                logger.debug("live_context __aexit__: %s", e)
            self._live_context = None
            self._session = None
        if self._client is not None:
            try:
                api_client = getattr(self._client, "_api_client", None)
                if api_client is not None and hasattr(api_client, "aclose"):
                    await api_client.aclose()
            except Exception as e:
                logger.debug("client aclose: %s", e)
            self._client = None
        logger.info("Gemini Live session disconnected")

    async def send_audio(self, pcm_bytes: bytes) -> None:
        """Send 16 kHz PCM audio to the model."""
        if self._session is None:
            return
        await self._session.send_realtime_input(
            audio=types.Blob(
                data=pcm_bytes,
                mime_type="audio/pcm;rate=16000",
            )
        )

    async def send_screenshot(self, jpeg_bytes: bytes) -> None:
        """Send a JPEG frame as video input (max ~1 fps)."""
        if self._session is None:
            return
        await self._session.send_realtime_input(
            video=types.Blob(
                data=jpeg_bytes,
                mime_type="image/jpeg",
            )
        )

    async def send_tool_response(
        self,
        function_calls: list[Any],
        results: list[dict[str, Any]],
    ) -> None:
        """Send function responses back to the model."""
        if self._session is None:
            return
        responses = []
        for fc, result in zip(function_calls, results):
            responses.append(
                types.FunctionResponse(
                    id=getattr(fc, "id", fc.get("id") if isinstance(fc, dict) else None),
                    name=getattr(fc, "name", fc.get("name") if isinstance(fc, dict) else None),
                    response=result,
                )
            )
        await self._session.send_tool_response(function_responses=responses)

    async def receive_loop(self) -> None:
        """Consume session.receive() and dispatch callbacks. Handles GoAway/resumption."""
        if self._session is None:
            return
        try:
            async for response in self._session.receive():
                if not self._running:
                    break
                # Audio chunk
                if (
                    getattr(response, "server_content", None)
                    and getattr(response.server_content, "model_turn", None)
                    and getattr(response.server_content.model_turn, "parts", None)
                ):
                    for part in response.server_content.model_turn.parts:
                        if getattr(part, "inline_data", None):
                            data = part.inline_data.data
                            if isinstance(data, str):
                                import base64
                                data = base64.b64decode(data)
                            if self._on_audio:
                                await self._on_audio(data)
                # Tool call
                if getattr(response, "tool_call", None):
                    if self._on_tool_call:
                        await self._on_tool_call(response.tool_call)
                # Transcriptions
                if getattr(response, "server_content", None):
                    sc = response.server_content
                    if getattr(sc, "input_transcription", None) and sc.input_transcription.text and self._on_transcription:
                        await self._on_transcription("user", sc.input_transcription.text)
                    if getattr(sc, "output_transcription", None) and sc.output_transcription.text and self._on_transcription:
                        await self._on_transcription("model", sc.output_transcription.text)
                # Status / GoAway could be checked here
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.exception("receive_loop error: %s", e)
            if self._on_status:
                await self._on_status("error")
