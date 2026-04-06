from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.core.models.data_transfer import ExportDataset, ImportDataset
from app.core.services.data_transfer import export_clan_data, import_clan_data
from tests.unit.fakes import FakeUnitOfWork


@pytest.mark.asyncio
async def test_export_clan_data_returns_dataset_from_port():
    uow = FakeUnitOfWork()
    expected = ExportDataset(version=2, timestamp=datetime.now(timezone.utc))
    uow.data_transfer.export_dataset = expected

    result = await export_clan_data(uow, uuid4())

    assert result == expected


@pytest.mark.asyncio
async def test_import_clan_data_delegates_and_commits():
    uow = FakeUnitOfWork()
    clan_id = uuid4()
    dataset = ImportDataset(version=2)

    await import_clan_data(uow, clan_id, dataset)

    assert uow.data_transfer.imported_datasets == [(clan_id, dataset)]
    assert uow.commit_count == 1
