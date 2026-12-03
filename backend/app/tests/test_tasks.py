import pytest


def create_task(client, user, project_id, **overrides):
    payload = {
        "title": overrides.pop("title", "Implement login"),
        "description": overrides.pop("description", "Build the login endpoint"),
    }
    payload.update(overrides)
    return client.post(f"/api/projects/{project_id}/tasks", json=payload, headers=user.headers)


def test_member_can_create_task_with_defaults(client, member, project_with_member):
    response = create_task(client, member, project_with_member["id"])
    data = response.json()["data"]

    assert response.status_code == 201
    assert data["status"] == "Todo"
    assert data["priority"] == "Medium"
    assert data["creator"]["id"] == member.id
    assert data["assignee"] is None


def test_non_member_cannot_create_task(client, outsider, project):
    response = create_task(client, outsider, project["id"])

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "authorization_denied"


def test_task_creation_validates_title(client, owner, project):
    response = create_task(client, owner, project["id"], title="ab")

    assert response.status_code == 422


def test_assignee_must_be_a_project_member(client, owner, outsider, project):
    response = create_task(client, owner, project["id"], assignee_id=outsider.id)

    assert response.status_code == 422
    assert response.json()["error"]["details"]["field"] == "assignee_id"


def test_task_creator_can_update_task(client, owner, project):
    task = create_task(client, owner, project["id"]).json()["data"]

    response = client.put(
        f"/api/tasks/{task['id']}", json={"priority": "High"}, headers=owner.headers
    )

    assert response.status_code == 200
    assert response.json()["data"]["priority"] == "High"


def test_task_assignee_can_update_task(client, owner, member, project_with_member):
    task = create_task(
        client, owner, project_with_member["id"], assignee_id=member.id
    ).json()["data"]

    response = client.patch(
        f"/api/tasks/{task['id']}", json={"status": "In Progress"}, headers=member.headers
    )

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "In Progress"


def test_unrelated_project_member_cannot_update_task(client, owner, member, project_with_member):
    task = create_task(client, owner, project_with_member["id"]).json()["data"]

    response = client.put(
        f"/api/tasks/{task['id']}", json={"title": "Hijacked title"}, headers=member.headers
    )

    assert response.status_code == 403


def test_non_member_cannot_view_task(client, owner, outsider, project):
    task = create_task(client, owner, project["id"]).json()["data"]

    response = client.get(f"/api/tasks/{task['id']}", headers=outsider.headers)

    assert response.status_code == 403


def test_project_owner_can_delete_todo_task(client, owner, member, project_with_member):
    task = create_task(client, member, project_with_member["id"]).json()["data"]

    response = client.delete(f"/api/tasks/{task['id']}", headers=owner.headers)

    assert response.status_code == 200
    assert client.get(f"/api/tasks/{task['id']}", headers=owner.headers).status_code == 404


def test_task_not_in_todo_status_cannot_be_deleted(client, owner, project):
    task = create_task(client, owner, project["id"]).json()["data"]
    client.patch(
        f"/api/tasks/{task['id']}", json={"status": "In Progress"}, headers=owner.headers
    )

    response = client.delete(f"/api/tasks/{task['id']}", headers=owner.headers)

    assert response.status_code == 403
    assert "task_status_is_todo" in response.json()["error"]["details"]["failed_conditions"]


def test_non_owner_cannot_delete_todo_task(client, member, project_with_member):
    task = create_task(client, member, project_with_member["id"]).json()["data"]

    response = client.delete(f"/api/tasks/{task['id']}", headers=member.headers)

    assert response.status_code == 403


def test_task_cannot_be_completed_without_assignee(client, owner, project):
    task = create_task(client, owner, project["id"]).json()["data"]

    response = client.patch(
        f"/api/tasks/{task['id']}", json={"status": "Completed"}, headers=owner.headers
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "task_completion_not_allowed"
    assert "task_has_assignee" in response.json()["error"]["details"]["failed_conditions"]


def test_task_cannot_be_completed_without_required_information(client, owner, project):
    task = create_task(
        client, owner, project["id"], description=None, assignee_id=owner.id
    ).json()["data"]

    response = client.patch(
        f"/api/tasks/{task['id']}", json={"status": "Completed"}, headers=owner.headers
    )

    assert response.status_code == 422
    assert (
        "task_required_fields_completed"
        in response.json()["error"]["details"]["failed_conditions"]
    )


def test_task_can_be_completed_when_requirements_are_met(client, owner, project):
    task = create_task(client, owner, project["id"], assignee_id=owner.id).json()["data"]

    response = client.patch(
        f"/api/tasks/{task['id']}", json={"status": "Completed"}, headers=owner.headers
    )

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "Completed"


def test_task_can_be_completed_in_a_single_request_that_supplies_missing_information(
    client, owner, project
):
    task = create_task(client, owner, project["id"], description=None).json()["data"]

    response = client.patch(
        f"/api/tasks/{task['id']}",
        json={"status": "Completed", "description": "Finished the work", "assignee_id": owner.id},
        headers=owner.headers,
    )

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "Completed"


def test_task_search_filter_and_pagination(client, owner, project):
    create_task(client, owner, project["id"], title="Design the API", priority="High")
    create_task(client, owner, project["id"], title="Design the database", priority="Low")
    create_task(client, owner, project["id"], title="Write documentation", priority="High")
    task = create_task(client, owner, project["id"], title="Deploy to staging").json()["data"]
    client.patch(
        f"/api/tasks/{task['id']}", json={"status": "In Progress"}, headers=owner.headers
    )

    search = client.get("/api/tasks?search=design", headers=owner.headers).json()["data"]
    assert search["total"] == 2

    high = client.get("/api/tasks?priority=High", headers=owner.headers).json()["data"]
    assert high["total"] == 2

    in_progress = client.get(
        "/api/tasks?status=In%20Progress", headers=owner.headers
    ).json()["data"]
    assert in_progress["total"] == 1

    combined = client.get(
        "/api/tasks?search=design&priority=High&status=Todo", headers=owner.headers
    ).json()["data"]
    assert combined["total"] == 1

    first_page = client.get("/api/tasks?page=1&limit=2", headers=owner.headers).json()["data"]
    assert first_page["total"] == 4
    assert first_page["total_pages"] == 2
    assert len(first_page["items"]) == 2

    second_page = client.get("/api/tasks?page=2&limit=2", headers=owner.headers).json()["data"]
    assert len(second_page["items"]) == 2
    assert {item["id"] for item in first_page["items"]}.isdisjoint(
        {item["id"] for item in second_page["items"]}
    )


def test_search_never_exposes_tasks_from_inaccessible_projects(client, owner, outsider, project):
    create_task(client, owner, project["id"], title="Confidential migration")

    response = client.get("/api/tasks?search=confidential", headers=outsider.headers)

    assert response.status_code == 200
    assert response.json()["data"]["total"] == 0


def test_invalid_status_filter_is_rejected(client, owner):
    response = client.get("/api/tasks?status=Unknown", headers=owner.headers)

    assert response.status_code == 422


@pytest.mark.parametrize("query", ["page=0", "limit=0", "limit=500"])
def test_pagination_parameters_are_validated(client, owner, query):
    response = client.get(f"/api/tasks?{query}", headers=owner.headers)

    assert response.status_code == 422


def test_assigned_to_me_filter(client, owner, member, project_with_member):
    create_task(client, owner, project_with_member["id"], title="Unassigned work")
    create_task(
        client, owner, project_with_member["id"], title="Member work", assignee_id=member.id
    )

    response = client.get("/api/tasks?assigned_to_me=true", headers=member.headers)
    data = response.json()["data"]

    assert data["total"] == 1
    assert data["items"][0]["assignee"]["id"] == member.id


def test_project_task_listing_is_scoped_to_the_project(
    client, owner, member, project_with_member
):
    second_project = client.post(
        "/api/projects", json={"name": "Second Project"}, headers=owner.headers
    ).json()["data"]
    create_task(client, owner, project_with_member["id"], title="First project task")
    create_task(client, owner, second_project["id"], title="Second project task")

    response = client.get(
        f"/api/projects/{project_with_member['id']}/tasks", headers=member.headers
    )
    data = response.json()["data"]

    assert data["total"] == 1
    assert data["items"][0]["title"] == "First project task"
