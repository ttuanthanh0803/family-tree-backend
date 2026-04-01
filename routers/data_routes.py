from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from crud import data_crud

from core.deps import require_admin
from db.models.user import User

router = APIRouter(prefix="/data", tags=["Data Export/Import"])


@router.get("/export")
async def export_data(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    return await data_crud.export_data(db)


@router.post("/import")
async def import_data(
    payload: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    await data_crud.import_data(db, payload)
    return {"message": "Data imported successfully"}
