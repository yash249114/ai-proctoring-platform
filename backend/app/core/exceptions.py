"""Exception hierarchy and error handlers for the application."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import HTTPException, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger("albus.errors")


class AppError(Exception):
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    detail: str = "Internal server error"
    code: str = "internal_error"

    def __init__(self, detail: str | None = None, code: str | None = None) -> None:
        if detail is not None:
            self.detail = detail
        if code is not None:
            self.code = code
        super().__init__(self.detail)


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"

    def __init__(self, entity: str = "Resource", identifier: str | None = None) -> None:
        detail = f"{entity} not found"
        if identifier:
            detail = f"{entity} '{identifier}' not found"
        super().__init__(detail=detail)


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    code = "conflict"


class UnauthorizedError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = "unauthorized"

    def __init__(self, detail: str = "Not authenticated") -> None:
        super().__init__(detail=detail)


class ForbiddenError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    code = "forbidden"

    def __init__(self, detail: str = "Insufficient permissions") -> None:
        super().__init__(detail=detail)


class BadRequestError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "bad_request"


class RateLimitError(AppError):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    code = "rate_limited"

    def __init__(self, detail: str = "Too many requests") -> None:
        super().__init__(detail=detail)


TooManyRequestsError = RateLimitError


def app_error_handler(request: Any, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.detail,
            }
        },
    )


def http_exception_handler(request: Any, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": "http_error",
                "message": exc.detail,
            }
        },
    )


def validation_exception_handler(request: Any, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": "validation_error",
                "message": _validation_message(exc.errors()),
                "details": jsonable_encoder(exc.errors()),
            }
        },
    )


def _validation_message(errors: list) -> str:
    if not errors:
        return "Request validation failed"
    e = errors[0]
    field = ".".join(str(p) for p in e.get("loc", ()) if p not in ("body", "query", "path"))
    msg = str(e.get("msg", "is invalid")).removeprefix("Value error, ")
    return f"{field}: {msg}" if field else msg


def invalid_id_handler(request: Any, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"error": {"code": "not_found", "message": "Resource not found (invalid id)"}},
    )


def unhandled_exception_handler(request: Any, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", getattr(request, "method", "?"), getattr(getattr(request, "url", None), "path", "?"))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": "internal_error",
                "message": "An unexpected error occurred",
            }
        },
    )
