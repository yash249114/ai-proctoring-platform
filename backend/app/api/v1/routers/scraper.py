"""Scraper v1 router — fetch coding questions from external sites."""

from __future__ import annotations

import logging

from fastapi import APIRouter

from app.core.dependencies import CompanyAccess
from app.core.exceptions import BadRequestError
from app.schemas.scraper import FetchQuestionRequest
from services.scraper_service import scrape_question

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Scraper"])


@router.post("/scraper/fetch")
async def fetch_question(body: FetchQuestionRequest, payload: CompanyAccess):
    if not body.url:
        raise BadRequestError("URL is required")
    result = await scrape_question(body.url)
    return result
