import pytest
from httpx import AsyncClient

from tests.helpers import (
    get_current_user,
    login_user,
    register_and_get_token,
    register_user,
)


@pytest.mark.asyncio
async def test_read_user_me(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "0987654321")
    response = await client.get(
        "/api/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["phone_number"] == "0987654321"
    assert "clans" in data
    assert len(data["clans"]) >= 1


@pytest.mark.asyncio
async def test_update_user(client: AsyncClient):
    token, _ = await register_and_get_token(client, "0444444444")

    user_id = (await get_current_user(client, token))["id"]

    resp = await client.patch(
        f"/api/users/{user_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": "Updated Name"},
    )
    assert resp.status_code == 200
    assert resp.json()["full_name"] == "Updated Name"


@pytest.mark.asyncio
async def test_cannot_update_other_user(client: AsyncClient):
    owner_token, clan_id = await register_and_get_token(client, "0555555555")
    await register_user(client, "0666666666", full_name="Other User")
    other_token = await login_user(client, "0666666666")
    other_user_id = (await get_current_user(client, other_token))["id"]

    add_resp = await client.post(
        f"/api/clans/{clan_id}/members-link",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"user_id": other_user_id, "role": "viewer"},
    )
    assert add_resp.status_code == 201

    resp = await client.patch(
        f"/api/users/{other_user_id}",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"full_name": "Hacked Name"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_owner_can_toggle_shared_user_status(client: AsyncClient):
    owner_token, clan_id = await register_and_get_token(client, "0777777777")
    await register_user(client, "0888888888", full_name="Shared User")
    shared_token = await login_user(client, "0888888888")
    shared_user_id = (await get_current_user(client, shared_token))["id"]

    add_resp = await client.post(
        f"/api/clans/{clan_id}/members-link",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"user_id": shared_user_id, "role": "viewer"},
    )
    assert add_resp.status_code == 201

    resp = await client.patch(
        f"/api/users/{shared_user_id}/status",
        params={"is_active": False},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False


@pytest.mark.asyncio
async def test_viewer_cannot_toggle_other_user_status(client: AsyncClient):
    owner_token, clan_id = await register_and_get_token(client, "0999999999")
    owner_user_id = (await get_current_user(client, owner_token))["id"]

    await register_user(client, "0111111111", full_name="Viewer User")
    viewer_token = await login_user(client, "0111111111")
    viewer_user_id = (await get_current_user(client, viewer_token))["id"]

    add_resp = await client.post(
        f"/api/clans/{clan_id}/members-link",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"user_id": viewer_user_id, "role": "viewer"},
    )
    assert add_resp.status_code == 201

    resp = await client.patch(
        f"/api/users/{owner_user_id}/status",
        params={"is_active": False},
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert resp.status_code == 403
