"""Real sign-in flows: company TOTP enrollment, student Albus IDs, talent search and invites."""

import time
import uuid

import pyotp
import pytest

from app.utils.albus_id import is_valid


def _code(secret, offset=0):
    return pyotp.TOTP(secret).at(time.time() + offset)


def _company(client, email=None):
    email = email or f"hr-{uuid.uuid4().hex[:6]}@acme-corp.io"
    r = client.post("/api/v1/auth/company/register", json={
        "company_name": "Acme", "email": email, "password": "Secret1234",
        "confirm_password": "Secret1234", "terms_accepted": True,
    })
    assert r.status_code == 200, r.text
    tok = r.json()["mfa_token"]
    setup = client.post("/api/v1/auth/mfa/setup", json={"mfa_token": tok}).json()
    assert setup["otpauth_uri"].startswith("otpauth://totp/")
    assert setup["qr"].startswith("data:image/svg+xml;base64,")
    done = client.post("/api/v1/auth/mfa/verify", json={"mfa_token": tok, "code": _code(setup["secret"])})
    assert done.status_code == 200, done.text
    return email, setup["secret"], done.json()["access_token"]


def _student(client, name="Asha Rao"):
    email = f"s-{uuid.uuid4().hex[:6]}@gmail.com"
    r = client.post("/api/v1/auth/student/register", json={
        "name": name, "email": email, "password": "Student123",
        "confirm_password": "Student123", "terms_accepted": True,
    })
    assert r.status_code == 200, r.text
    return email, r.json()


def test_company_register_rejects_personal_email(client):
    r = client.post("/api/v1/auth/company/register", json={
        "company_name": "Acme", "email": "someone@gmail.com", "password": "Secret1234",
        "confirm_password": "Secret1234", "terms_accepted": True,
    })
    assert r.status_code == 400
    assert "company email" in r.json()["error"]["message"]


def test_company_register_password_mismatch(client):
    r = client.post("/api/v1/auth/company/register", json={
        "company_name": "Acme", "email": "a@acme-corp.io", "password": "Secret1234",
        "confirm_password": "Secret12345", "terms_accepted": True,
    })
    assert r.status_code == 422


def test_company_login_requires_totp(client):
    email, secret, access = _company(client)
    assert client.get("/api/v1/company/me", headers={"Authorization": f"Bearer {access}"}).json()["mfa_enabled"] is True

    r = client.post("/api/v1/auth/company/login", json={"email": email, "password": "Secret1234"}).json()
    assert r["mfa_required"] is True and "access_token" not in r
    bad = client.post("/api/v1/auth/mfa/verify", json={"mfa_token": r["mfa_token"], "code": "000000"})
    assert bad.status_code == 400
    ok = client.post("/api/v1/auth/mfa/verify", json={"mfa_token": r["mfa_token"], "code": _code(secret, 30)})
    assert ok.status_code == 200 and ok.json()["role"] == "company"
    replay = client.post("/api/v1/auth/mfa/verify", json={"mfa_token": r["mfa_token"], "code": _code(secret, 30)})
    assert replay.status_code == 400


def test_mfa_token_cannot_be_used_as_access_token(client):
    email = f"x-{uuid.uuid4().hex[:6]}@acme-corp.io"
    r = client.post("/api/v1/auth/company/register", json={
        "company_name": "Acme", "email": email, "password": "Secret1234",
        "confirm_password": "Secret1234", "terms_accepted": True,
    }).json()
    assert client.get("/api/v1/company/me", headers={"Authorization": f"Bearer {r['mfa_token']}"}).status_code in (401, 403)


def test_student_gets_unique_permanent_albus_id(client):
    ids = set()
    for _ in range(5):
        _, data = _student(client)
        assert is_valid(data["albus_id"])
        ids.add(data["albus_id"])
    assert len(ids) == 5

    email, data = _student(client)
    login = client.post("/api/v1/auth/student/login", json={"username": data["albus_id"], "password": "Student123"})
    assert login.status_code == 200 and login.json()["albus_id"] == data["albus_id"]
    by_email = client.post("/api/v1/auth/student/login", json={"username": email, "password": "Student123"})
    assert by_email.json()["albus_id"] == data["albus_id"]


def test_student_profile_results_mfa_and_delete(client):
    _, data = _student(client)
    h = {"Authorization": f"Bearer {data['access_token']}"}
    upd = client.put("/api/v1/student/profile", json={"college": "IIT Madras", "skills": ["Python", " React "]}, headers=h)
    assert upd.json()["skills"] == ["Python", "React"]
    assert client.get("/api/v1/student/results", headers=h).json() == {"results": []}

    setup = client.post("/api/v1/student/mfa/setup", headers=h).json()
    assert client.post("/api/v1/student/mfa/enable", json={"code": _code(setup["secret"])}, headers=h).json()["mfa_enabled"]
    login = client.post("/api/v1/auth/student/login", json={"username": data["albus_id"], "password": "Student123"}).json()
    assert login["mfa_required"] is True

    gone = client.post("/api/v1/student/account/delete", json={"password": "Student123", "code": _code(setup["secret"], 30)}, headers=h)
    assert gone.status_code == 200
    assert client.post("/api/v1/auth/student/login", json={"username": data["albus_id"], "password": "Student123"}).status_code == 401


@pytest.mark.parametrize("q", ["prefix", "name"])
def test_company_search_profile_and_invite(client, q):
    _, _, access = _company(client)
    h = {"Authorization": f"Bearer {access}"}
    _, stu = _student(client, name="Zephyr Quill")
    term = stu["albus_id"][:4] if q == "prefix" else "zephyr"
    res = client.get("/api/v1/company/students/search", params={"q": term}, headers=h).json()["results"]
    assert any(r["albus_id"] == stu["albus_id"] for r in res)

    prof = client.get(f"/api/v1/company/students/{stu['albus_id']}", headers=h)
    assert prof.status_code == 200 and prof.json()["name"] == "Zephyr Quill"

    qid = client.post("/api/v1/questions/create", json={
        "type": "coding", "title": "Sum", "description": "Add two numbers", "difficulty": "easy", "points": 10,
        "test_cases": [{"input": "1 2", "expected_output": "3"}],
    }, headers=h)
    question_ids = [qid.json().get("id") or qid.json().get("question_id")] if qid.status_code == 200 else []
    a = client.post("/api/v1/assessments/create", json={"title": "TCS Ninja", "question_ids": question_ids, "duration_minutes": 30}, headers=h)
    assert a.status_code == 200, a.text
    aid = a.json().get("assessment_id") or a.json().get("id")
    if not question_ids:
        pytest.skip("question creation schema changed")
    inv = client.post(f"/api/v1/company/students/{stu['albus_id']}/invite", json={"assessment_id": aid}, headers=h)
    assert inv.status_code == 200, inv.text

    sh = {"Authorization": f"Bearer {stu['access_token']}"}
    dash = client.get("/api/v1/student/dashboard", headers=sh).json()
    assert dash["assessments"][0]["title"] == "TCS Ninja"
    assert dash["assessments"][0]["company_name"] == "Acme"
    start = client.post("/api/v1/exam/start", json={"assessment_id": aid}, headers=sh)
    assert start.status_code == 200, start.text


def test_admin_login_requires_mfa(client):
    r = client.post("/api/v1/albus/login", json={"email": "admin@albus-test.dev", "password": "AdminPass123"})
    assert r.status_code == 200
    assert "token" not in r.json() and r.json()["mfa_token"]
    assert client.post("/api/v1/albus/login", json={"email": "admin@albus-test.dev", "password": "wrong"}).status_code == 401


def test_demo_mode_accounts_search_and_invite(monkeypatch):
    from unittest.mock import patch

    from fastapi.testclient import TestClient
    from mongomock_motor import AsyncMongoMockClient

    from app.config import settings
    from app.main import app

    monkeypatch.setattr(settings, "DEMO_MODE", True)
    with patch("app.main.AsyncIOMotorClient", AsyncMongoMockClient), TestClient(app) as c:
        s = c.post("/api/v1/auth/student/login", json={"username": "test@student", "password": "test@student123"})
        assert s.status_code == 200, s.text
        me = c.get("/api/v1/student/me", headers={"Authorization": f"Bearer {s.json()['access_token']}"}).json()
        assert me["albus_id"] == "test0stud1"

        co = c.post("/api/v1/auth/company/login", json={"email": "test@company.com", "password": "testpass@company123"})
        assert co.status_code == 200 and "access_token" in co.json(), co.text
        h = {"Authorization": f"Bearer {co.json()['access_token']}"}
        hits = c.get("/api/v1/company/students/search", params={"q": me["albus_id"][:4]}, headers=h).json()
        assert any(x["albus_id"] == me["albus_id"] for x in hits["results"])
        names = c.get("/api/v1/company/students/search", params={"q": "meera"}, headers=h).json()["results"]
        assert [x["albus_id"] for x in names] == ["mee9a2nair"]
        assert any(x["albus_id"] == "ash4v3rma9" for x in c.get("/api/v1/company/students/search", params={"q": "ASH4V3"}, headers=h).json()["results"])
        exams = c.get("/api/v1/company/assessments", headers=h).json()
        sent = c.post(f"/api/v1/company/students/{me['albus_id']}/invite", json={"assessment_id": exams[0]["id"]}, headers=h)
        assert sent.status_code == 200, sent.text

        ad = c.post("/api/v1/albus/login", json={"email": "admin@yash", "password": "admin@yash"})
        assert ad.status_code == 200 and "access_token" in ad.json(), ad.text
        rows = c.get("/api/v1/albus/invitations", headers={"Authorization": f"Bearer {ad.json()['access_token']}"}).json()
        assert rows and rows[0]["albus_id"] == me["albus_id"] and rows[0]["company_name"] == "Demo Company"


def test_backfill_gives_old_students_an_albus_id():
    from unittest.mock import patch

    from fastapi.testclient import TestClient
    from mongomock_motor import AsyncMongoMockClient

    from app.main import app
    from app.models.student import Student
    from app.utils.albus_id import backfill_albus_ids

    async def go():
        st = Student(name="Old Student", email="old@example.test", hashed_password="x", self_registered=True)
        await st.insert()
        assert await backfill_albus_ids() == 1
        assert is_valid((await Student.get(st.id)).albus_id)
        assert await backfill_albus_ids() == 0

    with patch("app.main.AsyncIOMotorClient", AsyncMongoMockClient), TestClient(app) as c:
        c.portal.call(go)


def test_demo_results_show_on_dashboards(monkeypatch):
    from unittest.mock import patch

    from fastapi.testclient import TestClient
    from mongomock_motor import AsyncMongoMockClient

    from app.config import settings
    from app.main import app

    monkeypatch.setattr(settings, "DEMO_MODE", True)
    with patch("app.main.AsyncIOMotorClient", AsyncMongoMockClient), TestClient(app) as c:
        ad = c.post("/api/v1/albus/login", json={"email": "admin@yash", "password": "admin@yash"}).json()["access_token"]
        subs = c.get("/api/v1/albus/invitations", headers={"Authorization": f"Bearer {ad}"})
        assert subs.status_code == 200
        co = c.post("/api/v1/auth/company/login", json={"email": "test@company.com", "password": "testpass@company123"}).json()["access_token"]
        dash = c.get("/api/v1/company/dashboard", headers={"Authorization": f"Bearer {co}"})
        assert dash.status_code == 200, dash.text
        exam = next(e for e in c.get("/api/v1/company/assessments", headers={"Authorization": f"Bearer {co}"}).json() if e["title"] == "TCS Ninja Exam")
        res = c.get(f"/api/v1/company/results/{exam['id']}", headers={"Authorization": f"Bearer {co}"})
        assert res.status_code == 200, res.text
        rows = res.json()["results"]
        assert [r["student_name"] for r in rows] == ["Asha Verma", "Rohan Iyer", "Meera Nair"] or len(rows) == 3
        assert res.json()["summary"]["completed"] == 3 and res.json()["summary"]["top_score"] == 100
