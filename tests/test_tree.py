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
async def test_get_family_tree(client: AsyncClient):
    token = await get_auth_token(client, "1111111113")
    m1 = await create_test_member(client, token, "Root Person")

    response = await client.get(f"/api/tree/{m1}", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()
    assert "members" in data
    assert "relationships" in data

@pytest.mark.asyncio
async def test_get_ancestors_tree(client: AsyncClient):
    token = await get_auth_token(client, "2222222224")
    m1 = await create_test_member(client, token, "Root Person 2")

    response = await client.get(f"/api/tree/{m1}/ancestors", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()
    assert "members" in data

@pytest.mark.asyncio
async def test_get_nuclear_network(client: AsyncClient):
    token = await get_auth_token(client, "3333333335")
    m1 = await create_test_member(client, token, "Root Person 3")

    response = await client.get(f"/api/tree/{m1}/network", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()
    assert "members" in data
