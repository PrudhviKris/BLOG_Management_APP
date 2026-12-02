"""Posts, publishing, plan limits, notifications, dashboard and AI endpoints."""

import uuid
from datetime import datetime, timedelta

import pytest

from database import SessionLocal
from models import Post
from scheduler import publish_due_posts

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


def make_user(client):
    name = f"u{uuid.uuid4().hex[:10]}"
    creds = {"username": name, "email": f"{name}@example.com", "password": "Secret123"}
    assert client.post("/auth/register", json=creds).status_code == 201
    r = client.post("/auth/login", data={"username": name, "password": "Secret123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def create_post(client, headers, **fields):
    data = {"title": "Hello world", "content": "Some content", **fields}
    return client.post("/posts", data=data, headers=headers)


def future_local_time(minutes=60):
    # Dashboard sends a timezone-free local time (APP_TIMEZONE, default IST).
    return (datetime.utcnow() + timedelta(hours=5, minutes=30 + minutes)).strftime(
        "%Y-%m-%dT%H:%M"
    )


@pytest.fixture
def author(client):
    return make_user(client)


@pytest.fixture
def reader(client):
    return make_user(client)


# ---------------- posts & publishing ----------------

def test_publish_now_appears_in_feed(client, author):
    r = create_post(client, author, title="Published one")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "published"
    assert body["published_at"] is not None

    feed = client.get("/posts", params={"search": "Published one"}).json()
    assert [p["id"] for p in feed["posts"]] == [body["id"]]


def test_draft_is_private(client, author, reader):
    r = create_post(client, author, title="Secret draft", publish_option="2")
    assert r.status_code == 201, r.text
    post_id = r.json()["id"]
    assert r.json()["status"] == "draft"

    assert client.get("/posts", params={"search": "Secret draft"}).json()["total"] == 0
    assert client.get(f"/posts/{post_id}").status_code == 404
    assert client.get(f"/posts/{post_id}", headers=reader).status_code == 404
    assert client.get(f"/posts/{post_id}", headers=author).status_code == 200
    assert client.post(f"/posts/{post_id}/like", headers=reader).status_code == 404

    mine = client.get("/posts/mine", params={"status": "draft"}, headers=author).json()
    assert [p["id"] for p in mine] == [post_id]


def test_schedule_requires_future_time(client, author):
    r = create_post(client, author, publish_option="3")
    assert r.status_code == 400
    r = create_post(client, author, publish_option="3", scheduled_at="2020-01-01T10:00")
    assert r.status_code == 400


def test_scheduled_post_is_published_by_job(client, author):
    r = create_post(
        client, author, title="Later post", publish_option="3",
        scheduled_at=future_local_time(30),
    )
    assert r.status_code == 201, r.text
    post = r.json()
    assert post["status"] == "scheduled"
    assert client.get(f"/posts/{post['id']}").status_code == 404

    # Run the scheduler job as if the time had come.
    db = SessionLocal()
    try:
        publish_due_posts(db, now=datetime.utcnow() + timedelta(hours=1))
        assert db.get(Post, post["id"]).status == "published"
    finally:
        db.close()

    assert client.get(f"/posts/{post['id']}").json()["status"] == "published"
    notes = client.get("/notifications", headers=author).json()
    assert any(n["notification_type"] == "published" for n in notes)


def test_update_can_publish_a_draft(client, author):
    post_id = create_post(client, author, publish_option="2").json()["id"]
    r = client.put(
        f"/posts/{post_id}",
        data={"title": "Now public", "content": "x", "publish_option": "1"},
        headers=author,
    )
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "published"


def test_image_is_checked_by_content(client, author):
    ok = client.post(
        "/posts",
        data={"title": "With image", "content": "x"},
        files={"image": ("pic.png", PNG_BYTES, "image/png")},
        headers=author,
    )
    assert ok.status_code == 201, ok.text
    assert ok.json()["image"].endswith(".png")

    fake = client.post(
        "/posts",
        data={"title": "Fake image", "content": "x"},
        files={"image": ("evil.png", b"<script>alert(1)</script>", "image/png")},
        headers=author,
    )
    assert fake.status_code == 400


# ---------------- plan limits ----------------

def test_basic_plan_post_limit(client, author):
    assert create_post(client, author).status_code == 201
    assert create_post(client, author).status_code == 201
    third = create_post(client, author)
    assert third.status_code == 403
    assert "Basic" in third.json()["detail"]


def test_upgrade_raises_limit_and_notifies(client, author):
    create_post(client, author)
    create_post(client, author)
    plans = {p["name"]: p["id"] for p in client.get("/subscriptions/plans").json()}
    r = client.post(f"/subscriptions/subscribe/{plans['Premium']}", headers=author)
    assert r.status_code == 200, r.text
    assert create_post(client, author).status_code == 201

    notes = client.get("/notifications", headers=author).json()
    assert any(n["notification_type"] == "subscription" for n in notes)


# ---------------- likes, comments, notifications ----------------

def test_like_and_comment_notify_author(client, author, reader):
    post_id = create_post(client, author, title="Popular").json()["id"]

    assert client.post(f"/posts/{post_id}/like", headers=reader).status_code == 200
    r = client.post(f"/posts/{post_id}/comments", json={"text": "Nice!"}, headers=reader)
    assert r.status_code == 201, r.text

    count = client.get("/notifications/unread-count", headers=author).json()
    assert count["unread_count"] == 2

    notes = client.get("/notifications", headers=author).json()
    assert {n["notification_type"] for n in notes} == {"like", "comment"}

    r = client.patch(f"/notifications/{notes[0]['id']}/read", headers=author)
    assert r.status_code == 200 and r.json()["is_read"] is True
    assert client.get("/notifications/unread-count", headers=author).json()["unread_count"] == 1

    # Someone else cannot read or mark the author's notifications.
    assert client.patch(f"/notifications/{notes[1]['id']}/read", headers=reader).status_code == 404


def test_own_like_does_not_notify(client, author):
    post_id = create_post(client, author).json()["id"]
    client.post(f"/posts/{post_id}/like", headers=author)
    assert client.get("/notifications/unread-count", headers=author).json()["unread_count"] == 0


def test_notifications_require_login(client):
    assert client.get("/notifications").status_code in (401, 403)


# ---------------- dashboard ----------------

def test_dashboard_post_detail(client, author, reader):
    post_id = create_post(client, author, title="Detail").json()["id"]
    client.post(f"/posts/{post_id}/like", headers=reader)
    client.post(f"/posts/{post_id}/comments", json={"text": "Great"}, headers=reader)

    r = client.get(f"/user/dashboard/posts/{post_id}", headers=author)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["post"]["title"] == "Detail"
    assert len(data["likes"]) == 1 and "username" in data["likes"][0]
    assert data["comments"][0]["text"] == "Great"

    # Other users can't open someone else's dashboard post.
    assert client.get(f"/user/dashboard/posts/{post_id}", headers=reader).status_code == 404


# ---------------- AI, pages, health ----------------

def test_ai_chat_answers_and_rejects_off_topic(client, author):
    r = client.post("/ai/chat", data={"message": "How do I create a post?"}, headers=author)
    assert r.status_code == 200, r.text
    assert "post" in r.json()["answer"].lower()

    r = client.post("/ai/chat", data={"message": "What is quantum chemistry?"}, headers=author)
    assert "Blog Management System" in r.json()["answer"]


def test_ai_chat_requires_login(client):
    assert client.post("/ai/chat", data={"message": "hi"}).status_code in (401, 403)


def test_faqs_and_pages(client):
    faqs = client.get("/ai/faqs").json()["faqs"]
    assert len(faqs) > 5 and {"question", "answer"} <= faqs[0].keys()
    for path in ("/ai", "/faqs", "/dashboard"):
        r = client.get(path)
        assert r.status_code == 200 and "<html" in r.text.lower()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
