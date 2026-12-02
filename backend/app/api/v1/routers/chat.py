"""Albus AI assistant — multi-model chat over OpenRouter with token streaming."""

from __future__ import annotations

import json
import logging

import httpx
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.config import settings
from app.core.dependencies import AnyAuthenticated
from app.core.exceptions import BadRequestError

logger = logging.getLogger(__name__)
router = APIRouter(tags=["AI assistant"])

LABELS = {
    "meta-llama/llama-3.3-70b-instruct:free": ("Llama 3.3 70B", "Meta"),
    "deepseek/deepseek-chat-v3-0324:free": ("DeepSeek V3", "DeepSeek"),
    "google/gemma-3-27b-it:free": ("Gemma 3 27B", "Google"),
    "mistralai/mistral-small-3.1-24b-instruct:free": ("Mistral Small 3.1", "Mistral"),
    "qwen/qwen-2.5-72b-instruct:free": ("Qwen 2.5 72B", "Alibaba"),
}

SYSTEM = {
    "student": "You are Albus, a friendly tutor for students preparing for technical assessments. "
               "Explain concepts clearly with short examples. If the student seems to be in a live exam, "
               "do not write full solutions to assessment questions; give hints instead.",
    "company": "You are Albus, an assistant for recruiters and hiring teams. Help write assessment questions, "
               "test cases, rubrics and job descriptions, and explain candidate results. Be concise and practical.",
    "albus": "You are Albus, an assistant for the platform administrator. Be concise and precise.",
}


class Msg(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(min_length=1, max_length=12000)


class ChatBody(BaseModel):
    model: str
    messages: list[Msg] = Field(min_length=1, max_length=40)


def _models() -> list[str]:
    return [m.strip() for m in settings.CHAT_MODELS.split(",") if m.strip()]


@router.get("/ai/models")
async def models(payload: AnyAuthenticated):
    return {
        "enabled": bool(settings.OPENROUTER_API_KEY),
        "models": [{"id": m, "name": LABELS.get(m, (m.split("/")[-1], ""))[0], "provider": LABELS.get(m, ("", m.split("/")[0]))[1]} for m in _models()],
    }


@router.post("/ai/chat")
async def chat(body: ChatBody, payload: AnyAuthenticated):
    if body.model not in _models():
        raise BadRequestError("Unknown model")
    if not settings.OPENROUTER_API_KEY:
        raise BadRequestError("The AI assistant is not configured yet (OPENROUTER_API_KEY missing)")

    messages = [{"role": "system", "content": SYSTEM.get(payload.get("role"), SYSTEM["albus"])}]
    messages += [m.model_dump() for m in body.messages[-20:]]

    async def stream():
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(90, connect=10)) as client:
                async with client.stream(
                    "POST", f"{settings.OPENROUTER_BASE_URL}/chat/completions",
                    headers={"Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                             "HTTP-Referer": settings.FRONTEND_URL, "X-Title": "Albus"},
                    json={"model": body.model, "messages": messages, "stream": True},
                ) as resp:
                    if resp.status_code != 200:
                        detail = (await resp.aread()).decode(errors="ignore")[:300]
                        logger.warning("OpenRouter %s: %s", resp.status_code, detail)
                        yield f"data: {json.dumps({'error': 'This model is busy right now. Try another one.'})}\n\n"
                        return
                    async for line in resp.aiter_lines():
                        if not line.startswith("data: "):
                            continue
                        data = line[6:].strip()
                        if data == "[DONE]":
                            break
                        try:
                            delta = json.loads(data)["choices"][0]["delta"].get("content") or ""
                        except (KeyError, IndexError, ValueError):
                            continue
                        if delta:
                            yield f"data: {json.dumps({'delta': delta})}\n\n"
        except httpx.HTTPError as e:
            logger.warning("Chat stream failed: %s", e)
            yield f"data: {json.dumps({'error': 'Connection to the model failed. Try again.'})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
