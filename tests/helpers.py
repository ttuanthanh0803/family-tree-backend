from httpx import AsyncClient

DEFAULT_PASSWORD = "strongPassword123!"


async def register_user(
    client: AsyncClient,
    phone_number: str = "0987654321",
    *,
    full_name: str = "Test User",
    password: str = DEFAULT_PASSWORD,
) -> dict:
    response = await client.post(
        "/api/auth/register",
        json={
            "phone_number": phone_number,
            "password": password,
            "full_name": full_name,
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


async def get_current_user(client: AsyncClient, token: str) -> dict:
    me_resp = await client.get(
        "/api/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    return me_resp.json()


async def register_and_get_token(
    client: AsyncClient,
    phone_number: str = "0987654321",
) -> tuple[str, str]:
    """Register a user, login, and return (token, clan_id).

    Registration auto-creates a clan with the user as owner.
    """
    await register_user(client, phone_number)
    token = await login_user(client, phone_number)
    clan_id = (await get_current_user(client, token))["clans"][0]["id"]
    return token, clan_id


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
