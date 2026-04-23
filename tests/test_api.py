"""
MedSync API Tests
Run: pytest tests/ -v
"""
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient):
    # Register
    resp = await client.post("/api/v1/auth/register", json={
        "email": "test@example.com",
        "password": "password123",
        "full_name": "Test User",
        "role": "admin",
    })
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    assert token

    # Login
    resp2 = await client.post("/api/v1/auth/login", json={
        "email": "test@example.com",
        "password": "password123",
    })
    assert resp2.status_code == 200
    assert resp2.json()["access_token"]


@pytest.mark.asyncio
async def test_wrong_password(client: AsyncClient):
    await client.post("/api/v1/auth/register", json={
        "email": "user2@example.com", "password": "correct123", "full_name": "User 2",
    })
    resp = await client.post("/api/v1/auth/login", json={
        "email": "user2@example.com", "password": "wrong",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_create_patient_requires_auth(client: AsyncClient):
    resp = await client.post("/api/v1/patients", json={
        "mrn": "MRN-TEST", "full_name": "John Doe", "clinic_id": "some-id",
    })
    assert resp.status_code == 403  # no bearer token


@pytest.mark.asyncio
async def test_invalid_role_rejected():
    from app.schemas.schemas import UserCreate
    import pytest
    with pytest.raises(Exception):
        UserCreate(email="a@b.com", password="pass12345", full_name="X", role="hacker")


@pytest.mark.asyncio
async def test_appointment_status_validation():
    from app.schemas.schemas import AppointmentUpdate
    with pytest.raises(Exception):
        AppointmentUpdate(status="invalid_status")


@pytest.mark.asyncio
async def test_docs_available(client: AsyncClient):
    resp = await client.get("/docs")
    assert resp.status_code == 200
