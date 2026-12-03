def test_complete_collaboration_workflow(client, make_user):
    user_a = make_user("User A", "user-a@example.com")
    user_b = make_user("User B", "user-b@example.com")

    project = client.post(
        "/api/projects",
        json={"name": "Shared Delivery", "description": "Workflow verification"},
        headers=user_a.headers,
    ).json()["data"]

    assert client.get(f"/api/projects/{project['id']}", headers=user_b.headers).status_code == 403

    client.post(
        f"/api/projects/{project['id']}/members",
        json={"email": user_b.email},
        headers=user_a.headers,
    )

    assert client.get(f"/api/projects/{project['id']}", headers=user_b.headers).status_code == 200

    task = client.post(
        f"/api/projects/{project['id']}/tasks",
        json={
            "title": "Prepare the release",
            "description": "Cut the release branch",
            "assignee_id": user_b.id,
            "priority": "High",
        },
        headers=user_b.headers,
    ).json()["data"]

    assert (
        client.patch(
            f"/api/tasks/{task['id']}", json={"status": "In Progress"}, headers=user_b.headers
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/tasks/{task['id']}", json={"status": "Completed"}, headers=user_b.headers
        ).status_code
        == 200
    )

    assert (
        client.put(
            f"/api/projects/{project['id']}", json={"name": "Renamed"}, headers=user_b.headers
        ).status_code
        == 403
    )
    assert (
        client.put(
            f"/api/projects/{project['id']}",
            json={"name": "Shared Delivery v2"},
            headers=user_a.headers,
        ).status_code
        == 200
    )
    assert client.delete(f"/api/tasks/{task['id']}", headers=user_a.headers).status_code == 403

    stats = client.get("/api/dashboard/stats", headers=user_a.headers).json()["data"]
    assert stats == {
        "total_projects": 1,
        "active_projects": 0,
        "total_tasks": 1,
        "completed_tasks": 1,
        "pending_tasks": 0,
    }
