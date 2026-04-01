import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    response = await client.post(
        "/api/auth/register",
        json={
            "phone_number": "0987654321",
            "password": "strongPassword123!",
            "full_name": "Test User"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["phone_number"] == "0987654321"
    assert "id" in data

@pytest.mark.asyncio
async def test_login_user(client: AsyncClient):
    # First register
    await client.post(
        "/api/auth/register",
        json={
            "phone_number": "0123456789",
            "password": "strongPassword123!",
            "full_name": "Test User 2"
        }
    )
    
    # Then login
    response = await client.post(
        "/api/auth/login",
        data={
            "username": "0123456789",
            "password": "strongPassword123!"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
