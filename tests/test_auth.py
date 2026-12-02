from jose import jwt

import auth


def test_register_returns_user_without_password(client, user_credentials):
    r = client.post("/auth/register", json=user_credentials)
    assert r.status_code == 201
    body = r.json()
    assert body["username"] == user_credentials["username"]
    assert "password" not in body


def test_duplicate_username_and_email_are_rejected(client, user_credentials):
    assert client.post("/auth/register", json=user_credentials).status_code == 201

    same_username = {**user_credentials, "email": "other@example.com"}
    assert client.post("/auth/register", json=same_username).status_code == 400

    same_email = {**user_credentials, "username": "someoneelse"}
    assert client.post("/auth/register", json=same_email).status_code == 400


def test_password_is_hashed_in_database(client, user_credentials):
    from database import SessionLocal
    from models import User

    client.post("/auth/register", json=user_credentials)
    with SessionLocal() as db:
        user = db.query(User).filter(User.username == user_credentials["username"]).one()
        assert user.password != user_credentials["password"]
        assert user.password.startswith("$2")


def test_login_success_returns_signed_jwt(client, user_credentials):
    client.post("/auth/register", json=user_credentials)
    r = client.post(
        "/auth/login",
        data={"username": user_credentials["username"], "password": user_credentials["password"]},
    )
    assert r.status_code == 200
    token = r.json()["access_token"]
    payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
    assert "sub" in payload and "exp" in payload


def test_wrong_password_and_unknown_user_get_same_error(client, user_credentials):
    client.post("/auth/register", json=user_credentials)
    bad_password = client.post(
        "/auth/login", data={"username": user_credentials["username"], "password": "wrong-pass"}
    )
    unknown = client.post("/auth/login", data={"username": "ghost-user", "password": "wrong-pass"})
    assert bad_password.status_code == unknown.status_code == 401
    assert bad_password.json() == unknown.json()


def test_weak_input_is_rejected_by_validation(client):
    r = client.post(
        "/auth/register",
        json={"username": "ab", "email": "not-an-email", "password": "123"},
    )
    assert r.status_code == 422


def test_protected_route_requires_valid_token(client):
    assert client.get("/posts/mine").status_code in (401, 403)
    bad = client.get("/posts/mine", headers={"Authorization": "Bearer garbage"})
    assert bad.status_code == 401


def test_token_signed_with_wrong_key_is_rejected(client):
    forged = jwt.encode({"sub": "1"}, "some-other-key", algorithm="HS256")
    r = client.get("/posts/mine", headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401


def test_authenticated_user_can_list_own_posts(client, auth_headers):
    r = client.get("/posts/mine", headers=auth_headers)
    assert r.status_code == 200
