"""
FastAPI app for Interactive Agent: WebSocket /ws, static UI, screenshot API.
"""
import asyncio
import base64
import json
import logging
import sys
from pathlib import Path

# On Windows, asyncio needs ProactorEventLoop for subprocesses (required by Playwright).
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles

import config
import screenshot_store
from browser_controller import BrowserController
from gemini_session import GeminiSession
from action_executor import execute as execute_browser_action
import sub_agents
import dripcheck_tools

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Interactive Agent")

_cors_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
if getattr(config, "CORS_ORIGINS", None):
    _cors_origins.extend(s.strip() for s in config.CORS_ORIGINS.split(",") if s.strip())
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
)

# Mount static and screenshots
static_dir = Path(__file__).resolve().parent / "static"
if static_dir.is_dir():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
app.mount("/screenshots", StaticFiles(directory=str(config.SCREENSHOTS_DIR)), name="screenshots")


@app.get("/", response_class=HTMLResponse)
async def index():
    """Control UI - serve index.html if present."""
    index_path = static_dir / "index.html"
    if index_path.is_file():
        return FileResponse(index_path)
    return HTMLResponse("<h1>Interactive Agent</h1><p>WebSocket: <code>/ws</code></p>")


@app.get("/agent-home", response_class=HTMLResponse)
async def agent_home():
    """Agent home page (what the browser opens by default)."""
    agent_path = static_dir / "agent_home.html"
    if agent_path.is_file():
        return FileResponse(agent_path)
    return HTMLResponse("<h1>Agent Home</h1><p>Chat-style page for the agent.</p>")


@app.get("/health")
async def health():
    """Health check for proxies and monitoring. Optionally reports gemini/playwright."""
    out = {"status": "ok"}
    try:
        out["gemini"] = "ok" if (getattr(config, "GEMINI_API_KEY", None)) else "missing"
    except Exception:
        out["gemini"] = "error"
    try:
        import playwright.sync_api  # noqa: F401
        out["playwright"] = "ok"
    except Exception:
        out["playwright"] = "error"
    return out


@app.get("/api/screenshots")
async def api_screenshots():
    """List all saved screenshots and generated images."""
    return screenshot_store.list_screenshots()


@app.post("/api/upload")
async def api_upload(file: UploadFile = File(...)):
    """Accept uploaded image and save to screenshots."""
    data = await file.read()
    label = file.filename or "upload"
    ext = (Path(file.filename or "").suffix or ".jpg").lstrip(".")
    if ext.lower() not in ("jpg", "jpeg", "png", "webp"):
        ext = "jpg"
    filename = screenshot_store.save_generated(data, label, ext)
    return {"filename": filename, "url": f"/screenshots/generated/{filename}"}


# Browser tools (for tool routing)
BROWSER_TOOLS = {
    "navigate", "click_at", "type_text_at", "scroll_document", "scroll_at",
    "go_back", "go_forward", "key_combination", "wait_5_seconds", "hover_at",
}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    browser = BrowserController()
    gemini: GeminiSession | None = None
    uid: str | None = None
    tasks: list[asyncio.Task] = []
    initial_url = "http://localhost:8000/agent-home"

    def get_uid():
        return uid or ""

    async def send_json(obj: dict):
        try:
            await websocket.send_text(json.dumps(obj))
        except Exception:
            pass

    async def on_audio(data: bytes):
        await send_json({"type": "audio", "data": base64.standard_b64encode(data).decode()})

    async def on_transcription(role: str, text: str):
        await send_json({"type": "transcription", "role": role, "text": text})

    async def on_status(status: str):
        await send_json({"type": "status", "status": status})

    async def on_tool_call(tool_call):
        """Route tool_call to executor, sub_agents, or dripcheck_tools; send FunctionResponse."""
        fcs = getattr(tool_call, "function_calls", None) or []
        if not fcs:
            return
        results = []
        for fc in fcs:
            name = getattr(fc, "name", None) or (fc.get("name") if isinstance(fc, dict) else None)
            args = getattr(fc, "args", None) or (fc.get("args", {}) if isinstance(fc, dict) else {})
            if not isinstance(args, dict):
                args = {}
            try:
                if name in BROWSER_TOOLS:
                    out = await execute_browser_action(browser, name, args)
                elif name == "save_screenshot":
                    jpeg = await browser.screenshot()
                    label = args.get("label", "screenshot")
                    filename = screenshot_store.save(jpeg, label)
                    out = {"result": "ok", "filename": filename, "url": f"/screenshots/{filename}"}
                elif name == "analyze_screenshot":
                    text = sub_agents.analyze_image(
                        args.get("filename", ""),
                        args.get("prompt", "Describe this image."),
                    )
                    out = {"result": "ok", "text": text}
                elif name == "generate_image":
                    out = sub_agents.generate_image(
                        args.get("prompt", ""),
                        args.get("label", "generated"),
                        args.get("reference_filename"),
                    )
                elif name == "get_wardrobe_catalog":
                    out = dripcheck_tools.get_wardrobe_catalog(args.get("uid") or get_uid())
                elif name == "get_user_photos":
                    out = dripcheck_tools.get_user_photos(args.get("uid") or get_uid())
                elif name == "generate_outfit":
                    out = dripcheck_tools.generate_outfit(
                        args.get("uid") or get_uid(),
                        args.get("description_or_item_ids", ""),
                    )
                else:
                    out = {"result": "error", "message": f"Unknown tool: {name}"}
            except Exception as e:
                logger.exception("tool %s: %s", name, e)
                out = {"result": "error", "message": str(e)}
            results.append(out)
            await send_json({"type": "action", "name": name, "result": out})
        if gemini:
            await gemini.send_tool_response(fcs, results)

    try:
        # First message: connect (and optional auth)
        raw = await websocket.receive_text()
        msg = json.loads(raw)
        if msg.get("type") == "connect":
            initial_url = msg.get("url") or initial_url
        # Auth from first message is handled in audio_relay after connect; client may send auth next.

        await browser.launch(initial_url)
        gemini = GeminiSession(
            on_audio=on_audio,
            on_tool_call=on_tool_call,
            on_transcription=on_transcription,
            on_status=on_status,
        )
        await gemini.connect()

        # Screenshot loop: send to Gemini and to client (~1 fps)
        async def screenshot_loop():
            while True:
                await asyncio.sleep(1.0)
                try:
                    jpeg = await browser.screenshot()
                    if jpeg and gemini:
                        await gemini.send_screenshot(jpeg)
                    if jpeg:
                        await send_json({"type": "screenshot", "data": base64.standard_b64encode(jpeg).decode()})
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    logger.debug("screenshot_loop: %s", e)

        # Client message loop: auth (verify token, set uid) or audio -> Gemini
        async def audio_relay():
            nonlocal uid
            try:
                while True:
                    raw = await websocket.receive_text()
                    data = json.loads(raw)
                    if data.get("type") == "auth" and data.get("token"):
                        try:
                            import firebase_admin
                            from firebase_admin import auth as fb_auth
                            if not firebase_admin._apps and config.FIREBASE_SERVICE_ACCOUNT_KEY:
                                import dripcheck_tools
                                dripcheck_tools._get_firestore()
                            if firebase_admin._apps:
                                decoded = fb_auth.verify_id_token(data["token"])
                                uid = decoded.get("uid")
                                logger.info("Authenticated uid=%s", uid)
                        except Exception as e:
                            logger.warning("Auth verify failed: %s", e)
                        continue
                    if data.get("type") == "click_at":
                        try:
                            x = int(data.get("x", 0))
                            y = int(data.get("y", 0))
                            await execute_browser_action(
                                browser, "click_at", {"x": x, "y": y}
                            )
                        except Exception as e:
                            logger.debug("click_at: %s", e)
                        continue
                    if data.get("type") == "type_text_at":
                        try:
                            x = int(data.get("x", 0))
                            y = int(data.get("y", 0))
                            text = str(data.get("text", ""))
                            await execute_browser_action(
                                browser, "type_text_at", {"x": x, "y": y, "text": text}
                            )
                        except Exception as e:
                            logger.debug("type_text_at: %s", e)
                        continue
                    if data.get("type") == "audio" and data.get("data") and gemini:
                        chunk = base64.standard_b64decode(data["data"])
                        await gemini.send_audio(chunk)
            except asyncio.CancelledError:
                pass
            except WebSocketDisconnect:
                pass
            except Exception as e:
                logger.debug("audio_relay: %s", e)

        task_shot = asyncio.create_task(screenshot_loop())
        task_audio = asyncio.create_task(audio_relay())
        task_receive = asyncio.create_task(gemini.receive_loop())
        tasks = [task_shot, task_audio, task_receive]
        await asyncio.gather(*tasks)
    except WebSocketDisconnect:
        pass
    except json.JSONDecodeError:
        pass
    finally:
        for t in tasks:
            t.cancel()
            try:
                await t
            except asyncio.CancelledError:
                pass
        if gemini:
            await gemini.disconnect()
        await browser.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
