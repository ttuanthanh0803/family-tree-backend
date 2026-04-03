import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    response = await client.post(
        "/api/auth/register",
        json={
            "phone_number": "0987654321",
            "password": "strongPassword123!",
            "full_name": "Test User",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["phone_number"] == "0987654321"
    assert "id" in data


@pytest.mark.asyncio
async def test_register_creates_clan(client: AsyncClient):
    await client.post(
        "/api/auth/register",
        json={
            "phone_number": "0123456788",
            "password": "strongPassword123!",
            "full_name": "Clan Creator",
        },
    )
    login_resp = await client.post(
        "/api/auth/login",
        data={"username": "0123456788", "password": "strongPassword123!"},
    )
    token = login_resp.json()["access_token"]

    me_resp = await client.get(
        "/api/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    me = me_resp.json()
    assert len(me["clans"]) == 1
    assert me["clans"][0]["role"] == "owner"


@pytest.mark.asyncio
async def test_login_user(client: AsyncClient):
    await client.post(
        "/api/auth/register",
        json={
            "phone_number": "0123456789",
            "password": "strongPassword123!",
            "full_name": "Test User 2",
        },
    )

    response = await client.post(
        "/api/auth/login",
        data={"username": "0123456789", "password": "strongPassword123!"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
