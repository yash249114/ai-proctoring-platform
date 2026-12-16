"""Optional demo accounts, created only when DEMO_SEED_PASSWORD is set (never commit the password)."""

import logging

from app.config import settings
from app.core.auth import hash_password, verify_password
from app.models.assessment import Assessment
from app.models.company import Company
from app.models.question import Question
from app.models.student import Student
from app.utils.albus_id import issue_albus_id

logger = logging.getLogger(__name__)

DEMO_COMPANY_EMAIL = "demo.company@albus-demo.dev"
DEMO_STUDENT_EMAIL = "demo.student@albus-demo.dev"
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
    pw = settings.DEMO_SEED_PASSWORD
    if not pw:
        return
    if len(pw) < 10:
        logger.warning("DEMO_SEED_PASSWORD must be at least 10 characters — demo accounts skipped")
        return

    company = await Company.find_one(Company.email == DEMO_COMPANY_EMAIL)
    if not company:
        company = Company(company_name="Albus Demo Co", email=DEMO_COMPANY_EMAIL, hashed_password=hash_password(pw),
                          is_verified=True, is_email_verified=True, terms_accepted=True, industry="Technology")
        await company.insert()
    else:
        await _password(company, pw)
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

    student = await Student.find_one(Student.email == DEMO_STUDENT_EMAIL)
    if not student:
        student = Student(name="Demo Student", email=DEMO_STUDENT_EMAIL, hashed_password=hash_password(pw),
                          self_registered=True, college="Albus Demo University", degree="B.Tech", branch="CSE",
                          graduation_year=2027, skills=["Python", "React", "DSA"])
        await student.insert()
    else:
        await _password(student, pw)
    if not student.albus_id:
        student.albus_id = await issue_albus_id(str(student.id))
        await student.save()
    logger.info("Demo accounts ready: %s, %s (Albus ID %s)", DEMO_COMPANY_EMAIL, DEMO_STUDENT_EMAIL, student.albus_id)
