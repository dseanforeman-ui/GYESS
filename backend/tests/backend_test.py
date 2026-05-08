"""
GYES backend pytest suite.

Covers:
- Auth: signup / login / logout / me, cookie + bearer paths, error cases
- Users game-data: GET / PATCH / PUT, forbidden-key stripping, persistence
- Leaderboard: auth requirement, sorting by weeklyCash desc
- Indexes: users.email & users.id are unique
"""

import os
import time
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://extract-execute-12.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

ADMIN_EMAIL = "admin@gyes.app"
ADMIN_PASSWORD = "admin123"


# ---------------- Fixtures ----------------
@pytest.fixture(scope="session")
def unique_email():
    return f"player_{int(time.time())}_{uuid.uuid4().hex[:6]}@example.com"


@pytest.fixture()
def fresh_session():
    return requests.Session()


@pytest.fixture(scope="session")
def signed_up_user(unique_email):
    """Create a user once and reuse the session/cookie for the whole session."""
    s = requests.Session()
    r = s.post(f"{API}/auth/signup", json={"email": unique_email, "password": "pass1234"})
    assert r.status_code == 200, f"signup failed: {r.status_code} {r.text}"
    return {"session": s, "email": unique_email, "password": "pass1234", "user": r.json()["user"], "token": r.json()["token"]}


# ---------------- Health ----------------
class TestHealth:
    def test_root(self):
        r = requests.get(f"{API}/")
        assert r.status_code == 200
        assert r.json() == {"message": "GYES API ready"}


# ---------------- Auth: signup ----------------
class TestSignup:
    def test_signup_success_sets_cookie_and_defaults(self, fresh_session):
        email = f"signup_{uuid.uuid4().hex[:8]}@example.com"
        r = fresh_session.post(f"{API}/auth/signup", json={"email": email, "password": "pass1234"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert "token" in body and isinstance(body["token"], str) and len(body["token"]) > 20
        user = body["user"]
        # Defaults from fresh_user_data
        assert user["email"] == email
        assert user["schemaVersion"] == 4
        assert user["cash"] == 100000
        assert user["characters"] == ["chris"]
        assert user["activeCharacter"] == "chris"
        assert user["pickedFirstBusiness"] is False
        assert user["businesses"] == []
        # Sensitive fields stripped
        assert "password_hash" not in user
        assert "_id" not in user
        # Cookie present
        assert "access_token" in fresh_session.cookies.get_dict()

    def test_signup_duplicate_email_returns_400(self, signed_up_user):
        r = requests.post(
            f"{API}/auth/signup",
            json={"email": signed_up_user["email"], "password": "pass1234"},
        )
        assert r.status_code == 400
        assert "already" in r.json().get("detail", "").lower()

    def test_signup_short_password_rejected(self):
        r = requests.post(
            f"{API}/auth/signup",
            json={"email": f"short_{uuid.uuid4().hex[:6]}@example.com", "password": "abc"},
        )
        assert r.status_code == 422

    def test_signup_invalid_email_rejected(self):
        r = requests.post(f"{API}/auth/signup", json={"email": "not-an-email", "password": "pass1234"})
        assert r.status_code == 422

    def test_signup_email_lowercased(self, fresh_session):
        raw = f"MixedCase_{uuid.uuid4().hex[:6]}@Example.com"
        r = fresh_session.post(f"{API}/auth/signup", json={"email": raw, "password": "pass1234"})
        assert r.status_code == 200
        assert r.json()["user"]["email"] == raw.lower()


# ---------------- Auth: login / me / logout ----------------
class TestLogin:
    def test_login_success(self, signed_up_user):
        s = requests.Session()
        r = s.post(
            f"{API}/auth/login",
            json={"email": signed_up_user["email"], "password": signed_up_user["password"]},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["user"]["email"] == signed_up_user["email"]
        assert "access_token" in s.cookies.get_dict()

    def test_login_wrong_password(self, signed_up_user):
        r = requests.post(
            f"{API}/auth/login",
            json={"email": signed_up_user["email"], "password": "wrongpass1"},
        )
        assert r.status_code == 401

    def test_login_unknown_email(self):
        r = requests.post(
            f"{API}/auth/login",
            json={"email": f"nobody_{uuid.uuid4().hex[:6]}@example.com", "password": "pass1234"},
        )
        assert r.status_code == 401

    def test_admin_login(self):
        s = requests.Session()
        r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
        assert r.status_code == 200, r.text
        assert r.json()["user"]["email"] == ADMIN_EMAIL


class TestMeAndLogout:
    def test_me_with_cookie(self, signed_up_user):
        r = signed_up_user["session"].get(f"{API}/auth/me")
        assert r.status_code == 200
        u = r.json()
        assert u["email"] == signed_up_user["email"]
        assert "password_hash" not in u
        assert "_id" not in u

    def test_me_with_bearer_token(self, signed_up_user):
        r = requests.get(
            f"{API}/auth/me",
            headers={"Authorization": f"Bearer {signed_up_user['token']}"},
        )
        assert r.status_code == 200
        assert r.json()["email"] == signed_up_user["email"]

    def test_me_unauthenticated(self):
        r = requests.get(f"{API}/auth/me")
        assert r.status_code == 401

    def test_me_invalid_token(self):
        r = requests.get(f"{API}/auth/me", headers={"Authorization": "Bearer not.a.jwt"})
        assert r.status_code == 401

    def test_logout_clears_cookie(self, signed_up_user):
        # Use a fresh login session so we don't break the shared signed_up_user session
        s = requests.Session()
        r = s.post(
            f"{API}/auth/login",
            json={"email": signed_up_user["email"], "password": signed_up_user["password"]},
        )
        assert r.status_code == 200
        assert "access_token" in s.cookies.get_dict()
        r = s.post(f"{API}/auth/logout")
        assert r.status_code == 200
        # Cookie should be gone or expired
        assert s.cookies.get("access_token") in (None, "", '""')
        # Subsequent /auth/me on the same session should be 401
        r = s.get(f"{API}/auth/me")
        assert r.status_code == 401


# ---------------- Users game-data ----------------
class TestUsersMe:
    def test_get_users_me(self, signed_up_user):
        r = signed_up_user["session"].get(f"{API}/users/me")
        assert r.status_code == 200
        u = r.json()
        # Game-state fields present
        for k in ["cash", "characters", "businesses", "schemaVersion", "weeklyCash", "cosmetics"]:
            assert k in u
        assert "password_hash" not in u and "_id" not in u

    def test_patch_updates_and_persists(self, signed_up_user):
        s = signed_up_user["session"]
        payload = {
            "cash": 250000,
            "weeklyCash": 500,
            "businesses": [{"id": "biz1", "level": 1}],
            "pickedFirstBusiness": True,
        }
        r = s.patch(f"{API}/users/me", json=payload)
        assert r.status_code == 200
        u = r.json()
        assert u["cash"] == 250000
        assert u["weeklyCash"] == 500
        assert u["businesses"] == [{"id": "biz1", "level": 1}]
        assert u["pickedFirstBusiness"] is True
        # GET to verify persistence
        r = s.get(f"{API}/users/me")
        assert r.status_code == 200
        assert r.json()["cash"] == 250000

    def test_patch_strips_forbidden_keys(self, signed_up_user):
        s = signed_up_user["session"]
        before = s.get(f"{API}/users/me").json()
        original_email = before["email"]
        original_id = before["id"]
        original_role = before["role"]
        original_created_at = before["created_at"]

        payload = {
            "id": "hacked-id",
            "email": "hacker@example.com",
            "password_hash": "$2b$hax",
            "role": "admin",
            "created_at": "1970-01-01",
            "_id": "hax",
            # legitimate field also included to ensure update still happens
            "npcs": 7,
        }
        r = s.patch(f"{API}/users/me", json=payload)
        assert r.status_code == 200
        u = r.json()
        assert u["email"] == original_email
        assert u["id"] == original_id
        assert u["role"] == original_role
        assert u["created_at"] == original_created_at
        assert "password_hash" not in u
        assert u["npcs"] == 7

    def test_patch_unauthenticated(self):
        r = requests.patch(f"{API}/users/me", json={"cash": 1})
        assert r.status_code == 401

    def test_put_replaces_and_strips_forbidden(self, signed_up_user):
        s = signed_up_user["session"]
        before = s.get(f"{API}/users/me").json()
        original_email = before["email"]
        original_id = before["id"]

        payload = {
            "cash": 999,
            "weeklyCash": 0,
            "id": "nope",
            "email": "nope@example.com",
            "password_hash": "$2b$bad",
            "role": "admin",
            "created_at": "1970-01-01",
        }
        r = s.put(f"{API}/users/me", json=payload)
        assert r.status_code == 200
        u = r.json()
        assert u["cash"] == 999
        assert u["email"] == original_email
        assert u["id"] == original_id
        assert "password_hash" not in u

    def test_patch_non_object_body(self, signed_up_user):
        s = signed_up_user["session"]
        r = s.patch(f"{API}/users/me", data="[1,2,3]", headers={"Content-Type": "application/json"})
        assert r.status_code == 400


# ---------------- Leaderboard ----------------
class TestLeaderboard:
    def test_leaderboard_requires_auth(self):
        r = requests.get(f"{API}/leaderboard")
        assert r.status_code == 401

    def test_leaderboard_sorted_desc_by_weeklyCash(self, signed_up_user):
        s = signed_up_user["session"]
        # Make sure our user has a known weeklyCash
        s.patch(f"{API}/users/me", json={"weeklyCash": 12345})
        r = s.get(f"{API}/leaderboard")
        assert r.status_code == 200
        rows = r.json()
        assert isinstance(rows, list)
        assert len(rows) >= 1
        weekly = [row.get("weeklyCash", 0) for row in rows]
        assert weekly == sorted(weekly, reverse=True), f"not sorted desc: {weekly}"
        # Should not leak _id or password_hash
        for row in rows:
            assert "_id" not in row
            assert "password_hash" not in row


# ---------------- Mongo indexes ----------------
class TestMongoIndexes:
    def test_unique_indexes_exist(self):
        try:
            from pymongo import MongoClient
        except ImportError:
            pytest.skip("pymongo not available in test env")
        mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
        db_name = os.environ.get("DB_NAME", "test_database")
        c = MongoClient(mongo_url, serverSelectionTimeoutMS=2000)
        try:
            indexes = c[db_name].users.index_information()
        except Exception as e:
            pytest.skip(f"Cannot reach mongo from test env: {e}")
        unique_keys = []
        for _name, info in indexes.items():
            if info.get("unique"):
                # info["key"] is list of (field, direction) tuples
                fields = [f for f, _ in info["key"]]
                unique_keys.append(fields)
        assert ["email"] in unique_keys, f"email unique index missing: {indexes}"
        assert ["id"] in unique_keys, f"id unique index missing: {indexes}"
