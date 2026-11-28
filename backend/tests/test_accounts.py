import pytest
from fastapi.testclient import TestClient

from app import accounts, config, main


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.sqlite3")
    monkeypatch.setattr(accounts, "_initialised_for", None)


@pytest.fixture
def client():
    return TestClient(main.app)


def signup(client, identifier="0300 1234567", password="secret1", name="Ali"):
    return client.post("/api/auth/signup", json={"name": name, "identifier": identifier, "password": password})


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_signup_then_login_on_another_device_with_phone_or_email(client):
    r = signup(client)
    assert r.status_code == 200
    body = r.json()
    assert body["user"]["identifier"] == "03001234567" and len(body["recovery_code"]) == 9
    # different spelling of the same number logs in (normalised like the app)
    assert client.post("/api/auth/login", json={"identifier": "+92 300 1234567", "password": "secret1"}).status_code == 200
    signup(client, identifier="Farmer@Mail.com")
    r = client.post("/api/auth/login", json={"identifier": "farmer@mail.com", "password": "secret1"})
    assert r.status_code == 200 and r.json()["user"]["identifier"] == "farmer@mail.com"


def test_wrong_password_and_unknown_account_give_the_same_error(client):
    signup(client)
    wrong = client.post("/api/auth/login", json={"identifier": "03001234567", "password": "nope123"})
    unknown = client.post("/api/auth/login", json={"identifier": "03009999999", "password": "nope123"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json() == {"detail": {"code": "credentials"}}


@pytest.mark.parametrize("body,code", [
    ({"name": " ", "identifier": "03001234567", "password": "secret1"}, "name"),
    ({"name": "Ali", "identifier": "12", "password": "secret1"}, "identifier"),
    ({"name": "Ali", "identifier": "03001234567", "password": "123"}, "password"),
])
def test_signup_validation_codes(client, body, code):
    r = client.post("/api/auth/signup", json=body)
    assert r.status_code == 422 and r.json()["detail"]["code"] == code


def test_duplicate_signup_is_refused(client):
    signup(client)
    r = signup(client, identifier="+923001234567")
    assert r.status_code == 409 and r.json()["detail"]["code"] == "exists"


def test_passwords_are_not_stored_in_plain_text(client):
    signup(client, password="secret1")
    raw = config.DB_PATH.read_bytes()
    assert b"secret1" not in raw


def test_reset_with_recovery_code_logs_out_old_sessions(client):
    first = signup(client).json()
    bad = client.post("/api/auth/reset", json={"identifier": "03001234567", "code": "AAAA-BBBB", "password": "newpass1"})
    assert bad.status_code == 401 and bad.json()["detail"]["code"] == "recovery"
    r = client.post("/api/auth/reset", json={"identifier": "03001234567", "code": first["recovery_code"].lower(),
                                              "password": "newpass1"})
    assert r.status_code == 200 and r.json()["recovery_code"] != first["recovery_code"]
    assert client.get("/api/me", headers=auth(first["token"])).status_code == 401  # old session ended
    assert client.post("/api/auth/login", json={"identifier": "03001234567", "password": "newpass1"}).status_code == 200


def test_fields_follow_the_user_and_stay_private(client):
    a = signup(client).json()["token"]
    b = signup(client, identifier="03007654321").json()["token"]
    field = {"id": "abc123", "name": "Bara khet", "crop": "wheat", "updatedAt": "2026-11-23T08:00:00Z",
             "polygon": {"type": "Polygon", "coordinates": [[[73.0, 31.0], [73.1, 31.0], [73.1, 31.1], [73.0, 31.0]]]}}
    assert client.put("/api/fields/abc123", json=field, headers=auth(a)).status_code == 200
    assert client.get("/api/fields", headers=auth(a)).json() == [field]
    assert client.get("/api/fields", headers=auth(b)).json() == []          # another user sees nothing
    assert client.delete("/api/fields/abc123", headers=auth(b)).status_code == 204
    assert client.get("/api/fields", headers=auth(a)).json() == [field]     # ...and cannot delete it
    assert client.delete("/api/fields/abc123", headers=auth(a)).status_code == 204
    assert client.get("/api/fields", headers=auth(a)).json() == []


def test_fields_need_a_valid_session(client):
    assert client.get("/api/fields").status_code == 401
    assert client.get("/api/fields", headers=auth("made-up-token")).status_code == 401
    token = signup(client).json()["token"]
    client.post("/api/auth/logout", headers=auth(token))
    assert client.get("/api/fields", headers=auth(token)).status_code == 401


def test_field_id_must_match_and_size_is_limited(client):
    token = signup(client).json()["token"]
    assert client.put("/api/fields/x1", json={"id": "x2"}, headers=auth(token)).status_code == 422
    big = {"id": "x1", "notes": "a" * (accounts.MAX_FIELD_BYTES + 1)}
    assert client.put("/api/fields/x1", json=big, headers=auth(token)).status_code == 422


def test_login_attempts_are_rate_limited(client, monkeypatch):
    monkeypatch.setitem(config.RATE_LIMITS, "auth", (3, 60))
    codes = [client.post("/api/auth/login", json={"identifier": "03001234567", "password": "guess12"}).status_code
             for _ in range(4)]
    assert codes == [401, 401, 401, 429]
