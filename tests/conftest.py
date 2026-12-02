import os
import tempfile
from pathlib import Path

# Configure the app for testing *before* it is imported.
_tmp = Path(tempfile.mkdtemp(prefix="blog_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["JWT_SECRET_KEY"] = "test-only-jwt-secret-key-with-32-chars-minimum"
os.environ["SESSION_SECRET_KEY"] = "test-only-session-secret-key"
# Keep tests fast and offline: no background scheduler, no ML model / LLM.
os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["AI_ASSISTANT_MODE"] = "faq"
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-google-id")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "test-google-secret")
os.environ.setdefault("GOOGLE_CALLBACK_URL", "http://testserver/auth/google/callback")
os.environ.setdefault("FACEBOOK_APP_ID", "test-facebook-id")
os.environ.setdefault("FACEBOOK_APP_SECRET", "test-facebook-secret")
os.environ.setdefault("FACEBOOK_CALLBACK_URL", "http://testserver/auth/facebook/callback")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


_counter = {"n": 0}


@pytest.fixture
def user_credentials():
    _counter["n"] += 1
    n = _counter["n"]
    return {
        "username": f"tester{n}",
        "email": f"tester{n}@example.com",
        "password": "Secret123",
    }


@pytest.fixture
def auth_headers(client, user_credentials):
    r = client.post("/auth/register", json=user_credentials)
    assert r.status_code == 201, r.text
    r = client.post(
        "/auth/login",
        data={
            "username": user_credentials["username"],
            "password": user_credentials["password"],
        },
    )
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
