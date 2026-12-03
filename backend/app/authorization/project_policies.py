from collections.abc import Callable

from app.authorization.resources import AuthorizationResource, AuthorizationSubject

ConditionFn = Callable[[AuthorizationSubject, AuthorizationResource], bool]


def is_authenticated(subject: AuthorizationSubject, resource: AuthorizationResource) -> bool:
    return subject.id is not None


def is_project_member(subject: AuthorizationSubject, resource: AuthorizationResource) -> bool:
    member_ids = resource.attributes.get("member_ids") or set()
    return subject.id in member_ids


def is_project_owner(subject: AuthorizationSubject, resource: AuthorizationResource) -> bool:
    return resource.attributes.get("owner_id") == subject.id


PROJECT_CONDITIONS: dict[str, ConditionFn] = {
    "is_authenticated": is_authenticated,
    "is_project_member": is_project_member,
    "is_project_owner": is_project_owner,
}

PROJECT_CONDITION_MESSAGES: dict[str, str] = {
    "is_authenticated": "You must be signed in.",
    "is_project_member": "You must be a member of this project.",
    "is_project_owner": "Only the project owner can perform this action.",
}
