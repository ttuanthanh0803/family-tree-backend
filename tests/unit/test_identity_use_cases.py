from uuid import uuid4

import pytest

from app.core.errors import ConflictError, ForbiddenError
from app.core.models.identity import (
    CreateClan,
    CreateClanMembership,
    CreateUser,
    UpdateClanMembership,
)
from app.core.services import auth as auth_app
from app.core.services import clans as clan_app
from app.core.services import users as user_app
from tests.unit.fakes import FakePasswordHasher, FakeTokenService, FakeUnitOfWork


@pytest.mark.asyncio
async def test_register_user_creates_plain_user_without_clan():
    uow = FakeUnitOfWork()

    user = await auth_app.register_user(
        uow,
        FakePasswordHasher(),
        auth_app.RegisterUserInput(
            phone_number="0987654321",
            password="strongPassword123!",
            full_name="Test User",
        ),
    )

    assert user.phone_number == "0987654321"
    assert user.system_role == "user"
    assert uow.clans.records == {}
    assert uow.clan_members.records == {}
    assert uow.commit_count == 1


@pytest.mark.asyncio
async def test_require_clan_role_rejects_missing_membership():
    uow = FakeUnitOfWork()
    user = await uow.users.create(
        CreateUser(
            phone_number="0123456789",
            hashed_password="hashed::pw",
        )
    )

    with pytest.raises(ForbiddenError):
        await clan_app.require_clan_role(
            uow,
            clan_id=uuid4(),
            user_id=user.id,
            allowed_roles={"owner"},
        )


@pytest.mark.asyncio
async def test_login_user_returns_token_from_token_service():
    uow = FakeUnitOfWork()
    password_hasher = FakePasswordHasher()
    token_service = FakeTokenService()
    user = await uow.users.create(
        CreateUser(
            phone_number="0111111111",
            hashed_password=password_hasher.hash_password("secret123"),
            must_change_password=True,
        )
    )
    await uow.clan_members.create(
        CreateClanMembership(clan_id=uuid4(), user_id=user.id, role="owner")
    )

    result = await auth_app.login_user(
        uow,
        password_hasher,
        token_service,
        phone_number="0111111111",
        password="secret123",
    )

    assert result.token_type == "bearer"
    assert result.must_change_password is True
    assert token_service.decode_subject(result.access_token) == str(user.id)


@pytest.mark.asyncio
async def test_create_system_admin_rejects_second_system_admin():
    uow = FakeUnitOfWork()
    password_hasher = FakePasswordHasher()

    await auth_app.create_system_admin(
        uow,
        password_hasher,
        auth_app.CreateManagedUserInput(
            phone_number="0999999999",
            password="secret123",
            full_name="Primary Admin",
            must_change_password=False,
        ),
    )

    with pytest.raises(ConflictError):
        await auth_app.create_system_admin(
            uow,
            password_hasher,
            auth_app.CreateManagedUserInput(
                phone_number="0888888888",
                password="secret123",
                full_name="Secondary Admin",
                must_change_password=False,
            ),
        )


@pytest.mark.asyncio
async def test_transfer_clan_owner_demotes_previous_owner():
    uow = FakeUnitOfWork()
    owner = await uow.users.create(
        CreateUser(
            phone_number="0777000000",
            hashed_password="hashed::pw",
            full_name="Original Owner",
        )
    )
    candidate = await uow.users.create(
        CreateUser(
            phone_number="0777000001",
            hashed_password="hashed::pw",
            full_name="Candidate Owner",
        )
    )
    clan = await clan_app.create_clan(
        uow,
        created_by=owner.id,
        owner_user_id=owner.id,
        data=CreateClan(name="Transfer Owner Clan"),
    )
    await uow.clan_members.create(
        CreateClanMembership(clan_id=clan.id, user_id=candidate.id, role="member")
    )

    updated_clan = await clan_app.transfer_clan_owner(
        uow,
        clan_id=clan.id,
        new_owner_user_id=candidate.id,
    )

    original_owner_membership = await uow.clan_members.get_by_clan_and_user(
        clan.id, owner.id
    )
    candidate_membership = await uow.clan_members.get_by_clan_and_user(
        clan.id, candidate.id
    )

    assert updated_clan.owner is not None
    assert updated_clan.owner.id == candidate.id
    assert original_owner_membership is not None
    assert original_owner_membership.role == "editor"
    assert candidate_membership is not None
    assert candidate_membership.role == "owner"


@pytest.mark.asyncio
async def test_user_profile_includes_linked_person_id():
    uow = FakeUnitOfWork()
    user = await uow.users.create(
        CreateUser(
            phone_number="0666000001",
            hashed_password="hashed::pw",
            full_name="Profile User",
        )
    )
    clan = await uow.clans.create(
        CreateClan(name="Profile Clan", created_by=user.id)
    )
    linked_person_id = uuid4()
    await uow.clan_members.create(
        CreateClanMembership(
            clan_id=clan.id,
            user_id=user.id,
            role="owner",
            linked_person_id=linked_person_id,
        )
    )

    profile = await user_app.get_user_profile(uow, user.id)

    assert len(profile.clans) == 1
    assert profile.clans[0].linked_person_id == linked_person_id


@pytest.mark.asyncio
async def test_user_profile_linked_person_id_is_none_when_not_set():
    uow = FakeUnitOfWork()
    user = await uow.users.create(
        CreateUser(
            phone_number="0666000002",
            hashed_password="hashed::pw",
            full_name="Unlinked User",
        )
    )
    clan = await uow.clans.create(
        CreateClan(name="Unlinked Clan", created_by=user.id)
    )
    await uow.clan_members.create(
        CreateClanMembership(
            clan_id=clan.id,
            user_id=user.id,
            role="owner",
        )
    )

    profile = await user_app.get_user_profile(uow, user.id)

    assert len(profile.clans) == 1
    assert profile.clans[0].linked_person_id is None
