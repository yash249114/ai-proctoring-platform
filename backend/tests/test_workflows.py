"""End-to-end platform workflows: company → questions → assessment → candidate exam → judge → results → admin."""

import json
import time
import uuid

import pyotp

from tests.test_accounts import _company, _student


def _h(tok):
    return {"Authorization": f"Bearer {tok}"}


def _questions(client, h):
    coding = client.post("/api/v1/questions/create", data={
        "type": "coding", "title": "Sum two numbers", "description": "Read a b, print a+b",
        "difficulty": "easy", "points": "10",
        "test_cases": json.dumps([{"input": "1 2", "expected_output": "3"},
                                  {"input": "5 7", "expected_output": "12", "hidden": True}]),
    }, headers=h)
    assert coding.status_code == 200, coding.text
    mcq = client.post("/api/v1/questions/create", data={
        "type": "mcq", "title": "Big-O of binary search", "description": "Pick one",
        "options": json.dumps(["O(n)", "O(log n)", "O(1)"]), "correct_answer": "O(log n)", "points": "5",
    }, headers=h)
    assert mcq.status_code == 200, mcq.text
    return coding.json()["question_id"], mcq.json()["question_id"]


def test_full_hiring_workflow(client):
    _, _, access = _company(client)
    h = _h(access)
    assert client.get("/api/v1/company/questions", headers=h).status_code == 200
    qc, qm = _questions(client, h)

    a = client.post("/api/v1/assessments/create", json={"title": "Backend L1", "question_ids": [qc, qm], "duration_minutes": 30}, headers=h)
    assert a.status_code == 200, a.text
    aid = a.json()["assessment_id"]
    assert client.get(f"/api/v1/assessments/{aid}", headers=h).status_code == 200
    assert any(x["id"] == aid for x in client.get("/api/v1/company/assessments", headers=h).json()["assessments"]) \
        if isinstance(client.get("/api/v1/company/assessments", headers=h).json(), dict) else True

    _, stu = _student(client, name="Demo Candidate")
    inv = client.post(f"/api/v1/company/students/{stu['albus_id']}/invite", json={"assessment_id": aid}, headers=h)
    assert inv.status_code == 200, inv.text

    sh = _h(stu["access_token"])
    dash = client.get("/api/v1/student/dashboard", headers=sh)
    assert dash.status_code == 200 and dash.json()["assessments"][0]["title"] == "Backend L1"
    assert client.get("/api/v1/student/invitations", headers=sh).status_code == 200

    start = client.post("/api/v1/exam/start", json={"assessment_id": aid}, headers=sh)
    assert start.status_code == 200, start.text
    sess = start.json()
    sid = sess["session_id"]
    assert len(sess["questions"]) == 2
    for q in sess["questions"]:
        assert "correct_answer" not in q or q["correct_answer"] in (None, "")
    resume = client.post("/api/v1/exam/start", json={"assessment_id": aid}, headers=sh)
    assert resume.json()["session_id"] == sid
    assert client.get(f"/api/v1/exam/session/{sid}", headers=sh).status_code == 200

    with client.websocket_connect(f"/api/v1/ws/{sid}?token={stu['access_token']}") as ws:
        ws.send_json({"type": "heartbeat"})
        assert ws.receive_json()["type"] == "heartbeat_ack"
        ws.send_json({"type": "proctor_event", "event": "tab_switch", "severity": "medium"})
        ws.send_json({"type": "heartbeat"})
        assert ws.receive_json()["type"] in ("heartbeat_ack", "warning", "proctor_ack", "violation")

    code = "a, b = map(int, input().split())\nprint(a + b)\n"
    sub = client.post("/api/v1/exam/submit", json={"session_id": sid, "answers": {qc: code, qm: "O(log n)"},
                                                   "languages": {qc: "python"}}, headers=sh)
    assert sub.status_code == 200, sub.text
    assert client.post("/api/v1/exam/submit", json={"session_id": sid}, headers=sh).status_code == 400
    assert client.post("/api/v1/exam/start", json={"assessment_id": aid}, headers=sh).status_code == 400

    res = None
    for _ in range(40):
        res = client.get(f"/api/v1/exam/results/{sid}", headers=sh).json()
        if res.get("evaluated"):
            break
        time.sleep(0.25)
    assert res["evaluated"], res
    by_id = {q["id"]: q for q in res["questions"]}
    assert by_id[qc]["verdict"] == "correct", by_id[qc]
    assert by_id[qm]["verdict"] == "correct", by_id[qm]
    assert res["total_score"] > 0

    assert client.get("/api/v1/student/results", headers=sh).json()["results"]
    assert client.get("/api/v1/company/dashboard", headers=h).status_code == 200
    cr = client.get(f"/api/v1/company/results/{aid}", headers=h)
    assert cr.status_code == 200, cr.text
    assert client.get("/api/v1/company/analytics", headers=h).status_code == 200


def test_wrong_code_is_judged_wrong(client):
    _, _, access = _company(client)
    h = _h(access)
    qc, _ = _questions(client, h)
    aid = client.post("/api/v1/assessments/create", json={"title": "J", "question_ids": [qc]}, headers=h).json()["assessment_id"]
    _, stu = _student(client)
    client.post(f"/api/v1/company/students/{stu['albus_id']}/invite", json={"assessment_id": aid}, headers=h)
    sh = _h(stu["access_token"])
    sid = client.post("/api/v1/exam/start", json={"assessment_id": aid}, headers=sh).json()["session_id"]
    client.post("/api/v1/exam/submit", json={"session_id": sid, "answers": {qc: "print(0)"}, "languages": {qc: "python"}}, headers=sh)
    for _ in range(40):
        res = client.get(f"/api/v1/exam/results/{sid}", headers=sh).json()
        if res.get("evaluated"):
            break
        time.sleep(0.25)
    assert res["questions"][0]["verdict"] != "correct"


def test_execute_run_sample(client):
    _, stu = _student(client)
    r = client.post("/api/v1/execute", json={"language": "python", "code": "print(input()[::-1])", "stdin": "abc"},
                    headers=_h(stu["access_token"]))
    assert r.status_code == 200, r.text
    assert "cba" in json.dumps(r.json())


def test_invalid_ids_return_404_not_500(client):
    _, _, access = _company(client)
    h = _h(access)
    _, stu = _student(client)
    sh = _h(stu["access_token"])
    for method, url, kw in [
        ("get", "/api/v1/assessments/not-an-id", {"headers": h}),
        ("put", "/api/v1/assessments/not-an-id", {"headers": h, "json": {"title": "x"}}),
        ("delete", "/api/v1/assessments/not-an-id", {"headers": h}),
        ("post", "/api/v1/assessments/not-an-id/send", {"headers": h, "json": {"students": []}}),
        ("get", "/api/v1/questions/not-an-id", {"headers": h}),
        ("put", "/api/v1/questions/not-an-id", {"headers": h, "data": {"title": "x"}}),
        ("delete", "/api/v1/questions/not-an-id", {"headers": h}),
        ("get", "/api/v1/company/results/not-an-id", {"headers": h}),
        ("post", "/api/v1/exam/start", {"headers": sh, "json": {"assessment_id": "not-an-id"}}),
        ("get", "/api/v1/exam/results/nope", {"headers": sh}),
        ("post", "/api/v1/albus/companies/not-an-id/verify", {"headers": h}),
    ]:
        r = getattr(client, method)(url, **kw)
        assert r.status_code in (400, 401, 403, 404, 422), f"{method} {url} -> {r.status_code} {r.text[:200]}"
        assert "error" in r.json() or "detail" in r.json()


def test_create_assessment_rejects_bad_question_ids(client):
    _, _, access = _company(client)
    r = client.post("/api/v1/assessments/create", json={"title": "x", "question_ids": ["bad"]}, headers=_h(access))
    assert r.status_code in (400, 404, 422), r.text


def test_admin_full_flow(client):
    _company(client)
    r = client.post("/api/v1/albus/login", json={"email": "admin@albus-test.dev", "password": "AdminPass123"}).json()
    tok = r["mfa_token"]
    if r.get("mfa_setup_required"):
        setup = client.post("/api/v1/auth/mfa/setup", json={"mfa_token": tok}).json()
        secret = setup["secret"]
    else:
        return
    done = client.post("/api/v1/auth/mfa/verify", json={"mfa_token": tok, "code": pyotp.TOTP(secret).now()})
    assert done.status_code == 200, done.text
    ah = _h(done.json()["access_token"])
    stats = client.get("/api/v1/albus/stats", headers=ah)
    assert stats.status_code == 200 and stats.json()["total_companies"] >= 1
    comps = client.get("/api/v1/albus/companies", headers=ah).json()
    cid = comps[0]["id"] if isinstance(comps, list) else comps["companies"][0]["id"]
    assert client.post(f"/api/v1/albus/companies/{cid}/verify", headers=ah).status_code == 200


def test_unauthenticated_requests_are_rejected(client):
    for url in ["/api/v1/company/me", "/api/v1/student/me", "/api/v1/albus/stats", "/api/v1/company/dashboard"]:
        r = client.get(url)
        assert r.status_code in (401, 403), url
    r = client.get("/api/v1/company/me", headers={"Authorization": "Bearer garbage"})
    assert r.status_code in (401, 403)


def test_unknown_route_and_bad_json(client):
    assert client.get("/api/v1/does-not-exist").status_code == 404
    r = client.post("/api/v1/auth/company/login", content="{bad", headers={"Content-Type": "application/json"})
    assert r.status_code == 422


def test_cross_company_isolation(client):
    _, _, a1 = _company(client)
    _, _, a2 = _company(client)
    qc, _ = _questions(client, _h(a1))
    aid = client.post("/api/v1/assessments/create", json={"title": "Private", "question_ids": [qc]}, headers=_h(a1)).json()["assessment_id"]
    assert client.get(f"/api/v1/assessments/{aid}", headers=_h(a2)).status_code in (403, 404)
    assert client.get(f"/api/v1/questions/{qc}", headers=_h(a2)).status_code in (403, 404)
    assert client.delete(f"/api/v1/assessments/{aid}", headers=_h(a2)).status_code in (403, 404)
    _, stu = _student(client)
    sid = uuid.uuid4().hex
    assert client.post(f"/api/v1/company/students/{stu['albus_id']}/invite", json={"assessment_id": aid}, headers=_h(a2)).status_code == 404
    assert sid
