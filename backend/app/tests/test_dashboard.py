def create_task(client, user, project_id, **overrides):
    payload = {
        "title": overrides.pop("title", "Task title"),
        "description": overrides.pop("description", "Task description"),
    }
    payload.update(overrides)
    return client.post(f"/api/projects/{project_id}/tasks", json=payload, headers=user.headers)


def test_dashboard_is_empty_for_a_new_user(client, owner):
    stats = client.get("/api/dashboard/stats", headers=owner.headers).json()["data"]

    assert stats == {
        "total_projects": 0,
        "active_projects": 0,
        "total_tasks": 0,
        "completed_tasks": 0,
        "pending_tasks": 0,
    }


def test_dashboard_statistics_reflect_accessible_projects(client, owner, project):
    create_task(client, owner, project["id"], title="Pending work")
    completed = create_task(
        client, owner, project["id"], title="Finished work", assignee_id=owner.id
    ).json()["data"]
    client.patch(
        f"/api/tasks/{completed['id']}", json={"status": "Completed"}, headers=owner.headers
    )

    stats = client.get("/api/dashboard/stats", headers=owner.headers).json()["data"]

    assert stats["total_projects"] == 1
    assert stats["active_projects"] == 1
    assert stats["total_tasks"] == 2
    assert stats["completed_tasks"] == 1
    assert stats["pending_tasks"] == 1


def test_projects_without_open_tasks_are_not_active(client, owner, project):
    task = create_task(client, owner, project["id"], assignee_id=owner.id).json()["data"]
    client.patch(f"/api/tasks/{task['id']}", json={"status": "Completed"}, headers=owner.headers)

    stats = client.get("/api/dashboard/stats", headers=owner.headers).json()["data"]

    assert stats["total_projects"] == 1
    assert stats["active_projects"] == 0


def test_dashboard_never_counts_projects_the_user_cannot_view(client, owner, outsider, project):
    create_task(client, owner, project["id"])

    stats = client.get("/api/dashboard/stats", headers=outsider.headers).json()["data"]

    assert stats["total_projects"] == 0
    assert stats["total_tasks"] == 0


def test_dashboard_overview_returns_recent_projects_and_tasks(client, owner, project):
    create_task(client, owner, project["id"], title="Recent task")

    overview = client.get("/api/dashboard/overview", headers=owner.headers).json()["data"]

    assert overview["stats"]["total_tasks"] == 1
    assert [item["id"] for item in overview["recent_projects"]] == [project["id"]]
    assert overview["recent_tasks"][0]["title"] == "Recent task"
