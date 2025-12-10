# NotebookLM-Inspired Study Tool

Small FastAPI + SQLite backend with a minimal HTML frontend to simulate NotebookLM-style study assistance: ingest sources, ask dialogue-mode questions, and create short video-style outlines using the Groq API.

## Quickstart
1. Install Python 3.11+.
2. `pip install -r requirements.txt`
3. Set your Groq key (optional because the provided key is baked in, but env is safer):  
   `setx GROQ_API_KEY "your_key"` on Windows.
4. Run the backend:  
   `uvicorn backend.main:app --reload --port 8000`
5. Open the UI at `http://localhost:8000/static/index.html`

## Features
- Ingest PDF or YouTube sources into SQLite.
- Dialogue Q&A: student question → Groq returns a short teacher/student exchange.
- Video outline: script-style title and bullets for a 2-minute video.
- CORS open for quick local testing.

## Endpoints
- `POST /api/ingest/pdf?path=...` — read local PDF into DB.
- `POST /api/ingest/youtube?url=...` — fetch transcript (if available) into DB.
- `GET /api/documents` — list stored docs.
- `POST /api/qa` — body `{question, document_id?}`.
- `POST /api/video-summary` — body `{document_id?}`.
- `GET /api/health` — service check.

## Notes
- DB lives at `data/study_tool.db`. Delete it to start fresh.
- YouTube transcripts require availability via `youtube-transcript-api`; if none is found, a placeholder is stored.
- The system prompt is light; adjust in `backend/main.py` for tone/length.

## Repository
This repo was empty; initial scaffold added here. Upstream link: https://github.com/sankalp250/citrineassignmeent.git

