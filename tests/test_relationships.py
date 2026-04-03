import pytest
from httpx import AsyncClient

from tests.helpers import create_test_member, register_and_get_token


@pytest.mark.asyncio
async def test_create_relationship(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "1111111112")
    m1 = await create_test_member(client, token, clan_id, "Person A")
    m2 = await create_test_member(client, token, clan_id, "Person B")

    response = await client.post(
        f"/api/clans/{clan_id}/relationships",
        headers={"Authorization": f"Bearer {token}"},
        json={"type": "marriage", "person_a_id": m1, "person_b_id": m2},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["type"] == "marriage"
    assert data["person_a_id"] == m1
    assert data["person_b_id"] == m2


@pytest.mark.asyncio
async def test_read_relationships(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "2222222223")
    response = await client.get(
        f"/api/clans/{clan_id}/relationships",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_update_relationship(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "3333333334")
    m1 = await create_test_member(client, token, clan_id, "Person C")
    m2 = await create_test_member(client, token, clan_id, "Person D")

    create_resp = await client.post(
        f"/api/clans/{clan_id}/relationships",
        headers={"Authorization": f"Bearer {token}"},
        json={"type": "marriage", "person_a_id": m1, "person_b_id": m2},
    )
    rel_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/clans/{clan_id}/relationships/{rel_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"type": "biological_child", "note": "Updated"},
    )
    assert resp.status_code == 200
    assert resp.json()["type"] == "biological_child"
    assert resp.json()["note"] == "Updated"


@pytest.mark.asyncio
async def test_delete_relationship(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "4444444445")
    m1 = await create_test_member(client, token, clan_id, "Person E")
    m2 = await create_test_member(client, token, clan_id, "Person F")

    create_resp = await client.post(
        f"/api/clans/{clan_id}/relationships",
        headers={"Authorization": f"Bearer {token}"},
        json={"type": "marriage", "person_a_id": m1, "person_b_id": m2},
    )
    rel_id = create_resp.json()["id"]

    resp = await client.delete(
        f"/api/clans/{clan_id}/relationships/{rel_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 204
