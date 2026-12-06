# Demo video pipeline

Voice first, then record the real app, then assemble.

1. `GEMINI_API_KEY=... python3 tts.py Aoede` writes `vo/*.wav` + `vo.json` (per-line timings).
2. Start the app in demo mode (no Firebase, uses `data/`):
   `DEMO_MODE=1 NEXT_PUBLIC_DEMO_MODE=1 NEXT_PUBLIC_FIREBASE_API_KEY=demo NEXT_PUBLIC_FIREBASE_PROJECT_ID=demo npx next dev -p 3100`
3. `node record.js` drives a headless browser through the app at the voice's pace (`rec/*.webm`, `starts.json`).
4. `python3 assemble.py` cuts page-load waits, places the voice, adds captions and loudness: `dripcheck_demo.mp4`.

Demo mode is for recording only. Never set `DEMO_MODE` in production: it skips authentication.
