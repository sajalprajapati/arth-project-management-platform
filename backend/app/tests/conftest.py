import os

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-automated-tests")
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.connection import get_db
from app.main import app
from app.models import Project, ProjectMember, RefreshToken, Task, User

TEST_DATABASE_URL = "sqlite+pysqlite:///:memory:"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    future=True,
)
TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture(autouse=True)
def database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


class ApiUser:
    def __init__(self, client: TestClient, name: str, email: str, password: str = "Password123"):
        self.client = client
        self.name = name
        self.email = email
        self.password = password

        register_response = client.post(
            "/api/auth/register", json={"name": name, "email": email, "password": password}
        )
        assert register_response.status_code == 201, register_response.text
        self.id = register_response.json()["data"]["id"]

        login_response = client.post(
            "/api/auth/login", json={"email": email, "password": password}
        )
        assert login_response.status_code == 200, login_response.text
        tokens = login_response.json()["data"]["tokens"]
        self.access_token = tokens["access_token"]
        self.refresh_token = tokens["refresh_token"]

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.access_token}"}


@pytest.fixture
def make_user(client):
    created: list[ApiUser] = []

    def factory(name: str, email: str, password: str = "Password123") -> ApiUser:
        user = ApiUser(client, name, email, password)
        created.append(user)
        return user

    return factory


@pytest.fixture
def owner(make_user):
    return make_user("Project Owner", "owner@example.com")


@pytest.fixture
def member(make_user):
    return make_user("Project Member", "member@example.com")


@pytest.fixture
def outsider(make_user):
    return make_user("Outside User", "outsider@example.com")


@pytest.fixture
def project(client, owner):
    response = client.post(
        "/api/projects",
        json={"name": "Platform Rebuild", "description": "Internal delivery project"},
        headers=owner.headers,
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


@pytest.fixture
def project_with_member(client, owner, member, project):
    response = client.post(
        f"/api/projects/{project['id']}/members",
        json={"email": member.email},
        headers=owner.headers,
    )
    assert response.status_code == 201, response.text
    return project
