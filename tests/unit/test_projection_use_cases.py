from datetime import date
from uuid import uuid4

import pytest

from app.core.errors import NotFoundError
from app.core.models.genealogy import FamilyEventsSummary
from app.core.services.projections import get_family_events, get_family_tree
from tests.unit.fakes import FakeUnitOfWork, FrozenClock


@pytest.mark.asyncio
async def test_get_family_tree_raises_when_projection_is_missing():
    uow = FakeUnitOfWork()

    with pytest.raises(NotFoundError):
        await get_family_tree(uow, uuid4(), uuid4())


@pytest.mark.asyncio
async def test_get_family_events_uses_clock_date():
    uow = FakeUnitOfWork()
    clan_id = uuid4()
    frozen_today = date(2026, 4, 3)
    uow.genealogy_reads.events = FamilyEventsSummary()

    result = await get_family_events(uow, FrozenClock(frozen_today), clan_id)

    assert result.upcoming_birthdays == []
    assert uow.genealogy_reads.requested_dates == [frozen_today]
