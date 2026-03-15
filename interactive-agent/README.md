# Interactive Agent (Gemini Live + Computer Use)

Backend for the Dripcheck **Interactive Agent**: voice conversation with Gemini Live API and browser control via Playwright (screenshots as video frames, custom tools for click/scroll/navigate). Optional Dripcheck tools (wardrobe catalog, user photos) use Firebase.

## How this connects to Dripcheck (Vercel / Next.js)

**Yes, the backend is designed to connect to the Vercel app.** Two ways to use it:

| Use | Where | What you see |
|-----|--------|---------------|
| **Standalone test** | `http://localhost:8000` (this repo’s `static/` UI) | Simple test page: Connect, mic, transcript, screenshot strip. Good for trying the backend without the Next.js app. |
| **Native in Dripcheck** | Next.js app → `/dashboard/live` (Vercel or local) | The **real** experience: same Dripcheck look and auth. You click “Connect”; the app opens a WebSocket to **this** backend. The backend runs a headless browser (e.g. Dripcheck or wardrobe), takes screenshots, sends them to Gemini and back to the client. **Screenshots and agent view are shown inside the Dripcheck UI** (transcript, mic, optional screenshot strip). So the agent “lives” inside Dripcheck and uses your wardrobe/outfit data. |

Flow: **Dripcheck (Next.js)** ↔ WebSocket ↔ **this Python backend** ↔ Gemini Live + Playwright. The backend does the “scan and browse”; the Next.js app displays the agent’s view and voice inside the product. Set `NEXT_PUBLIC_INTERACTIVE_AGENT_WS` in the Next.js app so it points to this backend (e.g. `ws://localhost:8000/ws` locally or `wss://agent.yourdomain.com/ws` in production).

## Run locally

1. **Clone and enter the folder**
   ```bash
   cd interactive-agent
   ```

2. **Create a virtualenv and install dependencies**
   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   playwright install chromium
   ```

3. **Environment variables**
   - `GEMINI_API_KEY` (required): Your Gemini API key.
   - `FIREBASE_SERVICE_ACCOUNT_KEY` (optional): JSON string of the Firebase service account key for Dripcheck Firestore (wardrobe, user photos).
   - Create a `.env` file in the `interactive-agent` folder or export in the shell.

   **`.env` format:** Use one `KEY=value` per line. If you see `python-dotenv could not parse statement starting at line N`, fix that line: avoid unquoted `#` or `=` in values; for JSON (e.g. Firebase key) put the whole value on one line and quote it, e.g. `FIREBASE_SERVICE_ACCOUNT_KEY='{"type":"service_account",...}'`.

   **Windows:** Run the server with `python run_server.py` (not `uvicorn main:app` directly). The launcher sets the Windows Proactor event loop before uvicorn starts, so Playwright can spawn the browser. If you still see `NotImplementedError`, use the project’s venv (e.g. `.venv312`) and run `python run_server.py` from the `interactive-agent` folder.

4. **Start the server**
   ```bash
   # On Windows (required for Playwright): use the launcher so the event loop supports subprocesses
   python run_server.py

   # On macOS/Linux you can use either:
   python run_server.py
   # or
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```
   Open http://localhost:8000 — use the control UI to Connect and speak. The agent’s browser opens `/agent-home` by default.

## Run with Docker

```bash
# Build and run
docker compose up --build

# Or plain docker
docker build -t interactive-agent .
docker run -p 8000:8000 -e GEMINI_API_KEY=your_key interactive-agent
```

Use volumes to persist screenshots and Playwright profile:
- `-v $(pwd)/screenshots:/app/screenshots`
- `-v $(pwd)/playwright-profile:/app/playwright-profile`

## Phase 2: Next.js app

The Dripcheck Next.js app (Vercel) connects to this backend via WebSocket. Set:
- `NEXT_PUBLIC_INTERACTIVE_AGENT_WS=ws://localhost:8000/ws` (local)
- `NEXT_PUBLIC_INTERACTIVE_AGENT_WS=wss://agent.yourdomain.com/ws` (production)

See the project plan (`.cursor/plans/`) for Phase 2 (new route `/dashboard/live`, auth token, CORS) and Phase 3 (GCP VM deployment). **GCP deployment steps:** [DEPLOYMENT.md](DEPLOYMENT.md) (VM, Docker, reverse proxy, TLS, Vercel env, Phase 4 hardening).

## Testing

Run the test suite to verify config, health, and WebSocket handshake:

```bash
cd interactive-agent
pip install pytest httpx   # if not already installed
pytest tests/ -v
```

- `tests/test_config.py` — Config and paths
- `tests/test_health.py` — GET /health returns 200 and status/gemini/playwright
- `tests/test_websocket.py` — WebSocket /ws accepts a connect message (may take a few seconds)

Manual checks: open http://localhost:8000, click Connect, speak and confirm you see transcript and agent reply; use “save screenshot” or ask the agent to navigate to verify tools.

## Endpoints

- `GET /` — Control UI (index.html)
- `GET /agent-home` — Page the agent’s browser opens
- `GET /health` — Health check
- `GET /api/screenshots` — List saved screenshots and generated images
- `POST /api/upload` — Upload an image (multipart file)
- `WebSocket /ws` — Real-time session (connect, audio, screenshots, tool responses)

## How to deploy

The Next.js app (Dripcheck) must have **`NEXT_PUBLIC_INTERACTIVE_AGENT_WS`** set to this backend’s WebSocket URL so the Live Agent page can connect. Then:

1. **Local / dev:** Run `python run_server.py` and set `NEXT_PUBLIC_INTERACTIVE_AGENT_WS=ws://localhost:8000/ws` in the Next.js app (e.g. `.env.local`).

2. **Production (GCP VM):** Follow **[DEPLOYMENT.md](DEPLOYMENT.md)** for:
   - Creating a GCP Compute Engine VM (e.g. e2-small, Ubuntu 22.04)
   - Installing Docker and running this app in a container
   - Setting up a reverse proxy (Nginx or Caddy) with TLS (e.g. Let’s Encrypt)
   - Setting `NEXT_PUBLIC_INTERACTIVE_AGENT_WS=wss://agent.yourdomain.com/ws` in Vercel and redeploying

3. **Docker only (no GCP):** `docker compose up --build` (see “Run with Docker” above). Expose port 8000 and set the Next.js env to that host’s WebSocket URL.
