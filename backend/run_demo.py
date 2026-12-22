"""Local demo server with fixed demo accounts. Run from backend/: python run_demo.py

Data is kept in the local MongoDB, in its own database (albus_demo). Without MongoDB it falls back to
memory and is lost on exit. Settings such as GEMINI_API_KEY or MAIL_USERNAME go in backend/.env.
"""
import os
import secrets
import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

from dotenv import load_dotenv

load_dotenv()
os.environ["DEMO_MODE"] = "true"
os.environ.setdefault("FRONTEND_URL", "http://127.0.0.1:4173")
os.environ.setdefault("STORAGE_BACKEND", "local")

# A key of its own, so nobody who has read this file can forge a sign-in.
if not os.getenv("JWT_SECRET"):
    secret = Path(__file__).with_name(".demo_secret")
    if not secret.exists():
        secret.write_text(secrets.token_hex(32))
    os.environ["JWT_SECRET"] = secret.read_text().strip()

# Always this database and never one a .env points at: the demo adds accounts with well-known passwords.
os.environ["MONGO_URI"] = os.getenv("DEMO_MONGO_URI", "mongodb://127.0.0.1:27017")
os.environ["DATABASE_NAME"] = "albus_demo"

keep_awake = None
if os.name == "nt":
    os.environ.setdefault("EXECUTION_BACKEND", "docker")
    if shutil.which("wsl"):
        os.environ.setdefault("EXECUTION_DOCKER_CMD", "wsl -d Ubuntu --exec docker")
        # WSL stops when nothing uses it, which would make the first code run slow.
        keep_awake = subprocess.Popen(["wsl", "-d", "Ubuntu", "--exec", "sleep", "infinity"], stdin=subprocess.DEVNULL)

import pymongo
import uvicorn


def serve() -> None:
    from app.main import app

    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")


try:
    try:
        pymongo.MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=3000).admin.command("ping")
    except pymongo.errors.PyMongoError as e:
        from mongomock_motor import AsyncMongoMockClient

        print(f"MongoDB isn't reachable ({e.__class__.__name__}). Using memory: data is lost on exit.", flush=True)
        with patch("motor.motor_asyncio.AsyncIOMotorClient", AsyncMongoMockClient):
            serve()
    else:
        serve()
finally:
    if keep_awake:
        keep_awake.terminate()
