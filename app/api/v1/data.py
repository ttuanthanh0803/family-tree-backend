from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, require_clan_admin, require_clan_viewer
from app.models.clan_member import ClanMember
from app.schemas.data import ImportPayload
from app.services import data as data_service

router = APIRouter(tags=["Data"])


@router.get("/export")
async def export_data(
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_viewer),
) -> JSONResponse:
    result = await data_service.export_data(db, cm.clan_id)
    return JSONResponse(content=result)


@router.post("/import")
async def import_data(
    payload: ImportPayload,
    db: AsyncSession = Depends(get_db),
    cm: ClanMember = Depends(require_clan_admin),
) -> dict:
    await data_service.import_data(db, payload, cm.clan_id)
    return {"message": "Import successful"}
