import uuid

import pytest
from httpx import AsyncClient

from tests.helpers import create_test_member, register_and_get_token


@pytest.mark.asyncio
async def test_get_stats(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "1111122222")
    response = await client.get(
        f"/api/clans/{clan_id}/stats",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "generation_breakdown" in data


@pytest.mark.asyncio
async def test_get_events(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "2222233333")
    response = await client.get(
        f"/api/clans/{clan_id}/events",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "upcoming_birthdays" in data
    assert "upcoming_death_anniversaries" in data


@pytest.mark.asyncio
async def test_export_data(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "3333344444")
    response = await client.get(
        f"/api/clans/{clan_id}/data/export",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "persons" in data
    assert "relationships" in data


@pytest.mark.asyncio
async def test_import_data(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "4444455555")
    p_id = str(uuid.uuid4())
    payload = {
        "persons": [
            {"id": p_id, "full_name": "Imported Person", "gender": "male"}
        ],
        "relationships": [],
    }
    response = await client.post(
        f"/api/clans/{clan_id}/data/import",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Import successful"


@pytest.mark.asyncio
async def test_import_data_rejects_invalid_relationship_reference(client: AsyncClient):
    token, clan_id = await register_and_get_token(client, "4444455556")
    existing_member_id = await create_test_member(client, token, clan_id, "Existing")
    imported_person_id = str(uuid.uuid4())

    response = await client.post(
        f"/api/clans/{clan_id}/data/import",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "version": 2,
            "persons": [
                {
                    "id": imported_person_id,
                    "full_name": "Imported Person",
                    "gender": "male",
                }
            ],
            "relationships": [
                {
                    "type": "marriage",
                    "person_a_id": imported_person_id,
                    "person_b_id": existing_member_id,
                }
            ],
        },
    )

    assert response.status_code == 422

    members_response = await client.get(
        f"/api/clans/{clan_id}/members",
        headers={"Authorization": f"Bearer {token}"},
    )
    member_ids = {member["id"] for member in members_response.json()}
    assert existing_member_id in member_ids


@pytest.mark.asyncio
async def test_ready_endpoint(client: AsyncClient):
    response = await client.get("/ready")

    assert response.status_code == 200
    assert response.json()["database"] == "up"
