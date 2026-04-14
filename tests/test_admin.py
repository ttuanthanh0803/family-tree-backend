import pytest
from httpx import AsyncClient

from tests.helpers import (
    SYSTEM_ADMIN_PHONE,
    get_current_user,
    login_system_admin,
    login_user,
    provision_clan_for_owner,
    register_and_get_token,
    register_user,
)


@pytest.mark.asyncio
async def test_system_admin_can_read_dashboard(client: AsyncClient):
    owner_user = await register_user(client, "0123000020", full_name="Clan Owner")
    await provision_clan_for_owner(client, owner_user["id"], name="Ho Tran")
    admin_token = await login_system_admin(client)

    response = await client.get(
        "/api/admin/dashboard",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total_users"] == 2
    assert data["active_users"] == 2
    assert data["inactive_users"] == 0
    assert data["total_clans"] == 1
    assert data["active_clan_memberships"] == 1
    assert data["system_admin"]["phone_number"] == SYSTEM_ADMIN_PHONE


@pytest.mark.asyncio
async def test_non_system_admin_cannot_access_admin_routes(client: AsyncClient):
    owner_token, _ = await register_and_get_token(client, "0123000021")

    response = await client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {owner_token}"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_system_admin_can_list_users_with_search_and_pagination(
    client: AsyncClient,
):
    alpha_user = await register_user(client, "0123000022", full_name="Alpha User")
    await provision_clan_for_owner(client, alpha_user["id"], name="Alpha Clan")
    await register_user(client, "0123000023", full_name="Beta User")
    admin_token = await login_system_admin(client)

    response = await client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        params={"search": "Alpha", "limit": 10, "skip": 0},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["full_name"] == "Alpha User"
    assert data["items"][0]["clan_count"] == 1

    paginated_response = await client.get(
        "/api/admin/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        params={"limit": 1, "skip": 1},
    )

    assert paginated_response.status_code == 200
    paginated_data = paginated_response.json()
    assert paginated_data["total"] == 3
    assert len(paginated_data["items"]) == 1


@pytest.mark.asyncio
async def test_system_admin_can_update_user_and_status(client: AsyncClient):
    managed_user = await register_user(client, "0123000024", full_name="Managed User")
    admin_token = await login_system_admin(client)

    update_response = await client.patch(
        f"/api/admin/users/{managed_user['id']}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "full_name": "Managed User Updated",
            "avatar_url": "https://example.com/avatar.png",
            "must_change_password": False,
        },
    )

    assert update_response.status_code == 200
    updated_user = update_response.json()
    assert updated_user["full_name"] == "Managed User Updated"
    assert updated_user["avatar_url"] == "https://example.com/avatar.png"
    assert updated_user["must_change_password"] is False

    status_response = await client.patch(
        f"/api/admin/users/{managed_user['id']}/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        params={"is_active": False},
    )

    assert status_response.status_code == 200
    assert status_response.json()["is_active"] is False


@pytest.mark.asyncio
async def test_admin_update_rejects_blank_payload_fields(client: AsyncClient):
    managed_user = await register_user(client, "0123000027", full_name="Managed User")
    clan = await provision_clan_for_owner(client, managed_user["id"], name="Ho Vu")
    admin_token = await login_system_admin(client)

    blank_phone_response = await client.patch(
        f"/api/admin/users/{managed_user['id']}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"phone_number": "   "},
    )
    assert blank_phone_response.status_code == 422

    blank_name_response = await client.patch(
        f"/api/admin/clans/{clan['id']}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "   "},
    )
    assert blank_name_response.status_code == 422


@pytest.mark.asyncio
async def test_system_admin_can_update_clan_and_transfer_owner(client: AsyncClient):
    original_owner = await register_user(
        client,
        "0123000025",
        full_name="Original Owner",
    )
    new_owner = await register_user(client, "0123000026", full_name="New Owner")
    clan = await provision_clan_for_owner(client, original_owner["id"], name="Ho Le")
    admin_token = await login_system_admin(client)

    update_response = await client.patch(
        f"/api/admin/clans/{clan['id']}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Ho Le Updated",
            "description": "Updated by admin",
        },
    )

    assert update_response.status_code == 200
    updated_clan = update_response.json()
    assert updated_clan["name"] == "Ho Le Updated"
    assert updated_clan["description"] == "Updated by admin"
    assert updated_clan["owner"]["id"] == original_owner["id"]

    transfer_response = await client.post(
        f"/api/admin/clans/{clan['id']}/transfer-owner",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"owner_user_id": new_owner["id"]},
    )

    assert transfer_response.status_code == 200
    transferred_clan = transfer_response.json()
    assert transferred_clan["owner"]["id"] == new_owner["id"]

    clan_detail_response = await client.get(
        f"/api/admin/clans/{clan['id']}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert clan_detail_response.status_code == 200
    assert clan_detail_response.json()["owner"]["id"] == new_owner["id"]

    original_owner_token = await login_user(client, "0123000025")
    original_owner_profile = await get_current_user(client, original_owner_token)
    assert original_owner_profile["clans"][0]["role"] == "editor"

    new_owner_token = await login_user(client, "0123000026")
    new_owner_profile = await get_current_user(client, new_owner_token)
    assert new_owner_profile["clans"][0]["role"] == "owner"

    memberships_response = await client.get(
        f"/api/clans/{clan['id']}/members-link",
        headers={"Authorization": f"Bearer {new_owner_token}"},
    )
    assert memberships_response.status_code == 200
    owner_memberships = [
        item for item in memberships_response.json() if item["role"] == "owner"
    ]
    assert len(owner_memberships) == 1


@pytest.mark.asyncio
async def test_system_admin_cannot_transfer_owner_to_inactive_user(
    client: AsyncClient,
):
    original_owner = await register_user(
        client,
        "0123000028",
        full_name="Original Owner",
    )
    inactive_owner = await register_user(
        client,
        "0123000029",
        full_name="Inactive Owner",
        is_active=False,
    )
    clan = await provision_clan_for_owner(client, original_owner["id"], name="Ho Dao")
    admin_token = await login_system_admin(client)

    response = await client.post(
        f"/api/admin/clans/{clan['id']}/transfer-owner",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"owner_user_id": inactive_owner["id"]},
    )

    assert response.status_code == 400
    assert "active" in response.json()["detail"].lower()
