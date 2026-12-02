# Blog_APP: Blog Management System with an AI Assistant

A FastAPI blogging platform with JWT and OAuth (Google, Facebook) sign-in, subscription plans with post limits, notifications, invoices, and a RAG-based assistant that answers questions about the app using a local LLM.

| Layer | Stack |
|---|---|
| API | Python, FastAPI, SQLAlchemy, Pydantic v2 |
| Auth | JWT (python-jose), bcrypt, Authlib (Google and Facebook OAuth 2.0) |
| Database | SQLite by default (`DATABASE_URL` to change) |
| AI assistant | sentence-transformers (`all-MiniLM-L6-v2`), Qdrant (local mode), Ollama (`llama3.2:3b`) |
| Packaging | Docker, docker-compose, GitHub Actions CI, pytest |

## Features
- Posts with images, drafts, scheduled publishing, search and pagination.
- Comments and likes, with in-app and email notifications.
- Subscription plans (Basic, Premium, Pro) that limit how many posts a user can create, plus PDF invoices and billing history.
- Personal dashboard with engagement analytics.
- AI assistant that answers questions about the app from a curated knowledge base (see below).

## AI assistant (RAG)
1. `RAG/documents.py` holds the knowledge base as question/answer documents.
2. `RAG/index_knowledge.py` embeds each document with `all-MiniLM-L6-v2` (384 dimensions, normalized) and stores it in a local Qdrant collection (cosine distance).
3. At query time `RAG/service.py` embeds the question and retrieves the top 3 documents. If the best score is below the relevance threshold (default 0.50) the assistant declines with a fixed message instead of guessing.
4. Otherwise the retrieved context goes to a local Ollama model (default `llama3.2:3b`) with a prompt that restricts the answer to that context.

Settings: `OLLAMA_URL`, `OLLAMA_MODEL`, `RAG_RELEVANCE_THRESHOLD` (see `.env.example`).

Build the index once: `python -m RAG.index_knowledge`.

> Status: this is a basic retrieval pipeline over a small curated knowledge base. There is no evaluation set yet, so no accuracy numbers are claimed.

## Quick start (local)
```bash
python -m venv venv && venv\Scripts\activate        # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                                # fill in the keys
uvicorn main:app --reload
```
Docs at http://localhost:8000/docs.

## Quick start (Docker)
```bash
cp .env.example .env
docker compose up --build
docker compose exec app python -m RAG.index_knowledge
docker compose exec ollama ollama pull llama3.2:3b
```

## Tests
```bash
pip install -r requirements-dev.txt
python -m pytest -q
```
The tests use a temporary SQLite database and cover registration, login, password hashing, JWT validation and protected routes.

## Security notes
- Set `JWT_SECRET_KEY` and `SESSION_SECRET_KEY` in `.env`. If they are missing the app starts with a random temporary key (users are logged out on every restart) and logs a warning.
- Never commit `.env` or the `.db` files; both are in `.gitignore`.
