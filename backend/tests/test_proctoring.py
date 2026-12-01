"""Tests for proctoring service."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.fixture
def mock_exam_session_cls():
    """Mock the ExamSession class so .session_id works without Beanie init."""
    with patch("services.proctor_service.ExamSession") as m:
        m.session_id = MagicMock()
        m.status = MagicMock()
        yield m


class TestProctoringService:
    """Proctoring violation detection tests."""

    @pytest.fixture
    def active_session(self):
        session = AsyncMock()
        session.status = "active"
        session.disqualified = False
        session.disqualify_reason = None
        session.end_time = None
        session.violation_count = 0
        session.save = AsyncMock()
        return session

    @pytest.mark.asyncio
    @pytest.mark.unit
    async def test_tab_switch_limit(self, active_session, mock_exam_session_cls):
        """Excessive tab switches triggers disqualification."""
        active_session.proctor_log = [
            {"event": "tab_switch", "gap_seconds": 5},
            {"event": "tab_switch", "gap_seconds": 6},
            {"event": "tab_switch", "gap_seconds": 7},
            {"event": "tab_switch", "gap_seconds": 8},
            {"event": "tab_switch", "gap_seconds": 9},
            {"event": "tab_switch", "gap_seconds": 15},
        ]
        mock_exam_session_cls.find_one = AsyncMock(return_value=active_session)

        with patch("services.proctor_service.manager.send_json") as ws_mock:
            from services.proctor_service import check_disqualify
            await check_disqualify("s1", "tab_switch")
            assert active_session.disqualified is True
            assert "tab switch" in active_session.disqualify_reason.lower()
            ws_mock.assert_called_once()

    @pytest.mark.asyncio
    @pytest.mark.unit
    async def test_phone_detection_limit(self, active_session, mock_exam_session_cls):
        """Excessive phone detections triggers disqualification."""
        active_session.proctor_log = [
            {"event": "phone_detected"},
            {"event": "phone_detected"},
            {"event": "phone_detected"},
            {"event": "phone_detected"},
        ]
        mock_exam_session_cls.find_one = AsyncMock(return_value=active_session)

        with patch("services.proctor_service.manager.send_json") as ws_mock:
            from services.proctor_service import check_disqualify
            await check_disqualify("s1", "phone_detected")
            assert active_session.disqualified is True
            assert "phone" in active_session.disqualify_reason.lower()
            ws_mock.assert_called_once()

    @pytest.mark.asyncio
    @pytest.mark.unit
    async def test_face_away_duration(self, active_session, mock_exam_session_cls):
        """Prolonged face away triggers disqualification."""
        active_session.proctor_log = [
            {"event": "face_away", "duration_seconds": 20},
        ]
        mock_exam_session_cls.find_one = AsyncMock(return_value=active_session)

        with patch("services.proctor_service.manager.send_json") as ws_mock:
            from services.proctor_service import check_disqualify
            await check_disqualify("s1", "face_away")
            assert active_session.disqualified is True
            assert "face away" in active_session.disqualify_reason.lower()
            ws_mock.assert_called_once()

    @pytest.mark.asyncio
    @pytest.mark.unit
    async def test_warning_sent_before_limit(self, active_session, mock_exam_session_cls):
        """Warning is sent before violations reach limit."""
        active_session.proctor_log = [
            {"event": "tab_switch", "gap_seconds": 5},
            {"event": "tab_switch", "gap_seconds": 5},
            {"event": "tab_switch", "gap_seconds": 5},
        ]
        mock_exam_session_cls.find_one = AsyncMock(return_value=active_session)

        with patch("services.proctor_service.manager.send_json") as ws_mock:
            from services.proctor_service import check_disqualify
            await check_disqualify("s1", "tab_switch")
            assert active_session.disqualified is False
            ws_mock.assert_called_once_with(
                "s1",
                {
                    "type": "warning",
                    "violation_count": 3,
                    "message": "Warning: Tab switch detected. 2 switches remaining before disqualification.",
                },
            )

    @pytest.mark.asyncio
    @pytest.mark.unit
    async def test_no_disqualification_under_threshold(self, active_session, mock_exam_session_cls):
        """Few violations don't trigger disqualification."""
        active_session.proctor_log = [
            {"event": "tab_switch", "gap_seconds": 5},
            {"event": "phone_detected"},
        ]
        mock_exam_session_cls.find_one = AsyncMock(return_value=active_session)

        with patch("services.proctor_service.manager.send_json"):
            from services.proctor_service import check_disqualify
            await check_disqualify("s1", "phone_detected")
            assert active_session.disqualified is False
