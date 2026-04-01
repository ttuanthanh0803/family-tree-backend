import pytest
from httpx import AsyncClient

async def get_auth_token(client: AsyncClient, phone_number: str = "0987654321", role: str = "admin") -> str:
    # Try login first
    response = await client.post(
        "/api/auth/login",
        data={"username": phone_number, "password": "strongPassword123!"}
    )
    if response.status_code == 401:
        # Register if not exists
        await client.post(
            "/api/auth/register",
            json={
                "phone_number": phone_number,
                "password": "strongPassword123!",
                "full_name": "Test User",
                "role": role
            }
        )
        response = await client.post(
            "/api/auth/login",
            data={"username": phone_number, "password": "strongPassword123!"}
        )
    return response.json()["access_token"]

@pytest.mark.asyncio
async def test_create_member(client: AsyncClient):
    token = await get_auth_token(client, "1111111111")
    response = await client.post(
        "/api/members",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": "Nguyen Van A",
            "gender": "male",
            "date_of_birth": "1990-01-01"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["full_name"] == "Nguyen Van A"

@pytest.mark.asyncio
async def test_read_members(client: AsyncClient):
    token = await get_auth_token(client, "2222222222")
    response = await client.get(
        "/api/members",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@pytest.mark.asyncio
async def test_update_member(client: AsyncClient):
    token = await get_auth_token(client, "3333333333")
    create_resp = await client.post(
        "/api/members",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": "To Update",
            "gender": "male"
        }
    )
    member_id = create_resp.json()["id"]

    update_resp = await client.patch(
        f"/api/members/{member_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": "Updated Member"
        }
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["full_name"] == "Updated Member"

@pytest.mark.asyncio
async def test_delete_member(client: AsyncClient):
    token = await get_auth_token(client, "4444444444")
    create_resp = await client.post(
        "/api/members",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": "To Delete",
            "gender": "male"
        }
    )
    member_id = create_resp.json()["id"]

    delete_resp = await client.delete(
        f"/api/members/{member_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert delete_resp.status_code == 204

    # Verify deleted
    get_resp = await client.get(
        f"/api/members/{member_id}",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert get_resp.status_code == 404
