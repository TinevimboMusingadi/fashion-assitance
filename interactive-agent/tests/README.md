# Interactive Agent tests

Run from the **repo root** (fashion-assitance) or from **interactive-agent**:

```bash
# From interactive-agent
pip install pytest httpx  # if not already in requirements
pytest tests/ -v

# From repo root
cd fashion-assitance
pip install pytest httpx
pytest interactive-agent/tests/ -v
```

- **test_health.py** – GET /health returns 200 and `status: ok` (does not require GEMINI_API_KEY to be valid).
- **test_config.py** – Config module loads; PROJECT_ROOT, SCREENSHOTS_DIR, PLAYWRIGHT_PROFILE_DIR exist; screen dimensions and MODEL_NAME set.

Optional: add `pytest` and `httpx` to `interactive-agent/requirements-dev.txt` if you want a dev dependency file.
