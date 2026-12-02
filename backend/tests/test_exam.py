"""Tests for exam session management."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

VALID_OID = "507f1f77bcf86cd799439011"
M = "app.api.v1.routers.exam"


def _assessment(company_id="c1"):
    a = MagicMock()
    a.id = VALID_OID
    a.title = "Python Basics"
    a.duration_minutes = 60
    a.question_ids = []
    a.company_id = company_id
    a.status = "active"
    return a


def _session(**kw):
    s = MagicMock()
    s.status = "active"
    s.session_id = "existing-session-id"
    s.student_id = "s1"
    s.company_id = "c1"
    s.assessment_id = VALID_OID
    s.answers = {}
    s.languages = {}
    s.end_time = None
    s.start_time = datetime.now(timezone.utc)
    s.save = AsyncMock()
    for k, v in kw.items():
        setattr(s, k, v)
    return s


def _student(assigned=(VALID_OID,)):
    st = MagicMock()
    st.assigned_assessments = list(assigned)
    return st


def _h(auth):
    return {"Authorization": auth["Authorization"]}


class TestExamSession:
    @pytest.mark.unit
    def test_start_exam_success(self, client, auth_student, mock_mongo):
        with patch(f"{M}.Assessment.get", new_callable=AsyncMock, return_value=_assessment()), \
             patch(f"{M}.Student.get", new_callable=AsyncMock, return_value=_student()), \
             patch(f"{M}.ExamSession.find_one", new_callable=AsyncMock, return_value=None), \
             patch(f"{M}.ExamSession.insert", new_callable=AsyncMock):
            resp = client.post("/api/v1/exam/start", json={"assessment_id": VALID_OID}, headers=_h(auth_student))
        assert resp.status_code == 200
        data = resp.json()
        assert data["session_id"]
        assert data["assessment_title"] == "Python Basics"
        assert data["remaining_seconds"] == 3600

    @pytest.mark.unit
    def test_start_exam_other_company_forbidden(self, client, auth_student, mock_mongo):
        with patch(f"{M}.Assessment.get", new_callable=AsyncMock, return_value=_assessment("other")), \
             patch(f"{M}.Student.get", new_callable=AsyncMock, return_value=_student(assigned=())):
            resp = client.post("/api/v1/exam/start", json={"assessment_id": VALID_OID}, headers=_h(auth_student))
        assert resp.status_code == 403

    @pytest.mark.unit
    def test_start_exam_resume_existing(self, client, auth_student, mock_mongo):
        with patch(f"{M}.Assessment.get", new_callable=AsyncMock, return_value=_assessment()), \
             patch(f"{M}.Student.get", new_callable=AsyncMock, return_value=_student()), \
             patch(f"{M}.ExamSession.find_one", new_callable=AsyncMock, return_value=_session()):
            resp = client.post("/api/v1/exam/start", json={"assessment_id": VALID_OID}, headers=_h(auth_student))
        assert resp.status_code == 200
        assert resp.json()["session_id"] == "existing-session-id"

    @pytest.mark.unit
    def test_start_exam_completed_rejected(self, client, auth_student, mock_mongo):
        with patch(f"{M}.Assessment.get", new_callable=AsyncMock, return_value=_assessment()), \
             patch(f"{M}.Student.get", new_callable=AsyncMock, return_value=_student()), \
             patch(f"{M}.ExamSession.find_one", new_callable=AsyncMock, return_value=_session(status="submitted")):
            resp = client.post("/api/v1/exam/start", json={"assessment_id": VALID_OID}, headers=_h(auth_student))
        assert resp.status_code == 400

    @pytest.mark.unit
    def test_submit_exam(self, client, auth_student, mock_mongo):
        sess = _session()
        with patch(f"{M}.ExamSession.find_one", new_callable=AsyncMock, return_value=sess), \
             patch(f"{M}.Submission.find_one", new_callable=AsyncMock, return_value=None), \
             patch(f"{M}.Assessment.get", new_callable=AsyncMock, return_value=_assessment()), \
             patch(f"{M}.evaluate_submission", new_callable=AsyncMock):
            resp = client.post("/api/v1/exam/submit", json={"session_id": "existing-session-id", "answers": {"q1": "answer"}}, headers=_h(auth_student))
        assert resp.status_code == 200
        assert "submitted" in resp.json()["message"].lower()
        assert sess.status == "submitted"
        assert sess.answers == {"q1": "answer"}

    @pytest.mark.unit
    def test_submit_other_students_session_forbidden(self, client, auth_student, mock_mongo):
        with patch(f"{M}.ExamSession.find_one", new_callable=AsyncMock, return_value=_session(student_id="someone-else")):
            resp = client.post("/api/v1/exam/submit", json={"session_id": "x", "answers": {}}, headers=_h(auth_student))
        assert resp.status_code == 403

    @pytest.mark.unit
    def test_disqualify(self, client, auth_company, mock_mongo):
        sess = _session()
        with patch(f"{M}.ExamSession.find_one", new_callable=AsyncMock, return_value=sess):
            resp = client.post("/api/v1/exam/disqualify", json={"session_id": "existing-session-id", "reason": "Cheating detected"}, headers=_h(auth_company))
        assert resp.status_code == 200
        assert "disqualified" in resp.json()["message"].lower()
        assert sess.disqualified is True

    @pytest.mark.unit
    def test_invalid_token_is_401(self, client, mock_mongo):
        resp = client.post("/api/v1/exam/start", json={"assessment_id": VALID_OID}, headers={"Authorization": "Bearer nope"})
        assert resp.status_code == 401
