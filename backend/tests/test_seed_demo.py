"""Demo seed is idempotent and produces working logins."""

import pyotp

from scripts import seed_demo


def test_seed_is_idempotent_and_logins_work(client):
    first = client.portal.call(seed_demo.seed, True)
    second = client.portal.call(seed_demo.seed, True)
    assert first["company_id"] == second["company_id"] and first["assessment_id"] == second["assessment_id"]
    assert [c["albus_id"] for c in first["candidates"]] == [c["albus_id"] for c in second["candidates"]]

    r = client.post("/api/v1/auth/company/login", json={"email": seed_demo.COMPANY_EMAIL, "password": seed_demo.PASSWORD}).json()
    assert r["mfa_required"]
    ok = client.post("/api/v1/auth/mfa/verify", json={"mfa_token": r["mfa_token"], "code": pyotp.TOTP(seed_demo.TOTP_SECRET).now()})
    assert ok.status_code == 200, ok.text
    h = {"Authorization": f"Bearer {ok.json()['access_token']}"}
    res = client.get(f"/api/v1/company/results/{first['assessment_id']}", headers=h)
    assert res.status_code == 200

    fresh, done = first["candidates"]
    s = client.post("/api/v1/auth/student/login", json={"username": fresh["email"], "password": seed_demo.PASSWORD}).json()
    sh = {"Authorization": f"Bearer {s['access_token']}"}
    assert client.post("/api/v1/exam/start", json={"assessment_id": first["assessment_id"]}, headers=sh).status_code == 200
    d = client.post("/api/v1/auth/student/login", json={"username": done["albus_id"], "password": seed_demo.PASSWORD}).json()
    results = client.get("/api/v1/student/results", headers={"Authorization": f"Bearer {d['access_token']}"}).json()["results"]
    assert len(results) == 1
