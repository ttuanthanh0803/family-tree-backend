from uuid import uuid4

import pytest

from app.core.errors import ConflictError
from app.core.models.genealogy import CreateMember, CreateRelationship
from app.core.services.genealogy import create_member, create_relationship
from tests.unit.fakes import FakePasswordHasher, FakeUnitOfWork


@pytest.mark.asyncio
async def test_create_member_auto_links_user_account():
    uow = FakeUnitOfWork()
    clan_id = uuid4()

    member = await create_member(
        uow,
        FakePasswordHasher(),
        clan_id=clan_id,
        data=CreateMember(
            full_name="Nguyen Van A",
            gender="male",
            phone_number="0987654321",
        ),
    )

    created_user = next(iter(uow.users.records.values()))
    created_membership = next(iter(uow.clan_members.records.values()))

    assert member.phone_number == "0987654321"
    assert created_user.phone_number == "0987654321"
    assert created_user.must_change_password is True
    assert created_user.is_system_admin is False
    assert created_membership.user_id == created_user.id
    assert created_membership.linked_member_id == member.id
    assert uow.commit_count == 1


@pytest.mark.asyncio
async def test_create_relationship_rejects_duplicates():
    uow = FakeUnitOfWork()
    clan_id = uuid4()
    member_a = await uow.members.create(
        clan_id,
        CreateMember(full_name="Person A", gender="male"),
    )
    member_b = await uow.members.create(
        clan_id,
        CreateMember(full_name="Person B", gender="female"),
    )
    await uow.relationships.create(
        clan_id,
        CreateRelationship(
            type="marriage",
            person_a_id=member_a.id,
            person_b_id=member_b.id,
        ),
    )

    with pytest.raises(ConflictError):
        await create_relationship(
            uow,
            clan_id=clan_id,
            data=CreateRelationship(
                type="marriage",
                person_a_id=member_b.id,
                person_b_id=member_a.id,
            ),
        )
