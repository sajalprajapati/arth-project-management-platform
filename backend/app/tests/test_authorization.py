import pytest

from app.authorization.actions import Action, ResourceType
from app.authorization.authorization_errors import (
    AuthorizationDeniedError,
    PolicyConfigurationError,
)
from app.authorization.policy_engine import PolicyEngine, get_policy_engine
from app.authorization.resources import AuthorizationResource, AuthorizationSubject

OWNER = AuthorizationSubject(id=1, email="owner@example.com")
MEMBER = AuthorizationSubject(id=2, email="member@example.com")
OUTSIDER = AuthorizationSubject(id=3, email="outsider@example.com")


@pytest.fixture
def engine():
    return get_policy_engine()


def project(owner_id=1, member_ids=(1, 2)):
    return AuthorizationResource(
        type=ResourceType.PROJECT.value,
        id=10,
        attributes={"owner_id": owner_id, "member_ids": set(member_ids)},
    )


def task(
    created_by=2,
    assignee_id=None,
    status="Todo",
    title="Build the API",
    description="Implement the endpoints",
    project_owner_id=1,
    member_ids=(1, 2),
):
    return AuthorizationResource(
        type=ResourceType.TASK.value,
        id=20,
        attributes={
            "project_id": 10,
            "project_owner_id": project_owner_id,
            "project_member_ids": set(member_ids),
            "created_by": created_by,
            "assignee_id": assignee_id,
            "status": status,
            "title": title,
            "description": description,
        },
    )


def test_every_mandatory_action_has_at_least_one_policy(engine):
    for action in Action:
        resource_type = (
            ResourceType.PROJECT.value
            if action.value.startswith("project:")
            else ResourceType.TASK.value
        )
        assert engine.policies_for(action.value, resource_type)


def test_project_visibility_policy(engine):
    assert engine.evaluate(MEMBER, Action.PROJECT_VIEW, project()).allowed
    assert not engine.evaluate(OUTSIDER, Action.PROJECT_VIEW, project()).allowed


def test_project_update_policy(engine):
    assert engine.evaluate(OWNER, Action.PROJECT_UPDATE, project()).allowed
    assert not engine.evaluate(MEMBER, Action.PROJECT_UPDATE, project()).allowed


def test_project_delete_policy(engine):
    assert engine.evaluate(OWNER, Action.PROJECT_DELETE, project()).allowed
    assert not engine.evaluate(MEMBER, Action.PROJECT_DELETE, project()).allowed
    assert not engine.evaluate(OUTSIDER, Action.PROJECT_DELETE, project()).allowed


def test_project_membership_management_policy(engine):
    assert engine.evaluate(OWNER, Action.PROJECT_ADD_MEMBER, project()).allowed
    assert not engine.evaluate(MEMBER, Action.PROJECT_ADD_MEMBER, project()).allowed
    assert engine.evaluate(OWNER, Action.PROJECT_REMOVE_MEMBER, project()).allowed
    assert not engine.evaluate(MEMBER, Action.PROJECT_REMOVE_MEMBER, project()).allowed


def test_task_creation_policy(engine):
    assert engine.evaluate(MEMBER, Action.TASK_CREATE, task()).allowed
    assert not engine.evaluate(OUTSIDER, Action.TASK_CREATE, task()).allowed


def test_task_update_policy_allows_creator_and_assignee(engine):
    assert engine.evaluate(MEMBER, Action.TASK_UPDATE, task(created_by=2)).allowed
    assert engine.evaluate(OWNER, Action.TASK_UPDATE, task(created_by=2, assignee_id=1)).allowed
    assert not engine.evaluate(OWNER, Action.TASK_UPDATE, task(created_by=2)).allowed


def test_task_delete_policy_requires_todo_status_and_project_owner(engine):
    assert engine.evaluate(OWNER, Action.TASK_DELETE, task(status="Todo")).allowed
    assert not engine.evaluate(OWNER, Action.TASK_DELETE, task(status="In Progress")).allowed
    assert not engine.evaluate(MEMBER, Action.TASK_DELETE, task(status="Todo")).allowed


def test_task_completion_policy_requires_assignee_and_required_fields(engine):
    assert engine.evaluate(
        MEMBER, Action.TASK_COMPLETE, task(assignee_id=2, description="Done")
    ).allowed

    without_assignee = engine.evaluate(MEMBER, Action.TASK_COMPLETE, task(assignee_id=None))
    assert not without_assignee.allowed
    assert "task_has_assignee" in without_assignee.failed_conditions

    without_description = engine.evaluate(
        MEMBER, Action.TASK_COMPLETE, task(assignee_id=2, description="   ")
    )
    assert not without_description.allowed
    assert "task_required_fields_completed" in without_description.failed_conditions


def test_decision_exposes_human_readable_reasons(engine):
    decision = engine.evaluate(OUTSIDER, Action.PROJECT_VIEW, project())

    assert "member of this project" in decision.reason


def test_authorize_raises_for_denied_decisions(engine):
    with pytest.raises(AuthorizationDeniedError) as error:
        engine.authorize(OUTSIDER, Action.PROJECT_VIEW, project())

    assert error.value.status_code == 403
    assert error.value.details["action"] == Action.PROJECT_VIEW.value


def test_unknown_action_falls_back_to_the_default_effect(engine):
    decision = engine.evaluate(OWNER, "project:archive", project())

    assert decision.allowed is False


def test_policy_documents_are_validated():
    with pytest.raises(PolicyConfigurationError):
        PolicyEngine({"policies": []})

    with pytest.raises(PolicyConfigurationError):
        PolicyEngine(
            {
                "policies": [
                    {
                        "id": "broken",
                        "action": "project:view",
                        "resource_type": "project",
                        "conditions": ["condition_that_does_not_exist"],
                    }
                ]
            }
        )

    with pytest.raises(PolicyConfigurationError):
        PolicyEngine(
            {
                "policies": [
                    {
                        "id": "broken",
                        "action": "project:teleport",
                        "resource_type": "project",
                        "conditions": [],
                    }
                ]
            }
        )


def test_explicit_deny_policies_take_precedence():
    engine = PolicyEngine(
        {
            "default_effect": "deny",
            "policies": [
                {
                    "id": "allow-members",
                    "action": "project:view",
                    "resource_type": "project",
                    "effect": "allow",
                    "conditions": ["is_project_member"],
                },
                {
                    "id": "deny-everyone",
                    "action": "project:view",
                    "resource_type": "project",
                    "effect": "deny",
                    "conditions": [],
                },
            ],
        }
    )

    assert not engine.evaluate(MEMBER, Action.PROJECT_VIEW, project()).allowed


def test_policies_are_configurable_without_touching_application_code():
    engine = PolicyEngine(
        {
            "default_effect": "deny",
            "policies": [
                {
                    "id": "allow-project-owner-to-update-any-task",
                    "action": "task:update",
                    "resource_type": "task",
                    "effect": "allow",
                    "conditions": ["is_task_project_owner"],
                }
            ],
        }
    )

    assert engine.evaluate(OWNER, Action.TASK_UPDATE, task(created_by=2)).allowed
