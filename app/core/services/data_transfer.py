from uuid import UUID

from app.core.models.data_transfer import ExportDataset, ImportDataset
from app.core.ports.unit_of_work import UnitOfWorkPort


async def export_clan_data(uow: UnitOfWorkPort, clan_id: UUID) -> ExportDataset:
    return await uow.data_transfer.export_clan(clan_id)


async def import_clan_data(
    uow: UnitOfWorkPort, clan_id: UUID, dataset: ImportDataset
) -> None:
    await uow.data_transfer.import_clan(clan_id, dataset)
    await uow.commit()
