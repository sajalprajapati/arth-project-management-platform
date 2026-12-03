from dataclasses import dataclass, field
from typing import Any

from app.authorization.actions import ResourceType
from app.models.project import Project
from app.models.task import Task
from app.models.user import User


@dataclass(frozen=True)
class AuthorizationSubject:
    id: int
    email: str


@dataclass(frozen=True)
class AuthorizationResource:
    type: str
    id: int | None = None
    attributes: dict[str, Any] = field(default_factory=dict)


def subject_from_user(user: User) -> AuthorizationSubject:
    return AuthorizationSubject(id=user.id, email=user.email)


def project_resource(project: Project, member_ids: set[int]) -> AuthorizationResource:
    return AuthorizationResource(
        type=ResourceType.PROJECT.value,
        id=project.id,
        attributes={
            "owner_id": project.owner_id,
            "member_ids": set(member_ids),
        },
    )


def project_scope_resource(project_id: int | None = None) -> AuthorizationResource:
    return AuthorizationResource(type=ResourceType.PROJECT.value, id=project_id, attributes={})


def task_resource(task: Task, project: Project, member_ids: set[int]) -> AuthorizationResource:
    return AuthorizationResource(
        type=ResourceType.TASK.value,
        id=task.id,
        attributes={
            "project_id": project.id,
            "project_owner_id": project.owner_id,
            "project_member_ids": set(member_ids),
            "created_by": task.created_by,
            "assignee_id": task.assignee_id,
            "status": task.status.value,
            "title": task.title,
            "description": task.description,
        },
    )


def task_draft_resource(
    project: Project,
    member_ids: set[int],
    created_by: int,
    assignee_id: int | None = None,
    status: str | None = None,
    title: str | None = None,
    description: str | None = None,
) -> AuthorizationResource:
    return AuthorizationResource(
        type=ResourceType.TASK.value,
        id=None,
        attributes={
            "project_id": project.id,
            "project_owner_id": project.owner_id,
            "project_member_ids": set(member_ids),
            "created_by": created_by,
            "assignee_id": assignee_id,
            "status": status,
            "title": title,
            "description": description,
        },
    )
