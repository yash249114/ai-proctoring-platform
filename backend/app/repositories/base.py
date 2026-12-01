"""Base repository — abstract data access layer over Beanie."""

from __future__ import annotations

import logging
from typing import Generic, TypeVar

from beanie import Document
from bson import ObjectId
from pydantic import BaseModel

from app.utils.pagination import Page, PageParams

ModelType = TypeVar("ModelType", bound=Document)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)

logger = logging.getLogger(__name__)


class BaseRepository(Generic[ModelType]):
    def __init__(self, model: type[ModelType]) -> None:
        self.model = model

    async def get(self, id: str) -> ModelType | None:
        try:
            return await self.model.get(ObjectId(id))
        except Exception:
            return None

    async def get_by_field(self, field: str, value: str) -> ModelType | None:
        return await self.model.find_one({field: value})

    async def find(self, params: PageParams | None = None, **filters) -> Page[ModelType]:
        query = self.model.find(filters) if filters else self.model.find_all()
        total = await query.count()
        if params:
            query = query.skip(params.skip).limit(params.limit)
        items = await query.to_list()
        return Page.create(items, total, params or PageParams())

    async def find_all(self, **filters) -> list[ModelType]:
        query = self.model.find(filters) if filters else self.model.find_all()
        return await query.to_list()

    async def count(self, **filters) -> int:
        return await self.model.find(filters).count() if filters else await self.model.count()

    async def create(self, **kwargs) -> ModelType:
        instance = self.model(**kwargs)
        await instance.insert()
        return instance

    async def update(self, id: str, **kwargs) -> ModelType | None:
        instance = await self.get(id)
        if not instance:
            return None
        for key, value in kwargs.items():
            if value is not None:
                setattr(instance, key, value)
        await instance.save()
        return instance

    async def delete(self, id: str) -> bool:
        instance = await self.get(id)
        if not instance:
            return False
        await instance.delete()
        return True

    async def bulk_create(self, items: list[ModelType]) -> None:
        await self.model.insert_many(items)

    async def exists(self, **filters) -> bool:
        return await self.model.find(filters).count() > 0
