"""
Playwright browser controller: persistent Chromium context, screenshot, navigate.
Runs Playwright in a dedicated thread with ProactorEventLoop on Windows so subprocess
spawn works even when the main process uses SelectorEventLoop (e.g. Anaconda).
"""
import asyncio
import logging
import sys
import threading
from typing import Any

from playwright.async_api import async_playwright, BrowserContext, Page

import config

logger = logging.getLogger(__name__)


def _denormalize_x(x: int) -> int:
    x = max(0, min(999, x))
    return int(x * (config.SCREEN_WIDTH - 1) / 999)


def _denormalize_y(y: int) -> int:
    y = max(0, min(999, y))
    return int(y * (config.SCREEN_HEIGHT - 1) / 999)

# Dedicated thread + loop for Playwright (Windows needs ProactorEventLoop for subprocess).
_playwright_loop: asyncio.AbstractEventLoop | None = None
_playwright_thread: threading.Thread | None = None
_lock = threading.Lock()


def _get_playwright_loop() -> asyncio.AbstractEventLoop:
    """Get or create the dedicated Playwright event loop (Proactor on Windows)."""
    global _playwright_loop, _playwright_thread
    with _lock:
        if _playwright_loop is not None:
            return _playwright_loop
        if sys.platform == "win32":
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        loop = asyncio.new_event_loop()
        _playwright_loop = loop

        def run_loop():
            asyncio.set_event_loop(loop)
            loop.run_forever()

        _playwright_thread = threading.Thread(target=run_loop, daemon=True)
        _playwright_thread.start()
        return _playwright_loop


def _run_on_playwright_loop(coro):
    """Run a coroutine on the Playwright thread's loop; block until done."""
    loop = _get_playwright_loop()
    future = asyncio.run_coroutine_threadsafe(coro, loop)
    return future.result()


class BrowserController:
    """Manages a persistent Chromium profile for the agent to control."""

    def __init__(self) -> None:
        self._playwright = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    async def launch(self, initial_url: str = "about:blank") -> None:
        """Start Playwright and open a persistent context at the given URL."""
        controller = self
        async def _do_launch():
            controller._playwright = await async_playwright().start()
            controller._context = await controller._playwright.chromium.launch_persistent_context(
                user_data_dir=str(config.PLAYWRIGHT_PROFILE_DIR),
                viewport={
                    "width": config.SCREEN_WIDTH,
                    "height": config.SCREEN_HEIGHT,
                },
                headless=True,
            )
            async def _handle_new_page(page: Page) -> None:
                controller._page = page
                try:
                    await page.set_viewport_size(
                        {"width": config.SCREEN_WIDTH, "height": config.SCREEN_HEIGHT}
                    )
                except Exception as e:
                    logger.debug("set_viewport_size on new page failed: %s", e)

            controller._context.on(
                "page",
                lambda page: asyncio.create_task(_handle_new_page(page)),
            )
            controller._page = await controller._context.new_page()
            await controller._page.set_viewport_size(
                {"width": config.SCREEN_WIDTH, "height": config.SCREEN_HEIGHT}
            )
            if initial_url and initial_url != "about:blank":
                await controller._page.goto(initial_url, wait_until="domcontentloaded")
            logger.info("Browser launched at %s", initial_url)

        # Run on dedicated loop so subprocess works on Windows (ProactorEventLoop).
        await asyncio.get_event_loop().run_in_executor(
            None, lambda: _run_on_playwright_loop(_do_launch())
        )

    async def screenshot(self) -> bytes:
        """Return current page as JPEG bytes."""
        if self._page is None:
            return b""
        async def _do():
            return await self._page.screenshot(type="jpeg", quality=85)
        return await asyncio.get_event_loop().run_in_executor(
            None, lambda: _run_on_playwright_loop(_do())
        )

    async def goto(self, url: str) -> None:
        """Navigate to URL."""
        if self._page is None:
            return
        async def _do():
            await self._page.goto(url, wait_until="domcontentloaded")
        await asyncio.get_event_loop().run_in_executor(
            None, lambda: _run_on_playwright_loop(_do())
        )

    async def close(self) -> None:
        """Close context and Playwright."""
        if self._context or self._playwright:
            controller = self
            async def _do():
                if controller._context:
                    await controller._context.close()
                    controller._context = None
                    controller._page = None
                if controller._playwright:
                    await controller._playwright.stop()
                    controller._playwright = None
                logger.info("Browser closed")
            await asyncio.get_event_loop().run_in_executor(
                None, lambda: _run_on_playwright_loop(_do())
            )

    async def run_tool(self, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        """Run a browser tool on the Playwright loop; returns result dict."""
        async def _do_tool():
            page = self._page
            if page is None:
                return {"result": "error", "message": "Browser not launched"}
            try:
                if tool_name == "navigate":
                    url = args.get("url", "")
                    await page.goto(url, wait_until="domcontentloaded")
                    return {"result": "ok", "url": url}
                if tool_name == "click_at":
                    x, y = _denormalize_x(int(args.get("x", 0))), _denormalize_y(int(args.get("y", 0)))
                    await page.mouse.click(x, y)
                    return {"result": "ok", "x": x, "y": y}
                if tool_name == "hover_at":
                    x, y = _denormalize_x(int(args.get("x", 0))), _denormalize_y(int(args.get("y", 0)))
                    await page.mouse.move(x, y)
                    return {"result": "ok"}
                if tool_name == "type_text_at":
                    x, y = _denormalize_x(int(args.get("x", 0))), _denormalize_y(int(args.get("y", 0)))
                    await page.mouse.click(x, y)
                    await page.keyboard.type(args.get("text", ""), delay=50)
                    return {"result": "ok"}
                if tool_name == "scroll_document":
                    direction = args.get("direction", "down")
                    amount = int(args.get("amount", 300))
                    if direction == "up":
                        amount = -amount
                    await page.mouse.wheel(0, amount)
                    return {"result": "ok", "scroll": amount}
                if tool_name == "scroll_at":
                    x, y = _denormalize_x(int(args.get("x", 0))), _denormalize_y(int(args.get("y", 0)))
                    delta_y = int(args.get("delta_y", 100))
                    await page.mouse.move(x, y)
                    await page.mouse.wheel(0, delta_y)
                    return {"result": "ok"}
                if tool_name == "go_back":
                    await page.go_back()
                    return {"result": "ok", "url": page.url}
                if tool_name == "go_forward":
                    await page.go_forward()
                    return {"result": "ok", "url": page.url}
                if tool_name == "key_combination":
                    keys = args.get("keys", "Enter")
                    await page.keyboard.press(keys)
                    return {"result": "ok", "keys": keys}
                if tool_name == "wait_5_seconds":
                    await asyncio.sleep(5)
                    return {"result": "ok"}
                return {"result": "error", "message": f"Unknown tool: {tool_name}"}
            except Exception as e:
                logger.exception("run_tool %s: %s", tool_name, e)
                return {"result": "error", "message": str(e)}

        return await asyncio.get_event_loop().run_in_executor(
            None, lambda: _run_on_playwright_loop(_do_tool())
        )