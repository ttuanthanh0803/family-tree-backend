import pytest
from httpx import AsyncClient

async def get_auth_token(client: AsyncClient, phone_number: str = "0987654321", role: str = "admin") -> str:
    response = await client.post("/api/auth/login", data={"username": phone_number, "password": "strongPassword123!"})
    if response.status_code == 401:
        await client.post("/api/auth/register", json={"phone_number": phone_number, "password": "strongPassword123!", "full_name": "Test User", "role": role})
        response = await client.post("/api/auth/login", data={"username": phone_number, "password": "strongPassword123!"})
    return response.json()["access_token"]

@pytest.mark.asyncio
async def test_get_stats(client: AsyncClient):
    token = await get_auth_token(client, "1111122222")
    response = await client.get("/api/stats", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "generationBreakdown" in data

@pytest.mark.asyncio
async def test_get_events(client: AsyncClient):
    token = await get_auth_token(client, "2222233333")
    response = await client.get("/api/events", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()
    assert "upcoming_birthdays" in data
    assert "upcoming_death_anniversaries" in data

@pytest.mark.asyncio
async def test_export_data(client: AsyncClient):
    token = await get_auth_token(client, "3333344444", role="admin")
    response = await client.get("/api/data/export", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()
    assert "persons" in data
    assert "relationships" in data

@pytest.mark.asyncio
async def test_import_data(client: AsyncClient):
    token = await get_auth_token(client, "4444455555", role="admin")
    import uuid
    p_id = str(uuid.uuid4())
    payload = {
        "persons": [
            {"id": p_id, "full_name": "Imported Person", "gender": "male"}
        ],
        "relationships": []
    }
    response = await client.post(
        "/api/data/import",
        headers={"Authorization": f"Bearer {token}"},
        json=payload
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Data imported successfully"
