"""
Execute browser tool calls: delegate to BrowserController.run_tool so all
Playwright actions run on the dedicated loop (required on Windows for subprocess).
"""
from typing import Any

from browser_controller import BrowserController


async def execute(
    browser: BrowserController,
    tool_name: str,
    args: dict[str, Any],
) -> dict[str, Any]:
    """Run the given browser tool via the controller (on Playwright loop)."""
    return await browser.run_tool(tool_name, args)
