import os

# Test memakai database TERPISAH (nusadb_test) supaya drop_all/create_all
# tidak pernah menghapus data development.
os.environ.setdefault("DATABASE_URL",
                      "postgresql+psycopg2://nusadb:nusadb@localhost:5432/nusadb_test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def token(client):
    payload = {"email": "pytest@nusadb.id", "password": "rahasia123",
               "full_name": "Pytest User"}
    client.post("/api/auth/register", json=payload)
    r = client.post("/api/auth/login",
                    json={"email": payload["email"], "password": payload["password"]})
    assert r.status_code == 200
    return r.json()["access_token"]


@pytest.fixture(scope="session")
def auth(token):
    return {"Authorization": f"Bearer {token}"}
