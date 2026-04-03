import pytest
from httpx import AsyncClient

from tests.helpers import create_test_member, register_and_get_token


@pytest.mark.asyncio
async def test_get_family_tree(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "1111111113")
    m1 = await create_test_member(client, token, clan_id, "Root Person")

    response = await client.get(
        f"/api/clans/{clan_id}/tree/{m1}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "members" in data
    assert "relationships" in data


@pytest.mark.asyncio
async def test_get_ancestors_tree(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "2222222224")
    m1 = await create_test_member(client, token, clan_id, "Root Person 2")

    response = await client.get(
        f"/api/clans/{clan_id}/tree/{m1}/ancestors",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert "members" in response.json()


@pytest.mark.asyncio
async def test_get_nuclear_network(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "3333333335")
    m1 = await create_test_member(client, token, clan_id, "Root Person 3")

    response = await client.get(
        f"/api/clans/{clan_id}/tree/{m1}/network",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert "members" in response.json()


@pytest.mark.asyncio
async def test_get_ancestors_tree_validates_max_depth(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "3333333336")
    member_id = await create_test_member(client, token, clan_id, "Depth Limited Root")

    response = await client.get(
        f"/api/clans/{clan_id}/tree/{member_id}/ancestors",
        params={"max_depth": 0},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422
