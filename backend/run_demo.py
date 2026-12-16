"""Local demo server: in-memory database and fixed demo accounts. Run from backend/: python run_demo.py"""
import os
from unittest.mock import patch

os.environ.update(DEMO_MODE="true", FRONTEND_URL="http://127.0.0.1:4173")
os.environ.setdefault("JWT_SECRET", "local-demo-secret-local-demo-secret-1234")

import uvicorn
from mongomock_motor import AsyncMongoMockClient

with patch("app.main.AsyncIOMotorClient", AsyncMongoMockClient):
    from app.main import app

    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
