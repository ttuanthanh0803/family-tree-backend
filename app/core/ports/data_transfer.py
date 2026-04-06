from typing import Protocol
from uuid import UUID

from app.core.models.data_transfer import ExportDataset, ImportDataset


class DataTransferPort(Protocol):
    async def export_clan(self, clan_id: UUID) -> ExportDataset:
        ...

    async def import_clan(self, clan_id: UUID, dataset: ImportDataset) -> None:
        ...
