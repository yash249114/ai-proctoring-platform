"""WebSocket v1 router — authenticated, heartbeat, Redis Pub/Sub, proctoring events."""

from __future__ import annotations

import base64
import json
import logging
import os
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.cache.redis import RedisCache
from app.core.auth import decode_token, is_token_expired
from app.models.session import ExamSession
from app.storage.base import storage
from services.proctor_service import check_disqualify
from services.ws_manager import manager

logger = logging.getLogger(__name__)
router = APIRouter(tags=["WebSocket"])

WEBCAM_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
    "uploads", "webcam",
)
os.makedirs(WEBCAM_DIR, exist_ok=True)


@router.websocket("/ws/{session_id}")
async def ws_endpoint(ws: WebSocket, session_id: str, token: str = Query("")):
    if not token:
        await ws.close(code=4001, reason="Missing token")
        return
    try:
        payload = decode_token(token)
        if is_token_expired(payload) or payload.get("type") in ("mfa", "refresh"):
            await ws.close(code=4001, reason="Token expired")
            return
    except Exception:
        await ws.close(code=4001, reason="Invalid token")
        return

    owner = await ExamSession.find_one(ExamSession.session_id == session_id)
    if not owner or (payload.get("role") == "student" and owner.student_id != payload.get("student_id")) or (
        payload.get("role") == "company" and owner.company_id != payload.get("company_id")
    ):
        await ws.close(code=4003, reason="Forbidden")
        return

    await manager.connect(session_id, ws)
    logger.info("WS connected: %s (role=%s)", session_id, payload.get("role"))

    last_code_save = 0.0
    last_heartbeat = time.time()
    pubsub = None

    try:
        redis_client = None
        try:
            redis_client = await RedisCache.get_client()
            pubsub = redis_client.pubsub()
            await pubsub.subscribe(f"session:{session_id}")
        except Exception:
            pubsub = None

        while True:
            if pubsub:
                msg = await pubsub.get_message(timeout=0.1, ignore_subscribe_messages=True)
                if msg and msg["type"] == "message":
                    try:
                        data = json.loads(msg["data"])
                        await ws.send_json(data)
                    except Exception:
                        pass

            try:
                raw = await ws.receive_json()
            except WebSocketDisconnect:
                raise
            except Exception:
                raw = None

            if raw is None:
                now = time.time()
                if now - last_heartbeat > 30:
                    await ws.send_json({"type": "heartbeat", "message": "ping"})
                    last_heartbeat = now
                continue

            msg_type = raw.get("type", "")

            if msg_type == "heartbeat":
                last_heartbeat = time.time()
                await ws.send_json({"type": "heartbeat_ack"})
                continue

            session = await ExamSession.find_one(ExamSession.session_id == session_id)
            if not session or session.status != "active":
                await ws.send_json({"type": "error", "message": "Session not active"})
                continue

            if msg_type == "proctor_event":
                event = {
                    "event": raw.get("event", "unknown"),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "severity": raw.get("severity", "low"),
                    "gap_seconds": raw.get("gap_seconds", 0),
                    "duration_seconds": raw.get("duration_seconds", 0),
                }
                session.proctor_log.append(event)
                await session.save()
                await check_disqualify(session_id, raw.get("event", ""))

            elif msg_type == "code_change":
                now = time.time()
                if now - last_code_save > 5:
                    snapshot = {
                        "question_id": raw.get("question_id", ""),
                        "code": raw.get("code", ""),
                        "language": raw.get("language", "python"),
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                    session.code_snapshots.append(snapshot)
                    await session.save()
                    last_code_save = now

            elif msg_type == "answer_update":
                qid = raw.get("question_id", "")
                answer = raw.get("answer", "")
                if qid:
                    session.answers[qid] = answer
                    await session.save()

            elif msg_type == "webcam_snapshot":
                b64 = raw.get("image", "")
                if b64:
                    try:
                        img_data = base64.b64decode(b64.split(",")[-1])
                        ts = int(time.time())
                        fname = f"{session_id}_{ts}.jpg"
                        url = await storage.save(img_data, fname, subdir="webcam")
                        session.webcam_snapshots.append(url)
                        await session.save()
                    except Exception as e:
                        logger.error("Webcam save error: %s", e)

    except WebSocketDisconnect:
        logger.info("WS disconnected: %s", session_id)
    except Exception as e:
        logger.error("WS error for %s: %s", session_id, e)
    finally:
        manager.disconnect(session_id)
        if pubsub:
            try:
                await pubsub.unsubscribe(f"session:{session_id}")
            except Exception:
                pass
