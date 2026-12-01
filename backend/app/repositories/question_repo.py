"""Question repository."""

from beanie.odm.operators.find.comparison import In
from bson import ObjectId

from app.models.question import Question
from app.repositories.base import BaseRepository


class QuestionRepository(BaseRepository[Question]):
    def __init__(self) -> None:
        super().__init__(Question)

    async def find_by_company(self, company_id: str) -> list[Question]:
        return await self.find_all(company_id=company_id)

    async def find_by_ids(self, question_ids: list[str]) -> list[Question]:
        oids = [ObjectId(qid) for qid in question_ids if qid]
        return await self.model.find(In(self.model.id, oids)).to_list()
