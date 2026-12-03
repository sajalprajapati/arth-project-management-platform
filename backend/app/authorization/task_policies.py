from collections.abc import Callable

from app.authorization.resources import AuthorizationResource, AuthorizationSubject
from app.models.enums import TaskStatus

ConditionFn = Callable[[AuthorizationSubject, AuthorizationResource], bool]

REQUIRED_TASK_FIELDS = ("title", "description")


def is_task_project_member(subject: AuthorizationSubject, resource: AuthorizationResource) -> bool:
    member_ids = resource.attributes.get("project_member_ids") or set()
    return subject.id in member_ids


def is_task_project_owner(subject: AuthorizationSubject, resource: AuthorizationResource) -> bool:
    return resource.attributes.get("project_owner_id") == subject.id


def is_task_creator(subject: AuthorizationSubject, resource: AuthorizationResource) -> bool:
    return resource.attributes.get("created_by") == subject.id


def is_task_assignee(subject: AuthorizationSubject, resource: AuthorizationResource) -> bool:
    assignee_id = resource.attributes.get("assignee_id")
    return assignee_id is not None and assignee_id == subject.id


def task_status_is_todo(subject: AuthorizationSubject, resource: AuthorizationResource) -> bool:
    return resource.attributes.get("status") == TaskStatus.TODO.value


def task_has_assignee(subject: AuthorizationSubject, resource: AuthorizationResource) -> bool:
    return resource.attributes.get("assignee_id") is not None


def task_required_fields_completed(
    subject: AuthorizationSubject, resource: AuthorizationResource
) -> bool:
    for field_name in REQUIRED_TASK_FIELDS:
        value = resource.attributes.get(field_name)
        if value is None or not str(value).strip():
            return False
    return True


TASK_CONDITIONS: dict[str, ConditionFn] = {
    "is_task_project_member": is_task_project_member,
    "is_task_project_owner": is_task_project_owner,
    "is_task_creator": is_task_creator,
    "is_task_assignee": is_task_assignee,
    "task_status_is_todo": task_status_is_todo,
    "task_has_assignee": task_has_assignee,
    "task_required_fields_completed": task_required_fields_completed,
}

TASK_CONDITION_MESSAGES: dict[str, str] = {
    "is_task_project_member": "You must be a member of the project this task belongs to.",
    "is_task_project_owner": "Only the project owner can perform this action.",
    "is_task_creator": "Only the task creator can perform this action.",
    "is_task_assignee": "Only the task assignee can perform this action.",
    "task_status_is_todo": "Only tasks in the Todo status can be deleted.",
    "task_has_assignee": "The task must have an assignee before it can be completed.",
    "task_required_fields_completed": (
        "The task title and description must be filled in before it can be completed."
    ),
}
