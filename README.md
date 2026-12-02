# 📝 Blog Management System

A full-stack blogging platform built with **FastAPI** and **SQLAlchemy**. Users can sign in with email, Google or Facebook, write posts with images, save drafts or schedule publishing, interact through likes and comments, get notifications, subscribe to plans with invoices, and ask an AI assistant questions about the platform.

![Python](https://img.shields.io/badge/Python-3.12-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.141-009688) ![Tests](https://img.shields.io/badge/tests-pytest-brightgreen) ![License](https://img.shields.io/badge/status-active-success)

## ✨ Features

| Area | What you get |
|---|---|
| 🔐 Authentication | Email + password, Google OAuth, Facebook OAuth (providers are optional), JWT access tokens, bcrypt hashing |
| 📝 Posts | Create, edit, delete, search and paginate; JPEG / PNG / WebP uploads up to 5 MB, validated by file content |
| 📅 Publishing | Publish now, save as draft, or schedule for a future time. A background job publishes due posts. Drafts are private to the author |
| 💬 Social | Comments and likes on published posts, no duplicate likes, email alerts to the author |
| 🔔 Notifications | In-app notifications for likes, comments and published scheduled posts, with unread count |
| 💳 Subscriptions | Basic / Premium / Pro plans with enforced limits on posts, likes and comments |
| 🧾 Billing | Billing history and PDF invoice generation (payment is simulated) |
| 🤖 AI assistant | RAG over the FAQ knowledge base (Qdrant + sentence-transformers + Ollama), with automatic fallback to a keyword FAQ |
| 📊 Dashboard | Per-user stats, per-post likes and comments, notifications panel, post creation form |

## 🏗️ Architecture

```
Browser dashboard (HTML/JS)
          │  JWT bearer token
          ▼
   FastAPI  (main.py)
   ├── auth.py        JWT + password hashing
   ├── plans.py       subscription limit checks
   ├── notification_utils.py  in-app notifications
   ├── ai_assistant.py  RAG answers with keyword-FAQ fallback
   ├── scheduler.py   APScheduler job → publishes due posts
   ├── invoice.py     PDF invoices (ReportLab)
   ├── email_utils.py SMTP notifications (background tasks)
   └── RAG/           embeddings + Qdrant vector store + Ollama
          │
          ▼
   SQLite via SQLAlchemy  (any SQLAlchemy URL through DATABASE_URL)
```

**Post lifecycle:** `draft` → `published`, or `scheduled` → (at `scheduled_at`) → `published`. Only `published` posts appear in the public feed and can be liked or commented on.

## 🔌 API overview

Interactive docs are at `/docs` once the server is running.

| Group | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/google/login`, `GET /auth/facebook/login` (+ `/callback` for each) |
| Posts | `GET /posts` (search, pagination), `GET /posts/mine?status=`, `GET /posts/{id}`, `POST /posts`, `PUT /posts/{id}`, `DELETE /posts/{id}` |
| Social | `POST /posts/{id}/comments`, `GET /posts/{id}/comments`, `POST` / `DELETE /posts/{id}/like` |
| Notifications | `GET /notifications`, `GET /notifications/unread-count`, `PATCH /notifications/{id}/read` |
| Subscriptions | `GET /subscriptions/plans`, `POST /subscriptions/subscribe/{plan_id}`, `GET /subscriptions/me`, `GET /billing/history` |
| Dashboard | `GET /user/dashboard`, `GET /user/dashboard/posts/{id}` |
| AI | `GET /ai/faqs`, `POST /ai/chat` |
| System | `GET /health` |

`POST /posts` takes form fields `title`, `content`, optional `image`, `publish_option` (`1` publish, `2` draft, `3` schedule) and `scheduled_at` (required for option 3).

## 💳 Plans

| Plan | Price | Posts | Likes | Comments |
|---|---|---|---|---|
| Basic | 0 | 2 | 10 | 5 |
| Premium | 499 | 5 | 50 | 25 |
| Pro | 999 | Unlimited | Unlimited | Unlimited |

Run `python seed_plans.py` to create or update these plans.

## 🚀 Quick start

```bash
git clone https://github.com/PrudhviKris/BLOG_Management_APP.git
cd BLOG_Management_APP
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                              # then edit the values
python seed_plans.py
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/dashboard, API docs at http://127.0.0.1:8000/docs.

### Configuration

All settings live in `.env` (see `.env.example`).

| Variable | Purpose |
|---|---|
| `JWT_SECRET_KEY` | Signs login tokens. If unset, a temporary key is generated and logins reset on restart |
| `SESSION_SECRET_KEY`, `SESSION_HTTPS_ONLY` | OAuth session cookie (set HTTPS-only to `true` in production) |
| `DATABASE_URL` | Defaults to `sqlite:///./blog.db` |
| `APP_TIMEZONE` | Zone for schedule times, default `Asia/Kolkata` |
| `GOOGLE_*`, `FACEBOOK_*` | Optional OAuth credentials; leave blank to disable that provider |
| `SMTP_*` | Email delivery (Mailtrap sandbox by default) |

Never commit `.env` or real secrets.

### Social login locally with ngrok

```bash
ngrok http 8000
```

Set the callback URLs in `.env` and in the Google / Facebook consoles to match exactly, for example `https://<your-domain>/auth/google/callback`.

### AI assistant (optional)

Install [Ollama](https://ollama.com), run `ollama pull llama3.2:3b`, and keep Ollama running. The knowledge base (`RAG/documents.py`) is indexed into Qdrant automatically when the app starts. If Ollama is not running, `/ai/chat` answers from the built-in keyword FAQ instead. Set `AI_ASSISTANT_MODE=faq` to always use the keyword FAQ.

## 🧪 Tests

```bash
pip install -r requirements-dev.txt
pytest
```

Tests cover auth, draft / scheduled / published visibility, the scheduler, plan limits, ownership checks, notifications, image validation, the dashboard and the AI chat (in keyword-FAQ mode, so no model is needed).

## 🐳 Docker

```bash
docker compose up --build                                  # app + Ollama
docker compose exec ollama ollama pull llama3.2:3b         # download the model once
```

Or just the app: `docker build -t blog-app . && docker run -p 8000:8000 --env-file .env blog-app`.

## 🔒 Security notes

- Passwords hashed with bcrypt; JWT secret read from the environment
- Upload type is verified from file content, extension chosen server-side
- Drafts and scheduled posts are hidden from everyone but the author
- OAuth accounts never silently merge with an existing email
- Error responses do not expose internals

## 🗺️ Roadmap

- PostgreSQL + Alembic migrations
- Refresh tokens, email verification, password reset
- HttpOnly-cookie sessions for the dashboard
- Roles and an admin dashboard
- Real payment provider
- GitHub Actions CI
- Redis caching and a task queue

## 👤 Author

**Prudhvi Krishna** · [github.com/PrudhviKris](https://github.com/PrudhviKris)
