"""Fixed demo accounts with well-known passwords. Only created when DEMO_MODE=true; never enable on a public deployment."""

import logging

from app.config import settings
from app.core.auth import hash_password, verify_password
from app.models.assessment import Assessment
from app.models.albus import Albus
from app.models.company import Company
from app.models.question import Question
from app.models.student import Student
from app.utils.albus_id import issue_albus_id

logger = logging.getLogger(__name__)

DEMO_COMPANY = ("test@company.com", "testpass@company123")
DEMO_STUDENT = ("test@student", "test@student123")
DEMO_ADMIN = ("admin@yash", "admin@yash")
DEMO_EMAILS = {DEMO_COMPANY[0], DEMO_ADMIN[0]}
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
    if not student.albus_id:
        student.albus_id = await issue_albus_id(str(student.id))
        await student.save()

    admin = await Albus.find_one(Albus.email == DEMO_ADMIN[0])
    if not admin:
        await Albus(email=DEMO_ADMIN[0], hashed_password=hash_password(DEMO_ADMIN[1])).insert()
    else:
        await _password(admin, DEMO_ADMIN[1])
    logger.info("Demo accounts ready. Student Albus ID: %s", student.albus_id)
