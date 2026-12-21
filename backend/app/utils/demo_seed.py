"""Fixed demo accounts with well-known passwords. Only created when DEMO_MODE=true; never enable on a public deployment."""

import logging
import secrets
from datetime import datetime, timedelta, timezone

from app.config import settings
from app.core.auth import hash_password, verify_password
from app.models.assessment import Assessment
from app.models.albus import Albus
from app.models.company import Company
from app.models.question import Question
from app.models.session import ExamSession
from app.models.student import Student
from app.models.submission import Submission
from app.utils.albus_id import issue_albus_id, reserve_albus_id

logger = logging.getLogger(__name__)

DEMO_COMPANY = ("test@company.com", "testpass@company123")
DEMO_STUDENT = ("test@student", "test@student123")
DEMO_ADMIN = ("admin@yash", "admin@yash")
DEMO_EMAILS = {DEMO_COMPANY[0], DEMO_ADMIN[0]}
DEMO_STUDENT_ID = "test0stud1"
DEMO_PEOPLE = [
    ("Asha Verma", "asha.verma@example.test", "ash4v3rma9", "IIT Madras", "CSE", 2026, ["Python", "DSA"]),
    ("Rohan Iyer", "rohan.iyer@example.test", "roh4n1yer7", "NIT Trichy", "ECE", 2026, ["C++", "Embedded"]),
    ("Meera Nair", "meera.nair@example.test", "mee9a2nair", "VIT Vellore", "IT", 2027, ["Java", "SQL"]),
    ("Karthik S", "karthik.s@example.test", "kar7hik5s2", "Anna University", "CSE", 2027, ["React", "Node"]),
]
DEMO_EXAMS = ["TCS Ninja", "TCS Digital", "Prime", "Hackathon"]
DEMO_QUESTIONS = [
    ("Time complexity of binary search", ["O(n)", "O(log n)", "O(n log n)", "O(1)"], "O(log n)"),
    ("Which structure is LIFO?", ["Queue", "Stack", "Heap", "Graph"], "Stack"),
    ("HTTP status for 'Not Found'", ["200", "301", "404", "500"], "404"),
]


async def _password(doc, pw: str) -> None:
    if not verify_password(pw, doc.hashed_password):
        doc.hashed_password = hash_password(pw)
        await doc.save()


# (student email, score %, tab/face violations, minutes taken) for the first demo exam
DEMO_RESULTS = [
    ("asha.verma@example.test", 100, 0, 11),
    ("rohan.iyer@example.test", 67, 2, 18),
    ("meera.nair@example.test", 67, 0, 14),
]


async def _seed_results(cid: str) -> None:
    exam = await Assessment.find_one(Assessment.company_id == cid)
    if not exam or await Submission.find_one(Submission.company_id == cid):
        return
    qids = list(exam.question_ids)
    now = datetime.now(timezone.utc)
    for i, (email, pct, viol, mins) in enumerate(DEMO_RESULTS):
        st = await Student.find_one(Student.email == email)
        if not st:
            continue
        right = round(len(qids) * pct / 100)
        sid = f"demo-{st.albus_id}"
        end = now - timedelta(days=i + 1)
        log = [{"type": "tab_switch", "timestamp": (end - timedelta(minutes=5)).isoformat(), "severity": "warning"} for _ in range(viol)]
        await ExamSession(session_id=sid, student_id=str(st.id), assessment_id=str(exam.id), company_id=cid, status="submitted",
                          start_time=end - timedelta(minutes=mins), end_time=end, violation_count=viol, proctor_log=log).insert()
        scores = {q: {"score": 1 if j < right else 0, "max_score": 1, "verdict": "correct" if j < right else "wrong"} for j, q in enumerate(qids)}
        await Submission(session_id=sid, student_id=str(st.id), assessment_id=str(exam.id), company_id=cid, submitted_at=end,
                         total_score=float(pct), per_question_scores=scores, time_taken_minutes=mins,
                         proctoring_summary={"total_violations": viol, "tab_switches": viol}).insert()


async def seed_demo_accounts() -> None:
    if not settings.DEMO_MODE:
        return
    logger.warning("DEMO_MODE is on: fixed demo accounts exist, with MFA skipped for the company and admin. Do not use in production.")

    company = await Company.find_one(Company.email == DEMO_COMPANY[0])
    if not company:
        company = Company(company_name="Demo Company", email=DEMO_COMPANY[0], hashed_password=hash_password(DEMO_COMPANY[1]),
                          is_verified=True, is_email_verified=True, terms_accepted=True, industry="Technology")
        await company.insert()
    else:
        await _password(company, DEMO_COMPANY[1])
    cid = str(company.id)

    if not await Assessment.find_one(Assessment.company_id == cid):
        qids = []
        for title, options, answer in DEMO_QUESTIONS:
            q = Question(company_id=cid, type="mcq", title=title, description=title, options=options, correct_answer=answer, difficulty="easy")
            await q.insert()
            qids.append(str(q.id))
        for name in DEMO_EXAMS:
            await Assessment(company_id=cid, title=f"{name} Exam", description=f"Demo {name} assessment",
                             question_ids=qids, duration_minutes=30, status="active", question_types=["mcq"]).insert()

    student = await Student.find_one(Student.email == DEMO_STUDENT[0])
    if not student:
        student = Student(name="Test Student", email=DEMO_STUDENT[0], hashed_password=hash_password(DEMO_STUDENT[1]),
                          self_registered=True, college="Demo University", degree="B.Tech", branch="CSE",
                          graduation_year=2027, skills=["Python", "React", "DSA"])
        await student.insert()
    else:
        await _password(student, DEMO_STUDENT[1])
    if student.albus_id != DEMO_STUDENT_ID:
        student.albus_id = await reserve_albus_id(str(student.id), DEMO_STUDENT_ID)
        await student.save()

    for name, email, aid, college, branch, year, skills in DEMO_PEOPLE:
        p = await Student.find_one(Student.email == email)
        if not p:
            p = Student(name=name, email=email, hashed_password=hash_password(secrets.token_urlsafe(12)), self_registered=True,
                        college=college, degree="B.Tech", branch=branch, graduation_year=year, skills=skills)
            await p.insert()
        if p.albus_id != aid:
            p.albus_id = await reserve_albus_id(str(p.id), aid)
            await p.save()

    await _seed_results(cid)

    admin = await Albus.find_one(Albus.email == DEMO_ADMIN[0])
    if not admin:
        await Albus(email=DEMO_ADMIN[0], hashed_password=hash_password(DEMO_ADMIN[1])).insert()
    else:
        await _password(admin, DEMO_ADMIN[1])
    logger.info("Demo accounts ready. Student Albus ID: %s", student.albus_id)
