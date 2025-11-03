Celery scaffold (optional)

This project includes a lightweight Celery scaffold to run the guide-generation job in a separate worker.

Files added:
- `celery_app.py` — Celery application configured via env vars `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND` (defaults to `redis://redis:6379/0`).
- `tasks/generate_guide_task.py` — Example Celery task `generate_guides(job_id, delay=1)` that performs the same work as the in-process background job. If Celery is not installed or not configured, this module exposes a normal callable fallback so the app continues to work.
- `docker-compose.celery.yml` — Example snippet to run Redis + worker.

How to run locally (development)

1. Install Celery and Redis (if not already):

```powershell
pip install celery redis
```

2. Start Redis + worker using Docker Compose (from repo root):

```powershell
docker compose -f docker-compose.celery.yml up --build
```

3. Configure env vars (optional):

- `CELERY_BROKER_URL` — broker URL (default: `redis://redis:6379/0` when using the compose snippet)
- `CELERY_RESULT_BACKEND` — result backend (defaults to the same Redis URL)

Additionally, to enable the Hugging Face Inference integration used by the guide generator, set:

- `HF_API_KEY` — your Hugging Face access token (keep it secret)
- `HF_MODEL` — model id to use (default: `gpt2`)
- `HF_API_URL` — optional custom HF inference base URL (default: `https://api-inference.huggingface.co/models`)

Example `.env` entries:

```
HF_API_KEY=hf_...your_token_here...
HF_MODEL=gpt2
```

If `HF_API_KEY` is not present the generator will fall back to a simple comment-aggregation summary (safe for development and tests).

4. Enqueue guide generation via API: POST /api/v1/guides/generate

Notes:
- The FastAPI endpoint will try to enqueue the Celery task if Celery is importable; otherwise it falls back to the existing BackgroundTasks approach so tests and local runs without Celery continue to work.
- Celery and Redis are optional for local development; the scaffold is provided to make switching to external workers simple.
