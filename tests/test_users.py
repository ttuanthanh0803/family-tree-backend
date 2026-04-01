import pytest
from httpx import AsyncClient

async def get_auth_token(client: AsyncClient, phone_number: str = "0987654321", role: str = "admin") -> str:
    # Register (first user is admin)
    await client.post(
        "/api/auth/register",
        json={
            "phone_number": phone_number,
            "password": "strongPassword123!",
            "full_name": "Admin User",
            "role": role
        }
    )
    # Login
    response = await client.post(
        "/api/auth/login",
        data={
            "username": phone_number,
            "password": "strongPassword123!"
        }
    )
    return response.json()["access_token"]

@pytest.mark.asyncio
async def test_read_user_me(client: AsyncClient):
    token = await get_auth_token(client, "0987654321")
    response = await client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["phone_number"] == "0987654321"

@pytest.mark.asyncio
async def test_read_users_admin(client: AsyncClient):
    token = await get_auth_token(client, "0111111111")
    response = await client.get(
        "/api/users",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_create_user_admin(client: AsyncClient):
    token = await get_auth_token(client, "0222222222")
    response = await client.post(
        "/api/users",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "phone_number": "0333333333",
            "password": "anotherPassword123!",
            "full_name": "New Member"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["phone_number"] == "0333333333"

@pytest.mark.asyncio
async def test_update_user(client: AsyncClient):
    token = await get_auth_token(client, "0444444444")
    # create user first
    create_resp = await client.post(
        "/api/users",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "phone_number": "0555555555",
            "password": "anotherPassword123!",
            "full_name": "User To Update"
        }
    )
    user_id = create_resp.json()["id"]

    # update user
    update_resp = await client.patch(
        f"/api/users/{user_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": "Updated Name"
        }
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["full_name"] == "Updated Name"
