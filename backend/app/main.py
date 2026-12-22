"""Albus 2.0 — Enterprise FastAPI entry point."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from beanie import init_beanie
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from motor.motor_asyncio import AsyncIOMotorClient

from app.utils.albus_id import backfill_albus_ids
from app.utils.demo_seed import seed_demo_accounts
from app.api.v1.routers import admin as admin_router
from app.api.v1.routers import assessment as v1_assessment_router

# ── New v1 routers ──
from app.api.v1.routers import company as v1_company_router
from app.api.v1.routers import exam as v1_exam_router
from app.api.v1.routers import execute as v1_execute_router
from app.api.v1.routers import question as v1_question_router
from app.api.v1.routers import scraper as v1_scraper_router
from app.api.v1.routers import student as v1_student_router
from app.api.v1.routers import ws as v1_ws_router
from app.api.v1.routers import insights as v1_insights_router
from app.api.v1.routers import platform as v1_platform_router

# ── Cache, scheduler ──
from app.cache.redis import RedisCache
from app.config import settings
from app.core.auth import hash_password, verify_password
from app.core.exceptions import (
    AppError,
    app_error_handler,
    unhandled_exception_handler,
)
from app.core.logging import setup_logging
from app.core.middleware import register_middleware
from app.models.albus import Albus
from app.models.assessment import Assessment
from app.models.company import Company
from app.models.contact import Contact
from app.models.login_history import LoginHistory
from app.models.otp import OTP
from app.models.question import Question
from app.models.report import Report
from app.models.session import ExamSession
from app.models.student import Student
from app.models.submission import Submission
from app.models.user_session import UserSession
from app.storage.base import LocalStorage, storage
from app.workers.tasks import start_scheduler, stop_scheduler

from app.api.v1.routers import auth_mfa as v1_auth_mfa_router
from app.api.v1.routers import chat as v1_chat_router
from app.api.v1.routers import talent as v1_talent_router
from app.models.albus_id import AlbusIdRecord
from app.models.invitation import Invitation

logger = logging.getLogger("albus")


async def sync_admin() -> None:
    email = settings.ALBUS_EMAIL.lower().strip()
    if not email or len(settings.ALBUS_PASSWORD) < 8:
        logger.warning("ALBUS_EMAIL/ALBUS_PASSWORD not set (min 8 chars) — admin sign-in disabled")
        return
    admin = await Albus.find_one(Albus.email == email)
    if not admin:
        await Albus(email=email, hashed_password=hash_password(settings.ALBUS_PASSWORD)).insert()
        logger.info("Created Albus admin %s", email)
    elif not verify_password(settings.ALBUS_PASSWORD, admin.hashed_password):
        admin.hashed_password = hash_password(settings.ALBUS_PASSWORD)
        await admin.save()
        logger.info("Updated Albus admin password from environment")
    # Remove any other (old/demo) admin accounts
    await Albus.find(Albus.email != email).delete()


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info("Starting %s v%s", settings.APP_NAME, settings.APP_VERSION)

    # ── Database ──
    logger.info("Connecting to MongoDB (%s) …", settings.MONGO_URI.split("@")[-1].split("/")[0].split("?")[0])
    client = AsyncIOMotorClient(settings.MONGO_URI)
    await init_beanie(
        database=client[settings.DATABASE_NAME],
        document_models=[
            Albus, Company, Student, Question, Assessment,
            ExamSession, Submission, Contact, Report,
            OTP, LoginHistory, UserSession, AlbusIdRecord, Invitation,
        ],
    )
    logger.info("Beanie initialised with 9 document models.")

    # ── Super admin comes only from ALBUS_EMAIL / ALBUS_PASSWORD (env is the source of truth) ──
    await sync_admin()
    await seed_demo_accounts()
    try:
        n = await backfill_albus_ids()
        if n:
            logger.info("Issued Albus IDs to %d existing students", n)
    except Exception as e:
        logger.warning("Albus ID backfill skipped: %s", e)

    # ── Redis cache warmup ──
    try:
        await RedisCache.get_client()
        logger.info("Redis cache ready")
    except Exception as e:
        logger.warning("Redis cache unavailable: %s", e)

    # ── Start background scheduler ──
    start_scheduler()

    yield

    stop_scheduler()
    await RedisCache.close()
    client.close()
    logger.info("MongoDB connection closed.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# ── CORS ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Security & timing middleware ──
register_middleware(app)

# ── Error handlers ──
app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

# ── Storage ──
logger.info("Storage backend: %s", type(storage).__name__)
if isinstance(storage, LocalStorage):
    # Question images only. Webcam snapshots live beside them and must stay private.
    images = storage.base_dir / "questions"
    images.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads/questions", StaticFiles(directory=images), name="question-images")

# ── Admin portal (no /api/v1 prefix — separate from public) ──
app.include_router(admin_router.router)

# ── New v1 routers ──
app.include_router(v1_company_router.router, prefix="/api/v1")
app.include_router(v1_student_router.router, prefix="/api/v1")
app.include_router(v1_assessment_router.router, prefix="/api/v1")
app.include_router(v1_question_router.router, prefix="/api/v1")
app.include_router(v1_exam_router.router, prefix="/api/v1")
app.include_router(v1_scraper_router.router, prefix="/api/v1")
app.include_router(v1_ws_router.router, prefix="/api/v1")
app.include_router(v1_execute_router.router, prefix="/api/v1")
app.include_router(v1_insights_router.router, prefix="/api/v1")
app.include_router(v1_platform_router.router, prefix="/api/v1")
app.include_router(v1_auth_mfa_router.router, prefix="/api/v1")
app.include_router(v1_talent_router.router, prefix="/api/v1")
app.include_router(v1_chat_router.router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "message": settings.APP_NAME,
        "status": "running",
        "version": settings.APP_VERSION,
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "version": settings.APP_VERSION}
