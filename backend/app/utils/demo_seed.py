"""Fixed demo accounts with well-known passwords, and nothing else: no example people, exams or results.

Only created when DEMO_MODE=true; never enable on a public deployment."""

import logging

from app.config import settings
from app.core.auth import hash_password, verify_password
from app.models.albus import Albus
from app.models.company import Company
from app.models.student import Student
from app.models.albus_id import AlbusIdRecord

logger = logging.getLogger(__name__)

DEMO_COMPANY = ("test@company.com", "testpass@company123")
DEMO_STUDENT = ("test@student", "test@student123")
DEMO_STUDENT_ALBUS_ID = "lyt6f6r0hb"  # fixed, so it survives a database reset
DEMO_ADMIN = ("admin@yash", "admin@yash")
DEMO_EMAILS = {DEMO_COMPANY[0], DEMO_ADMIN[0]}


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
    student = await Student.find_one(Student.email == DEMO_STUDENT[0])
    if not student:
        student = Student(name="Test Student", email=DEMO_STUDENT[0], hashed_password=hash_password(DEMO_STUDENT[1]),
                          self_registered=True)
        await student.insert()
    else:
        await _password(student, DEMO_STUDENT[1])
    if not student.albus_id:
        if not await AlbusIdRecord.find_one(AlbusIdRecord.albus_id == DEMO_STUDENT_ALBUS_ID):
            await AlbusIdRecord(albus_id=DEMO_STUDENT_ALBUS_ID, student_id=str(student.id)).insert()
        student.albus_id = DEMO_STUDENT_ALBUS_ID
        await student.save()

    admin = await Albus.find_one(Albus.email == DEMO_ADMIN[0])
    if not admin:
        await Albus(email=DEMO_ADMIN[0], hashed_password=hash_password(DEMO_ADMIN[1])).insert()
    else:
        await _password(admin, DEMO_ADMIN[1])
    logger.info("Demo accounts ready. Student Albus ID: %s", student.albus_id)
