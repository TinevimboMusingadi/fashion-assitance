"""
Launcher for the Interactive Agent server. Sets Windows event loop policy before
uvicorn runs, so Playwright can spawn the browser subprocess (avoids NotImplementedError).
Run: python run_server.py
"""
import sys

if sys.platform == "win32":
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
