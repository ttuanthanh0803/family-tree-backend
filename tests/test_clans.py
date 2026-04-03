import pytest
from httpx import AsyncClient

from tests.helpers import (
    get_current_user,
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
