import pytest
from fastapi.testclient import TestClient

from backend.core.auth import create_user
from backend.core.config import Settings
from backend.core.db import connect
from backend.main import create_app

PASSWORD = "test-password-123"


@pytest.fixture
def settings(tmp_path):
    return Settings(db_path=tmp_path / "test.db", auth_secret="t" * 40,
                    rate_limit_login=1000, rate_limit_assess=1000, rate_limit_write=1000)


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def db(settings, client):
    connection = connect(settings.db_path)
    yield connection
    connection.close()


@pytest.fixture
def login(client, db):
    """login('name', role) -> Authorization header."""
    def make(username: str, role: str = "user") -> dict:
        create_user(db, username, PASSWORD, role)
        token = client.post("/v1/auth/login",
                            json={"username": username, "password": PASSWORD}).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    return make


@pytest.fixture
def user(login):
    return login("alice")
