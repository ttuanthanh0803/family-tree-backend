import pytest
from httpx import AsyncClient

from tests.helpers import (
    get_current_user,
    login_system_admin,
    login_user,
    register_and_get_token,
    register_user,
)


@pytest.mark.asyncio
async def test_cannot_add_owner_role_via_members_link(client: AsyncClient):
    owner_token, clan_id = await register_and_get_token(client, "0123000010")
    await register_user(client, "0123000011", full_name="Candidate User")
    candidate_token = await login_user(client, "0123000011")
    candidate_user_id = (await get_current_user(client, candidate_token))["id"]

    response = await client.post(
        f"/api/clans/{clan_id}/members-link",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"user_id": candidate_user_id, "role": "owner"},
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_cannot_deactivate_owner_membership(client: AsyncClient):
    owner_token, clan_id = await register_and_get_token(client, "0123000012")
    owner_user_id = (await get_current_user(client, owner_token))["id"]

    response = await client.patch(
        f"/api/clans/{clan_id}/members-link/{owner_user_id}",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"is_active": False},
    )

    assert response.status_code == 400
    assert "owner" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_system_admin_can_create_clan_for_owner(client: AsyncClient):
    owner_user = await register_user(client, "0123000013", full_name="Clan Owner")
    admin_token = await login_system_admin(client)
    admin_user = await get_current_user(client, admin_token)

    response = await client.post(
        "/api/clans",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Ho Nguyen",
            "owner_user_id": owner_user["id"],
        },
    )

    assert response.status_code == 201
    assert response.json()["created_by"] == admin_user["id"]

    owner_token = await login_user(client, "0123000013")
    owner_profile = await get_current_user(client, owner_token)
    assert owner_profile["clans"][0]["role"] == "owner"


@pytest.mark.asyncio
async def test_non_system_admin_cannot_create_clans(client: AsyncClient):
    owner_token, _ = await register_and_get_token(client, "0123000014")
    owner_user = await get_current_user(client, owner_token)

    response = await client.post(
        "/api/clans",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "name": "Forbidden Clan",
            "owner_user_id": owner_user["id"],
        },
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_system_admin_cannot_create_clan_for_inactive_owner(client: AsyncClient):
    inactive_owner = await register_user(
        client,
        "0123000015",
        full_name="Inactive Owner",
        is_active=False,
    )
    admin_token = await login_system_admin(client)

    response = await client.post(
        "/api/clans",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Inactive Owner Clan",
            "owner_user_id": inactive_owner["id"],
        },
    )

    assert response.status_code == 400
    assert "active" in response.json()["detail"].lower()
