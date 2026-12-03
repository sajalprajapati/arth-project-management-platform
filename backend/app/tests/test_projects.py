def test_create_project_makes_creator_owner_and_member(client, owner):
    response = client.post(
        "/api/projects",
        json={"name": "Billing Revamp", "description": "Revamp the billing module"},
        headers=owner.headers,
    )
    data = response.json()["data"]

    assert response.status_code == 201
    assert data["owner"]["id"] == owner.id
    assert data["is_owner"] is True
    assert data["member_count"] == 1


def test_create_project_validates_name(client, owner):
    response = client.post("/api/projects", json={"name": "ab"}, headers=owner.headers)

    assert response.status_code == 422


def test_project_listing_only_returns_projects_the_user_belongs_to(
    client, owner, outsider, project
):
    owner_projects = client.get("/api/projects", headers=owner.headers).json()["data"]
    outsider_projects = client.get("/api/projects", headers=outsider.headers).json()["data"]

    assert [item["id"] for item in owner_projects] == [project["id"]]
    assert outsider_projects == []


def test_member_can_view_project(client, member, project_with_member):
    response = client.get(f"/api/projects/{project_with_member['id']}", headers=member.headers)

    assert response.status_code == 200
    assert response.json()["data"]["is_owner"] is False


def test_non_member_cannot_view_project(client, outsider, project):
    response = client.get(f"/api/projects/{project['id']}", headers=outsider.headers)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "authorization_denied"


def test_missing_project_returns_not_found(client, owner):
    response = client.get("/api/projects/9999", headers=owner.headers)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "resource_not_found"


def test_owner_can_update_project(client, owner, project):
    response = client.put(
        f"/api/projects/{project['id']}",
        json={"name": "Billing Revamp v2", "description": "Updated scope"},
        headers=owner.headers,
    )

    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Billing Revamp v2"


def test_member_cannot_update_project(client, member, project_with_member):
    response = client.put(
        f"/api/projects/{project_with_member['id']}",
        json={"name": "Hostile Rename"},
        headers=member.headers,
    )

    assert response.status_code == 403


def test_member_cannot_delete_project(client, member, project_with_member):
    response = client.delete(
        f"/api/projects/{project_with_member['id']}", headers=member.headers
    )

    assert response.status_code == 403


def test_owner_can_delete_project_and_cascade_tasks(client, owner, project):
    client.post(
        f"/api/projects/{project['id']}/tasks",
        json={"title": "Draft the schema", "description": "Define tables"},
        headers=owner.headers,
    )

    response = client.delete(f"/api/projects/{project['id']}", headers=owner.headers)
    assert response.status_code == 200

    assert client.get(f"/api/projects/{project['id']}", headers=owner.headers).status_code == 404
    assert client.get("/api/tasks", headers=owner.headers).json()["data"]["total"] == 0


def test_owner_can_add_and_list_members(client, owner, member, project):
    response = client.post(
        f"/api/projects/{project['id']}/members",
        json={"email": member.email},
        headers=owner.headers,
    )
    assert response.status_code == 201

    members = client.get(
        f"/api/projects/{project['id']}/members", headers=owner.headers
    ).json()["data"]
    assert sorted(item["user"]["id"] for item in members) == sorted([owner.id, member.id])
    assert [item["is_owner"] for item in members if item["user"]["id"] == owner.id] == [True]


def test_adding_the_same_member_twice_is_rejected(client, owner, member, project_with_member):
    response = client.post(
        f"/api/projects/{project_with_member['id']}/members",
        json={"user_id": member.id},
        headers=owner.headers,
    )

    assert response.status_code == 409


def test_adding_unknown_user_returns_not_found(client, owner, project):
    response = client.post(
        f"/api/projects/{project['id']}/members",
        json={"email": "ghost@example.com"},
        headers=owner.headers,
    )

    assert response.status_code == 404


def test_member_cannot_add_members(client, member, outsider, project_with_member):
    response = client.post(
        f"/api/projects/{project_with_member['id']}/members",
        json={"email": outsider.email},
        headers=member.headers,
    )

    assert response.status_code == 403


def test_owner_cannot_be_removed(client, owner, project):
    response = client.delete(
        f"/api/projects/{project['id']}/members/{owner.id}", headers=owner.headers
    )

    assert response.status_code == 409


def test_removing_member_unassigns_their_tasks(client, owner, member, project_with_member):
    task = client.post(
        f"/api/projects/{project_with_member['id']}/tasks",
        json={
            "title": "Write migration",
            "description": "Create the initial migration",
            "assignee_id": member.id,
        },
        headers=owner.headers,
    ).json()["data"]

    response = client.delete(
        f"/api/projects/{project_with_member['id']}/members/{member.id}", headers=owner.headers
    )
    assert response.status_code == 200

    refreshed = client.get(f"/api/tasks/{task['id']}", headers=owner.headers).json()["data"]
    assert refreshed["assignee"] is None
    assert client.get(
        f"/api/projects/{project_with_member['id']}", headers=member.headers
    ).status_code == 403


def test_removing_a_user_who_is_not_a_member_returns_not_found(
    client, owner, outsider, project
):
    response = client.delete(
        f"/api/projects/{project['id']}/members/{outsider.id}", headers=owner.headers
    )

    assert response.status_code == 404
