"""Albus ID generation — 10 chars of a-z and 0-9, always containing both a letter and a digit."""

import secrets
import string

from pymongo.errors import DuplicateKeyError

from app.models.albus_id import AlbusIdRecord

ALPHABET = string.ascii_lowercase + string.digits
LENGTH = 10


def _candidate() -> str:
    while True:
        s = "".join(secrets.choice(ALPHABET) for _ in range(LENGTH))
        if any(c.isalpha() for c in s) and any(c.isdigit() for c in s):
            return s


def is_valid(albus_id: str) -> bool:
    return (
        len(albus_id) == LENGTH
        and all(c in ALPHABET for c in albus_id)
        and any(c.isalpha() for c in albus_id)
        and any(c.isdigit() for c in albus_id)
    )


async def issue_albus_id(student_id: str) -> str:
    """Reserve a never-before-used ID. The unique index on the registry makes this race-safe."""
    for _ in range(20):
        candidate = _candidate()
        if await AlbusIdRecord.find_one(AlbusIdRecord.albus_id == candidate):
            continue
        try:
            await AlbusIdRecord(albus_id=candidate, student_id=student_id).insert()
            return candidate
        except DuplicateKeyError:
            continue
    raise RuntimeError("Could not allocate a unique Albus ID")


async def reserve_albus_id(student_id: str, wanted: str) -> str:
    """Reserve a specific ID (used for fixed demo accounts). Returns the ID the student ends up with."""
    rec = await AlbusIdRecord.find_one(AlbusIdRecord.albus_id == wanted)
    if rec and rec.student_id == student_id:
        return wanted
    if rec or not is_valid(wanted):
        return await issue_albus_id(student_id)
    try:
        await AlbusIdRecord(albus_id=wanted, student_id=student_id).insert()
        return wanted
    except DuplicateKeyError:
        return await issue_albus_id(student_id)


async def backfill_albus_ids() -> int:
    """Give an ID to every student created before IDs existed, so companies can find them."""
    from app.models.student import Student

    n = 0
    async for s in Student.find({"$or": [{"albus_id": None}, {"albus_id": {"$exists": False}}]}):
        s.albus_id = await issue_albus_id(str(s.id))
        await s.save()
        n += 1
    return n
