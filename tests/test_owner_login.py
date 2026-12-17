"""Owner email + password sign-in (used while Clerk is off): one account, no sign-up."""

import os
import tempfile

import pytest

from backend.utils.owner_login import hash_password, verify_password

OWNER = "owner@example.com"
PASSWORD = "correct horse battery"


@pytest.fixture
def app(monkeypatch):
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    monkeypatch.setenv("API_ACCESS_KEY", "test-key-owner")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:5173")
    monkeypatch.setenv("OWNER_EMAIL", OWNER)
    monkeypatch.setenv("OWNER_PASSWORD_HASH", hash_password(PASSWORD, iterations=1000))
    import backend.utils.database as database
    database._db_instance = None
    from backend.app import create_app
    application = create_app()
    application.config["TESTING"] = True
    yield application
    database._db_instance = None
    for suffix in ("", "-wal", "-shm"):
        try:
            os.unlink(path + suffix)
        except OSError:
            pass


def _login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_hash_roundtrip():
    h = hash_password("x" * 12, iterations=1000)
    assert verify_password("x" * 12, h) and not verify_password("y" * 12, h)
    assert not verify_password("anything", "garbage")


def test_owner_signs_in_as_admin_and_me_works(app):
    with app.test_client() as c:
        assert c.get("/api/auth/login/enabled").get_json() == {"enabled": True}
        res = _login(c, "Owner@Example.com ", PASSWORD)
        assert res.status_code == 200, res.get_data(as_text=True)
        body = res.get_json()
        assert body["user"]["role"] == "admin"
        me = c.get("/api/me", headers={"Authorization": f"Bearer {body['token']}"})
        assert me.status_code == 200 and me.get_json()["id"] == body["user"]["id"]


def test_wrong_password_or_email_refused(app):
    with app.test_client() as c:
        assert _login(c, OWNER, "wrong password!").status_code == 401
        assert _login(c, "someone@else.com", PASSWORD).status_code == 401


def test_repeat_sign_in_reuses_the_one_account(app):
    with app.test_client() as c:
        a = _login(c, OWNER, PASSWORD).get_json()["user"]["id"]
        b = _login(c, OWNER, PASSWORD).get_json()["user"]["id"]
    assert a == b
    from backend.models.user import User
    from backend.utils.database import get_session
    db = get_session()
    try:
        assert db.query(User).count() == 1
    finally:
        db.close()


def test_rate_limited(app):
    with app.test_client() as c:
        codes = [_login(c, OWNER, "nope nope nope").status_code for _ in range(12)]
    assert codes[-1] == 429


def test_disabled_without_settings(monkeypatch, app):
    monkeypatch.setenv("OWNER_PASSWORD_HASH", "")
    from backend.utils import config
    if hasattr(config.get_settings, "cache_clear"):
        config.get_settings.cache_clear()
    with app.test_client() as c:
        assert _login(c, OWNER, PASSWORD).status_code == 503
