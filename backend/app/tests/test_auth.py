def test_register_returns_created_user(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Asha Rao", "email": "asha@example.com", "password": "Password123"},
    )
    body = response.json()

    assert response.status_code == 201
    assert body["success"] is True
    assert body["data"]["email"] == "asha@example.com"
    assert "password" not in body["data"]
    assert "password_hash" not in body["data"]


def test_register_rejects_duplicate_email(client):
    payload = {"name": "Asha Rao", "email": "asha@example.com", "password": "Password123"}
    client.post("/api/auth/register", json=payload)

    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_register_rejects_invalid_email(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Asha Rao", "email": "not-an-email", "password": "Password123"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_failed"


def test_register_rejects_weak_password(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Asha Rao", "email": "asha2@example.com", "password": "short"},
    )

    assert response.status_code == 422


def test_register_rejects_missing_fields(client):
    response = client.post("/api/auth/register", json={"email": "asha3@example.com"})

    assert response.status_code == 422


def test_login_returns_token_pair(client, owner):
    response = client.post(
        "/api/auth/login", json={"email": owner.email, "password": owner.password}
    )
    tokens = response.json()["data"]["tokens"]

    assert response.status_code == 200
    assert tokens["token_type"] == "bearer"
    assert tokens["access_token"]
    assert tokens["refresh_token"]


def test_login_rejects_wrong_password(client, owner):
    response = client.post(
        "/api/auth/login", json={"email": owner.email, "password": "WrongPassword123"}
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_failed"


def test_me_requires_token(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def test_me_rejects_invalid_token(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"})

    assert response.status_code == 401


def test_me_returns_current_user(client, owner):
    response = client.get("/api/auth/me", headers=owner.headers)

    assert response.status_code == 200
    assert response.json()["data"]["id"] == owner.id


def test_refresh_token_rotation(client, owner):
    response = client.post("/api/auth/refresh", json={"refresh_token": owner.refresh_token})

    assert response.status_code == 200
    assert response.json()["data"]["tokens"]["refresh_token"] != owner.refresh_token

    reuse = client.post("/api/auth/refresh", json={"refresh_token": owner.refresh_token})
    assert reuse.status_code == 401


def test_logout_revokes_refresh_token(client, owner):
    logout = client.post(
        "/api/auth/logout", json={"refresh_token": owner.refresh_token}, headers=owner.headers
    )
    assert logout.status_code == 200

    refresh = client.post("/api/auth/refresh", json={"refresh_token": owner.refresh_token})
    assert refresh.status_code == 401


def test_protected_endpoints_reject_anonymous_requests(client):
    assert client.get("/api/projects").status_code == 401
    assert client.get("/api/tasks").status_code == 401
    assert client.get("/api/dashboard/stats").status_code == 401
