import pytest
from httpx import AsyncClient

from app.infrastructure.config import settings
from tests.helpers import login_system_admin, register_and_get_token, register_user


@pytest.mark.asyncio
async def test_login_user(client: AsyncClient):
    await register_user(client, "0123456789", full_name="Test User 2")

    response = await client.post(
        "/api/auth/login",
        data={"username": "0123456789", "password": "strongPassword123!"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert settings.AUTH_COOKIE_NAME in response.headers["set-cookie"]
    assert "HttpOnly" in response.headers["set-cookie"]


@pytest.mark.asyncio
async def test_cookie_auth_works_without_authorization_header(client: AsyncClient):
    await register_user(client, "0123456787", full_name="Cookie User")

    login_response = await client.post(
        "/api/auth/login",
        data={"username": "0123456787", "password": "strongPassword123!"},
    )
    assert login_response.status_code == 200

    me_response = await client.get("/api/users/me")
    assert me_response.status_code == 200
    assert me_response.json()["phone_number"] == "0123456787"


@pytest.mark.asyncio
async def test_logout_clears_auth_cookie(client: AsyncClient):
    await register_user(client, "0123456786", full_name="Logout User")

    login_response = await client.post(
        "/api/auth/login",
        data={"username": "0123456786", "password": "strongPassword123!"},
    )
    assert login_response.status_code == 200

    logout_response = await client.post("/api/auth/logout")
    assert logout_response.status_code == 204
    assert settings.AUTH_COOKIE_NAME in logout_response.headers["set-cookie"]

    me_response = await client.get("/api/users/me")
    assert me_response.status_code == 401


@pytest.mark.asyncio
async def test_public_register_is_disabled(client: AsyncClient):
    response = await client.post(
        "/api/auth/register",
        json={
            "phone_number": "0987654321",
            "password": "strongPassword123!",
            "full_name": "Test User",
        },
    )
    assert response.status_code == 403
    assert "disabled" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_system_admin_can_create_user(client: AsyncClient):
    admin_token = await login_system_admin(client)
    response = await client.post(
        "/api/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "phone_number": "0123456788",
            "password": "strongPassword123!",
            "full_name": "Clan Owner",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["phone_number"] == "0123456788"
    assert data["is_system_admin"] is False
    assert "id" in data


@pytest.mark.asyncio
async def test_provisioned_owner_sees_owned_clan(client: AsyncClient):
    token, _ = await register_and_get_token(client, "0123456790")
    me_resp = await client.get(
        "/api/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    me = me_resp.json()
    assert len(me["clans"]) == 1
    assert me["clans"][0]["role"] == "owner"


@pytest.mark.asyncio
async def test_non_system_admin_cannot_create_users(client: AsyncClient):
    owner_token, _ = await register_and_get_token(client, "0123456791")
    response = await client.post(
        "/api/users",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "phone_number": "0123456792",
            "password": "strongPassword123!",
            "full_name": "Forbidden User",
        },
    )
    assert response.status_code == 403
