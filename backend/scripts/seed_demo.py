"""Idempotent demo/interview seed for ALBUS.

Creates (or resets to a known state) a fully set-up company, two candidates,
a question bank, an active assessment, one finished attempt with results and a
proctoring log, and one fresh attempt so the exam can be taken live.

    cd backend
    python scripts/seed_demo.py            # seed / reset demo data
    python scripts/seed_demo.py --admin    # also enable demo TOTP on the ALBUS_EMAIL admin
    python scripts/seed_demo.py --otp      # print the current 6-digit demo code

Demo-only values. Override on any shared deployment with DEMO_PASSWORD and DEMO_TOTP_SECRET.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))

import pyotp  # noqa: E402
from beanie import PydanticObjectId, init_beanie  # noqa: E402
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

from app.config import settings  # noqa: E402
from app.core.auth import hash_password  # noqa: E402
from app.models.albus import Albus  # noqa: E402
from app.models.albus_id import AlbusIdRecord  # noqa: E402
from app.models.assessment import Assessment  # noqa: E402
from app.models.company import Company  # noqa: E402
from app.models.contact import Contact  # noqa: E402
from app.models.invitation import Invitation  # noqa: E402
from app.models.login_history import LoginHistory  # noqa: E402
from app.models.otp import OTP  # noqa: E402
from app.models.question import Question, TestCase  # noqa: E402
from app.models.report import Report  # noqa: E402
from app.models.session import ExamSession  # noqa: E402
from app.models.student import Student  # noqa: E402
from app.models.submission import Submission  # noqa: E402
from app.models.user_session import UserSession  # noqa: E402
from app.utils.albus_id import issue_albus_id  # noqa: E402

MODELS = [Albus, Company, Student, Question, Assessment, ExamSession, Submission, Contact, Report,
          OTP, LoginHistory, UserSession, AlbusIdRecord, Invitation]

PASSWORD = os.getenv("DEMO_PASSWORD") or "AlbusDemo@2026"
TOTP_SECRET = os.getenv("DEMO_TOTP_SECRET") or "ALBUSDEMOINTERVIEWKEYFORDEMOS234"  # base32, demo only
COMPANY_EMAIL = "demo.company@albus-demo.dev"
COMPANY_NAME = "Albus Demo Labs"
CANDIDATES = [
    ("demo.candidate@albus-demo.dev", "Aarav Demo", "fresh"),       # exam ready to take live
    ("demo.finished@albus-demo.dev", "Meera Demo", "finished"),    # completed attempt with results
]
ASSESSMENT_TITLE = "Backend Engineer — Interview Demo"

QUESTIONS = [
    dict(type="coding", title="Sum of two numbers", difficulty="easy", points=10,
         description="Read two integers a and b on one line and print a + b.",
         sample_input="2 3", sample_output="5",
         test_cases=[TestCase(input="2 3", expected_output="5"), TestCase(input="-4 10", expected_output="6", hidden=True),
                     TestCase(input="1000000 1", expected_output="1000001", hidden=True)]),
    dict(type="coding", title="Reverse words", difficulty="medium", points=20,
         description="Read a line and print its words in reverse order, separated by single spaces.",
         sample_input="hello proctored world", sample_output="world proctored hello",
         test_cases=[TestCase(input="hello proctored world", expected_output="world proctored hello"),
                     TestCase(input="a", expected_output="a", hidden=True)]),
    dict(type="mcq", title="Binary search complexity", difficulty="easy", points=5,
         description="What is the worst-case time complexity of binary search on a sorted array?",
         options=["O(n)", "O(log n)", "O(n log n)", "O(1)"], correct_answer="O(log n)"),
]


def current_code() -> str:
    return pyotp.TOTP(TOTP_SECRET).now()


def _mfa(doc) -> None:
    doc.totp_secret = TOTP_SECRET
    doc.totp_pending_secret = None
    doc.totp_enabled = True
    doc.totp_last_counter = 0
    doc.mfa_failed_attempts = 0
    doc.mfa_locked_until = None


async def seed(admin: bool = False) -> dict:
    company = await Company.find_one(Company.email == COMPANY_EMAIL)
    if not company:
        company = Company(company_name=COMPANY_NAME, email=COMPANY_EMAIL, hashed_password="")
    company.company_name = COMPANY_NAME
    company.hashed_password = hash_password(PASSWORD)
    company.is_verified = company.is_email_verified = company.terms_accepted = True
    company.website, company.industry = "https://albus-demo.dev", "Technology"
    _mfa(company)
    await company.save()
    cid = str(company.id)

    qids = []
    for spec in QUESTIONS:
        q = await Question.find_one(Question.company_id == cid, Question.title == spec["title"])
        q = q or Question(company_id=cid, **spec)
        for k, v in spec.items():
            setattr(q, k, v)
        q.tags = ["demo"]
        await q.save()
        qids.append(str(q.id))

    a = await Assessment.find_one(Assessment.company_id == cid, Assessment.title == ASSESSMENT_TITLE)
    a = a or Assessment(company_id=cid, title=ASSESSMENT_TITLE)
    a.description = "Two coding problems and one MCQ, judged against hidden tests, with live proctoring."
    a.question_ids, a.duration_minutes, a.status = qids, 45, "active"
    a.question_types = sorted({s["type"] for s in QUESTIONS})
    await a.save()
    aid = str(a.id)

    out = {"company_id": cid, "assessment_id": aid, "candidates": []}
    for email, name, state in CANDIDATES:
        s = await Student.find_one(Student.email == email, Student.self_registered == True)  # noqa: E712
        s = s or Student(name=name, email=email, hashed_password="", self_registered=True)
        s.name, s.hashed_password = name, hash_password(PASSWORD)
        s.college, s.degree, s.branch, s.graduation_year = "Demo Institute of Technology", "B.Tech", "CSE", 2026
        s.skills, s.location = ["Python", "React", "MongoDB"], "Hyderabad, India"
        s.totp_enabled, s.totp_secret = False, None
        if aid not in s.assigned_assessments:
            s.assigned_assessments.append(aid)
        if cid not in s.linked_companies:
            s.linked_companies.append(cid)
        await s.save()
        if not s.albus_id:
            s.albus_id = await issue_albus_id(str(s.id))
            await s.save()
        sid = str(s.id)

        if not await Invitation.find_one(Invitation.student_id == sid, Invitation.assessment_id == aid):
            await Invitation(company_id=cid, company_name=COMPANY_NAME, student_id=sid, albus_id=s.albus_id,
                             assessment_id=aid, assessment_title=ASSESSMENT_TITLE).insert()

        # Reset this candidate's attempt so every run lands in the same state.
        old = await ExamSession.find(ExamSession.student_id == sid, ExamSession.assessment_id == aid).to_list()
        for o in old:
            await Submission.find(Submission.session_id == o.session_id).delete()
            await o.delete()
        if state == "finished":
            await _finished_attempt(sid, aid, cid, qids)
        out["candidates"].append({"email": email, "albus_id": s.albus_id, "state": state})

    if admin:
        email = settings.ALBUS_EMAIL.lower().strip()
        if email and len(settings.ALBUS_PASSWORD) >= 8:
            adm = await Albus.find_one(Albus.email == email) or Albus(email=email, hashed_password="")
            adm.hashed_password = hash_password(settings.ALBUS_PASSWORD)
            _mfa(adm)
            await adm.save()
            out["admin"] = email
        else:
            out["admin"] = "skipped: set ALBUS_EMAIL and ALBUS_PASSWORD (8+ chars) first"

    company.assessment_count = await Assessment.find(Assessment.company_id == cid).count()
    company.active_students = len(CANDIDATES)
    await company.save()
    return out


async def _finished_attempt(sid: str, aid: str, cid: str, qids: list[str]) -> None:
    start = datetime.now(timezone.utc) - timedelta(days=1, minutes=40)
    end = start + timedelta(minutes=31)
    sess_id = f"demo-{sid}"
    answers = {
        qids[0]: "a, b = map(int, input().split())\nprint(a + b)\n",
        qids[1]: "print(' '.join(input().split()[::-1]))\n",
        qids[2]: "O(n)",
    }
    log = [
        {"event": "tab_switch", "timestamp": (start + timedelta(minutes=7)).isoformat(), "severity": "medium", "gap_seconds": 4, "duration_seconds": 4},
        {"event": "face_away", "timestamp": (start + timedelta(minutes=18)).isoformat(), "severity": "low", "gap_seconds": 0, "duration_seconds": 6},
        {"event": "fullscreen_exit", "timestamp": (start + timedelta(minutes=24)).isoformat(), "severity": "medium", "gap_seconds": 0, "duration_seconds": 2},
    ]
    await ExamSession(session_id=sess_id, student_id=sid, assessment_id=aid, company_id=cid, status="submitted",
                      start_time=start, end_time=end, answers=answers, languages={qids[0]: "python", qids[1]: "python"},
                      proctor_log=log, violation_count=len(log)).insert()
    # Grade with the real judge so results match what a live attempt produces.
    from services.eval_engine import evaluate_submission
    questions = [await Question.get(PydanticObjectId(q)) for q in qids]
    await evaluate_submission(sess_id, answers, questions, {qids[0]: "python", qids[1]: "python"})
    sub = await Submission.find_one(Submission.session_id == sess_id)
    if sub:
        sub.submitted_at = end
        await sub.save()


async def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--admin", action="store_true", help="enable the demo TOTP secret on the ALBUS_EMAIL admin")
    ap.add_argument("--otp", action="store_true", help="print the current demo 6-digit code and exit")
    args = ap.parse_args()
    if args.otp:
        print(current_code())
        return
    client = AsyncIOMotorClient(settings.MONGO_URI, serverSelectionTimeoutMS=8000)
    await init_beanie(database=client[settings.DATABASE_NAME], document_models=MODELS)
    out = await seed(admin=args.admin)
    client.close()
    print(f"Seeded {settings.DATABASE_NAME}:")
    print(f"  Company   {COMPANY_EMAIL} / {PASSWORD}  (authenticator secret {TOTP_SECRET})")
    for c in out["candidates"]:
        print(f"  Candidate {c['email']} / {PASSWORD}  Albus ID {c['albus_id']}  [{c['state']}]")
    if "admin" in out:
        print(f"  Admin     {out['admin']}")
    print(f"  Current code: {current_code()}  (python scripts/seed_demo.py --otp)")


if __name__ == "__main__":
    asyncio.run(main())
