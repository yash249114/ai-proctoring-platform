"""Scraper request/response schemas."""

from pydantic import BaseModel


class FetchQuestionRequest(BaseModel):
    url: str
