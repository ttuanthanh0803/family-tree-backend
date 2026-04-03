import pytest
from httpx import AsyncClient

from tests.helpers import create_test_member, register_and_get_token


@pytest.mark.asyncio
async def test_cannot_attach_member_from_another_clan_to_custom_event(
    client: AsyncClient,
):
    token_one, clan_one_id = await register_and_get_token(client, "0123000020")
    token_two, clan_two_id = await register_and_get_token(client, "0123000021")
    foreign_member_id = await create_test_member(
        client, token_two, clan_two_id, "Foreign Member"
    )

    response = await client.post(
        f"/api/clans/{clan_one_id}/custom-events",
        headers={"Authorization": f"Bearer {token_one}"},
        json={
            "title": "Clan One Event",
            "member_ids": [foreign_member_id],
        },
    )

    assert response.status_code == 404
    assert "do not belong to this clan" in response.json()["detail"]
