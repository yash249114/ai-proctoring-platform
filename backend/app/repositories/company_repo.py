"""Company repository."""

from app.models.company import Company
from app.repositories.base import BaseRepository


class CompanyRepository(BaseRepository[Company]):
    def __init__(self) -> None:
        super().__init__(Company)

    async def find_by_email(self, email: str) -> Company | None:
        return await self.get_by_field("email", email)

    async def find_verified(self) -> list[Company]:
        return await self.find_all(is_verified=True)
