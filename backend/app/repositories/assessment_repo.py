"""Assessment repository."""

from app.models.assessment import Assessment
from app.repositories.base import BaseRepository


class AssessmentRepository(BaseRepository[Assessment]):
    def __init__(self) -> None:
        super().__init__(Assessment)

    async def find_by_company(self, company_id: str) -> list[Assessment]:
        return await self.find_all(company_id=company_id)

    async def find_active_by_company(self, company_id: str) -> list[Assessment]:
        return await self.find_all(company_id=company_id, status="active")
