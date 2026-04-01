import pytest
from httpx import AsyncClient

async def get_auth_token(client: AsyncClient, phone_number: str = "0987654321", role: str = "admin") -> str:
    response = await client.post("/api/auth/login", data={"username": phone_number, "password": "strongPassword123!"})
    if response.status_code == 401:
        await client.post("/api/auth/register", json={"phone_number": phone_number, "password": "strongPassword123!", "full_name": "Test User", "role": role})
        response = await client.post("/api/auth/login", data={"username": phone_number, "password": "strongPassword123!"})
    return response.json()["access_token"]

async def create_test_member(client: AsyncClient, token: str, name: str) -> str:
    resp = await client.post("/api/members", headers={"Authorization": f"Bearer {token}"}, json={"full_name": name, "gender": "male"})
    return resp.json()["id"]

@pytest.mark.asyncio
async def test_create_relationship(client: AsyncClient):
    token = await get_auth_token(client, "1111111112")
    m1 = await create_test_member(client, token, "Person A")
    m2 = await create_test_member(client, token, "Person B")

    response = await client.post(
        "/api/relationships",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "type": "marriage",
            "person_a_id": m1,
            "person_b_id": m2
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["type"] == "marriage"
    assert data["person_a_id"] == m1
    assert data["person_b_id"] == m2

@pytest.mark.asyncio
async def test_read_relationships(client: AsyncClient):
    token = await get_auth_token(client, "2222222223")
    response = await client.get("/api/relationships", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_update_relationship(client: AsyncClient):
    token = await get_auth_token(client, "3333333334")
    m1 = await create_test_member(client, token, "Person C")
    m2 = await create_test_member(client, token, "Person D")

    create_resp = await client.post(
        "/api/relationships",
        headers={"Authorization": f"Bearer {token}"},
        json={"type": "marriage", "person_a_id": m1, "person_b_id": m2}
    )
    rel_id = create_resp.json()["id"]

    update_resp = await client.patch(
        f"/api/relationships/{rel_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"type": "biological_child", "note": "Updated"}
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["type"] == "biological_child"
    assert update_resp.json()["note"] == "Updated"

@pytest.mark.asyncio
async def test_delete_relationship(client: AsyncClient):
    token = await get_auth_token(client, "4444444445")
    m1 = await create_test_member(client, token, "Person E")
    m2 = await create_test_member(client, token, "Person F")

    create_resp = await client.post(
        "/api/relationships",
        headers={"Authorization": f"Bearer {token}"},
        json={"type": "marriage", "person_a_id": m1, "person_b_id": m2}
    )
    rel_id = create_resp.json()["id"]

    delete_resp = await client.delete(
        f"/api/relationships/{rel_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert delete_resp.status_code == 204

    get_resp = await client.get(
        f"/api/relationships/{rel_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert get_resp.status_code == 404
