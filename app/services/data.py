from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.data import export_data as repo_export_data
from app.repositories.data import import_data as repo_import_data
from app.schemas.data import ImportPayload


async def export_data(db: AsyncSession, clan_id: UUID) -> dict:
    return await repo_export_data(db, clan_id)


async def import_data(db: AsyncSession, payload: ImportPayload, clan_id: UUID) -> None:
    await repo_import_data(db, payload, clan_id)
