import pytest
from httpx import AsyncClient

from tests.helpers import create_test_member, register_and_get_token


@pytest.mark.asyncio
async def test_create_member(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "1111111111")
    response = await client.post(
        f"/api/clans/{clan_id}/members",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": "Nguyen Van A", "gender": "male"},
    )
    assert response.status_code == 201
    assert response.json()["full_name"] == "Nguyen Van A"
    assert response.json()["clan_id"] == clan_id


@pytest.mark.asyncio
async def test_read_members(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "2222222222")
    response = await client.get(
        f"/api/clans/{clan_id}/members",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_read_members_validates_limit(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "2222222223")
    response = await client.get(
        f"/api/clans/{clan_id}/members",
        params={"limit": 999},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_update_member(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "3333333333")
    member_id = await create_test_member(client, token, clan_id, "To Update")

    resp = await client.patch(
        f"/api/clans/{clan_id}/members/{member_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": "Updated Member"},
    )
    assert resp.status_code == 200
    assert resp.json()["full_name"] == "Updated Member"


@pytest.mark.asyncio
async def test_delete_member(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "4444444444")
    member_id = await create_test_member(client, token, clan_id, "To Delete")

    resp = await client.delete(
        f"/api/clans/{clan_id}/members/{member_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 204

    get_resp = await client.get(
        f"/api/clans/{clan_id}/members/{member_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 404
