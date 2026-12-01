"""AI Proctored Assessment Platform — FastAPI entry point."""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi import Request
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
import bcrypt
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from config import MONGO_URI, DATABASE_NAME
from models.albus import Albus
from models.company import Company
from models.student import Student
from models.question import Question
from models.assessment import Assessment
from models.session import ExamSession
from models.submission import Submission
from models.contact import Contact
from models.report import Report
from pydantic import BaseModel

from routers import albus_auth

from observability.telemetry import (
    configure_logging,
    setup_tracing,
    MetricsMiddleware,
    generate_latest,
    CONTENT_TYPE_LATEST,
)
from observability.sentry import setup_sentry

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.join(UPLOAD_DIR, "webcam"), exist_ok=True)


limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Connecting to MongoDB at %s …", MONGO_URI)
    client = AsyncIOMotorClient(MONGO_URI)
    await init_beanie(
        database=client[DATABASE_NAME],
        document_models=[Albus, Company, Student, Question, Assessment, ExamSession, Submission, Contact, Report],
    )
    logger.info("Beanie initialised with 9 models.")

    await Albus.delete_all()
    hashed = bcrypt.hashpw(os.getenv("ALBUS_PASSWORD", "Yash@primis20").encode('utf-8'), bcrypt.gensalt())
    admin = Albus(
        email=os.getenv("ALBUS_EMAIL", "yaswanthrajmouli@albus.ai"),
        hashed_password=hashed.decode('utf-8'),
    )
    await admin.insert()
    logger.info("Seeded Albus admin: %s", admin.email)

    yield
    client.close()
    logger.info("MongoDB connection closed.")


app = FastAPI(
    title="Albus — AI Proctored Assessment Platform",
    version="2.0.0",
    lifespan=lifespan,
)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Observability — must be added before other middleware
configure_logging()
setup_tracing(app)
setup_sentry(app)
app.add_middleware(MetricsMiddleware)

# Security — restrict CORS in production
cors_origins = os.getenv("CORS_ORIGINS", "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins.split(",") if cors_origins != "*" else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# Routers
app.include_router(albus_auth.router)


@app.get("/")
@limiter.limit("100/minute")
async def root(request: Request):
    return {"message": "Albus — AI Proctored Assessment Platform", "status": "running", "version": "2.0.0"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/metrics")
async def metrics():
    from starlette.responses import Response
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


class ContactRequest(BaseModel):
    name: str
    email: str
    company: str
    message: str

@app.post("/contact")
@limiter.limit("10/minute")
async def create_contact(req: ContactRequest, request: Request):
    contact = Contact(name=req.name, email=req.email, company=req.company, message=req.message)
    await contact.insert()
    return {"status": "success", "message": "Contact saved"}

class ReportRequest(BaseModel):
    email: str
    issue_type: str
    description: str

@app.post("/report")
@limiter.limit("10/minute")
async def create_report(req: ReportRequest, request: Request):
    report = Report(email=req.email, issue_type=req.issue_type, description=req.description)
    await report.insert()
    return {"status": "success", "message": "Report saved"}
