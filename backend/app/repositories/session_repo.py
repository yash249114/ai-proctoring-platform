"""Session repository."""

from typing import Optional

from app.models.session import ExamSession
from app.repositories.base import BaseRepository


class SessionRepository(BaseRepository[ExamSession]):
    def __init__(self) -> None:
        super().__init__(ExamSession)

    async def find_by_session_id(self, session_id: str) -> Optional[ExamSession]:
        return await self.get_by_field("session_id", session_id)

    async def find_active(self, student_id: str, assessment_id: str) -> Optional[ExamSession]:
        return await self.model.find_one(
            ExamSession.student_id == student_id,
            ExamSession.assessment_id == assessment_id,
            ExamSession.status == "active",
        )

    async def count_active_by_company(self, company_id: str) -> int:
        return await self.count(company_id=company_id, status="active")
