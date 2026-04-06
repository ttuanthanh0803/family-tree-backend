from httpx import AsyncClient

DEFAULT_PASSWORD = "strongPassword123!"
SYSTEM_ADMIN_PHONE = "0900000000"
SYSTEM_ADMIN_PASSWORD = "SystemAdmin123!"
SYSTEM_ADMIN_FULL_NAME = "System Admin"


async def register_user(
    client: AsyncClient,
    phone_number: str = "0987654321",
    *,
    full_name: str = "Test User",
    password: str = DEFAULT_PASSWORD,
    avatar_url: str | None = None,
    is_active: bool = True,
    must_change_password: bool = True,
) -> dict:
    admin_token = await login_system_admin(client)
    response = await client.post(
        "/api/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "phone_number": phone_number,
            "password": password,
            "full_name": full_name,
            "avatar_url": avatar_url,
            "is_active": is_active,
            "must_change_password": must_change_password,
        },
    )
    return response.json()


async def login_user(
    client: AsyncClient,
    phone_number: str = "0987654321",
    *,
    password: str = DEFAULT_PASSWORD,
) -> str:
    login_resp = await client.post(
        "/api/auth/login",
        data={"username": phone_number, "password": password},
    )
    return login_resp.json()["access_token"]


async def login_system_admin(client: AsyncClient) -> str:
    return await login_user(
        client,
        SYSTEM_ADMIN_PHONE,
        password=SYSTEM_ADMIN_PASSWORD,
    )


async def get_current_user(client: AsyncClient, token: str) -> dict:
    me_resp = await client.get(
        "/api/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    return me_resp.json()


async def provision_clan_for_owner(
    client: AsyncClient,
    owner_user_id: str,
    *,
    name: str = "Test Clan",
    description: str | None = None,
    avatar_url: str | None = None,
) -> dict:
    admin_token = await login_system_admin(client)
    response = await client.post(
        "/api/clans",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": name,
            "description": description,
            "avatar_url": avatar_url,
            "owner_user_id": owner_user_id,
        },
    )
    return response.json()


async def register_and_get_token(
    client: AsyncClient,
    phone_number: str = "0987654321",
) -> tuple[str, str]:
    """Provision an owner user and clan, then return (token, clan_id).

    The system admin creates both the user account and the clan ownership.
    """
    user = await register_user(client, phone_number)
    clan = await provision_clan_for_owner(
        client,
        user["id"],
        name=f"Clan for {user['phone_number']}",
    )
    token = await login_user(client, phone_number)
    return token, clan["id"]


async def get_auth_token(
    client: AsyncClient,
    phone_number: str = "0987654321",
) -> str:
    """Legacy helper -- returns just the token."""
    token, _ = await register_and_get_token(client, phone_number)
    return token


async def create_test_member(
    client: AsyncClient, token: str, clan_id: str, name: str
) -> str:
    resp = await client.post(
        f"/api/clans/{clan_id}/members",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": name, "gender": "male"},
    )
    return resp.json()["id"]
