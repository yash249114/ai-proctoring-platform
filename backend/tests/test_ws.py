"""Tests for WebSocket exam session endpoints."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

_WS_MODULE = "app.api.v1.routers.ws"


def _mock_session(session_id, **overrides):
    session = MagicMock()
    session.status = "active"
    session.session_id = session_id
    session.student_id = "s1"
    session.proctor_log = []
    session.answers = {}
    session.code_snapshots = []
    session.webcam_snapshots = []
    session.violation_count = 0
    session.save = AsyncMock()
    for k, v in overrides.items():
        setattr(session, k, v)
    return session


def _extract_token(auth_student):
    return auth_student["Authorization"].split()[-1]


def _ws_patches(find_one_return):
    p1 = patch(f"{_WS_MODULE}.RedisCache.get_client", side_effect=Exception("No Redis in test"))
    p2 = patch(f"{_WS_MODULE}.ExamSession.find_one", new_callable=AsyncMock, return_value=find_one_return)
    return p1, p2


@pytest.mark.unit
def test_ws_connect_invalid_session(client, auth_student):
    """WebSocket to a session the user doesn't own is closed with 4003."""
    from starlette.websockets import WebSocketDisconnect
    token = _extract_token(auth_student)
    p1, p2 = _ws_patches(None)
    with p1, p2:
        with pytest.raises(WebSocketDisconnect) as exc:
            with client.websocket_connect(f"/api/v1/ws/nonexistent-session?token={token}") as ws:
                ws.receive_json()
        assert exc.value.code == 4003


@pytest.mark.unit
def test_ws_heartbeat(client, auth_student):
    """WebSocket heartbeat keeps connection alive."""
    mock_session = _mock_session("sess-hb")
    token = _extract_token(auth_student)
    p1, p2 = _ws_patches(mock_session)
    with p1, p2:
        with client.websocket_connect(f"/api/v1/ws/sess-hb?token={token}") as ws:
            ws.send_json({"type": "heartbeat"})
            ws.close()


@pytest.mark.unit
def test_ws_answer_update(client, auth_student):
    """WebSocket answer_update saves answer to session."""
    mock_session = _mock_session("sess-ans")
    token = _extract_token(auth_student)
    p1, p2 = _ws_patches(mock_session)
    with p1, p2:
        with client.websocket_connect(f"/api/v1/ws/sess-ans?token={token}") as ws:
            ws.send_json({
                "type": "answer_update",
                "question_id": "q1",
                "answer": "my answer",
            })
            ws.close()

    assert mock_session.answers.get("q1") == "my answer"
    mock_session.save.assert_called()


@pytest.mark.unit
def test_ws_proctor_event(client, auth_student):
    """WebSocket proctor_event triggers check_disqualify."""
    mock_session = _mock_session("sess-proctor")
    token = _extract_token(auth_student)
    p1, p2 = _ws_patches(mock_session)
    with patch(f"{_WS_MODULE}.check_disqualify", new_callable=AsyncMock) as mock_check:
        with p1, p2:
            with client.websocket_connect(f"/api/v1/ws/sess-proctor?token={token}") as ws:
                ws.send_json({
                    "type": "proctor_event",
                    "event": "tab_switch",
                    "gap_seconds": 5,
                })
                ws.close()

            mock_check.assert_called_once_with("sess-proctor", "tab_switch")
            assert len(mock_session.proctor_log) == 1
            assert mock_session.proctor_log[0]["event"] == "tab_switch"


@pytest.mark.unit
def test_ws_code_change(client, auth_student):
    """WebSocket code_change saves code snapshot."""
    mock_session = _mock_session("sess-code")
    token = _extract_token(auth_student)
    p1, p2 = _ws_patches(mock_session)
    with p1, p2:
        with client.websocket_connect(f"/api/v1/ws/sess-code?token={token}") as ws:
            ws.send_json({
                "type": "code_change",
                "question_id": "q1",
                "code": "def solve(): pass",
                "language": "python",
            })
            ws.close()

    assert len(mock_session.code_snapshots) == 1
    assert mock_session.code_snapshots[0]["code"] == "def solve(): pass"


@pytest.mark.unit
def test_ws_unknown_message(client, auth_student):
    """WebSocket unknown message type does not raise."""
    mock_session = _mock_session("sess-unknown")
    token = _extract_token(auth_student)
    p1, p2 = _ws_patches(mock_session)
    with p1, p2:
        with client.websocket_connect(f"/api/v1/ws/sess-unknown?token={token}") as ws:
            ws.send_json({"type": "some_random_event"})
            ws.close()
