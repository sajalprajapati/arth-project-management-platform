from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from app.authorization.actions import Action, ResourceType
from app.authorization.authorization_errors import (
    AuthorizationDeniedError,
    PolicyConfigurationError,
)
from app.authorization.project_policies import PROJECT_CONDITION_MESSAGES, PROJECT_CONDITIONS
from app.authorization.resources import (
    AuthorizationResource,
    AuthorizationSubject,
    subject_from_user,
)
from app.authorization.task_policies import TASK_CONDITION_MESSAGES, TASK_CONDITIONS
from app.core.config import settings
from app.core.logging_config import get_logger
from app.models.user import User

logger = get_logger("authorization")

CONDITION_REGISTRY = {**PROJECT_CONDITIONS, **TASK_CONDITIONS}
CONDITION_MESSAGES = {**PROJECT_CONDITION_MESSAGES, **TASK_CONDITION_MESSAGES}

EFFECT_ALLOW = "allow"
EFFECT_DENY = "deny"


@dataclass(frozen=True)
class Policy:
    id: str
    action: str
    resource_type: str
    effect: str
    conditions: tuple[str, ...]
    description: str = ""


@dataclass(frozen=True)
class Decision:
    allowed: bool
    action: str
    resource_type: str
    resource_id: int | None = None
    policy_id: str | None = None
    failed_conditions: tuple[str, ...] = field(default_factory=tuple)

    @property
    def reasons(self) -> list[str]:
        return [
            CONDITION_MESSAGES.get(name, f"Condition '{name}' was not satisfied.")
            for name in self.failed_conditions
        ]

    @property
    def reason(self) -> str:
        reasons = self.reasons
        if not reasons:
            return "No policy grants this action."
        return " ".join(reasons)


class PolicyEngine:
    def __init__(self, document: dict[str, Any]) -> None:
        self.default_effect = str(document.get("default_effect", EFFECT_DENY)).lower()
        if self.default_effect not in {EFFECT_ALLOW, EFFECT_DENY}:
            raise PolicyConfigurationError(
                f"Unsupported default_effect '{self.default_effect}' in policy document."
            )
        self.policies = self._parse_policies(document.get("policies") or [])
        self._index: dict[tuple[str, str], list[Policy]] = {}
        for policy in self.policies:
            self._index.setdefault((policy.action, policy.resource_type), []).append(policy)

    @staticmethod
    def _parse_policies(raw_policies: Any) -> tuple[Policy, ...]:
        if not isinstance(raw_policies, list) or not raw_policies:
            raise PolicyConfigurationError("The policy document does not define any policies.")

        known_actions = {item.value for item in Action}
        known_resource_types = {item.value for item in ResourceType}
        parsed: list[Policy] = []

        for entry in raw_policies:
            if not isinstance(entry, dict):
                raise PolicyConfigurationError("Each policy entry must be a mapping.")

            policy_id = str(entry.get("id") or "").strip()
            action = str(entry.get("action") or "").strip()
            resource_type = str(entry.get("resource_type") or "").strip()
            effect = str(entry.get("effect") or EFFECT_ALLOW).strip().lower()
            conditions = entry.get("conditions") or []

            if not policy_id:
                raise PolicyConfigurationError("A policy is missing its 'id'.")
            if action not in known_actions:
                raise PolicyConfigurationError(
                    f"Policy '{policy_id}' refers to unknown action '{action}'."
                )
            if resource_type not in known_resource_types:
                raise PolicyConfigurationError(
                    f"Policy '{policy_id}' refers to unknown resource type '{resource_type}'."
                )
            if effect not in {EFFECT_ALLOW, EFFECT_DENY}:
                raise PolicyConfigurationError(
                    f"Policy '{policy_id}' has unsupported effect '{effect}'."
                )
            if not isinstance(conditions, list):
                raise PolicyConfigurationError(
                    f"Policy '{policy_id}' must define 'conditions' as a list."
                )

            for condition_name in conditions:
                if condition_name not in CONDITION_REGISTRY:
                    raise PolicyConfigurationError(
                        f"Policy '{policy_id}' refers to unknown condition '{condition_name}'."
                    )

            parsed.append(
                Policy(
                    id=policy_id,
                    action=action,
                    resource_type=resource_type,
                    effect=effect,
                    conditions=tuple(conditions),
                    description=str(entry.get("description") or ""),
                )
            )

        return tuple(parsed)

    @classmethod
    def from_file(cls, path: Path) -> "PolicyEngine":
        if not path.exists():
            raise PolicyConfigurationError(f"Policy file was not found at '{path}'.")
        with path.open("r", encoding="utf-8") as handle:
            document = yaml.safe_load(handle) or {}
        if not isinstance(document, dict):
            raise PolicyConfigurationError("The policy document must be a mapping at the top level.")
        return cls(document)

    def policies_for(self, action: str, resource_type: str) -> list[Policy]:
        return self._index.get((action, resource_type), [])

    def _evaluate_conditions(
        self, policy: Policy, subject: AuthorizationSubject, resource: AuthorizationResource
    ) -> tuple[str, ...]:
        failed: list[str] = []
        for condition_name in policy.conditions:
            condition = CONDITION_REGISTRY[condition_name]
            if not condition(subject, resource):
                failed.append(condition_name)
        return tuple(failed)

    def evaluate(
        self,
        subject: AuthorizationSubject,
        action: Action | str,
        resource: AuthorizationResource,
    ) -> Decision:
        action_value = action.value if isinstance(action, Action) else str(action)
        candidates = self.policies_for(action_value, resource.type)

        if not candidates:
            allowed = self.default_effect == EFFECT_ALLOW
            return Decision(
                allowed=allowed,
                action=action_value,
                resource_type=resource.type,
                resource_id=resource.id,
                policy_id=None,
            )

        for policy in (item for item in candidates if item.effect == EFFECT_DENY):
            if not self._evaluate_conditions(policy, subject, resource):
                return Decision(
                    allowed=False,
                    action=action_value,
                    resource_type=resource.type,
                    resource_id=resource.id,
                    policy_id=policy.id,
                )

        allow_policies = [item for item in candidates if item.effect == EFFECT_ALLOW]
        collected_failures: list[str] = []

        for policy in allow_policies:
            failed = self._evaluate_conditions(policy, subject, resource)
            if not failed:
                return Decision(
                    allowed=True,
                    action=action_value,
                    resource_type=resource.type,
                    resource_id=resource.id,
                    policy_id=policy.id,
                )
            for condition_name in failed:
                if condition_name not in collected_failures:
                    collected_failures.append(condition_name)

        return Decision(
            allowed=False,
            action=action_value,
            resource_type=resource.type,
            resource_id=resource.id,
            policy_id=None,
            failed_conditions=tuple(collected_failures),
        )

    def authorize(
        self,
        user: User | AuthorizationSubject,
        action: Action | str,
        resource: AuthorizationResource,
    ) -> Decision:
        subject = user if isinstance(user, AuthorizationSubject) else subject_from_user(user)
        decision = self.evaluate(subject, action, resource)

        if not decision.allowed:
            logger.info(
                "authorization denied | subject=%s action=%s resource=%s:%s reasons=%s",
                subject.id,
                decision.action,
                decision.resource_type,
                decision.resource_id,
                ",".join(decision.failed_conditions) or "no_matching_policy",
            )
            raise AuthorizationDeniedError(
                message=decision.reason,
                details={
                    "action": decision.action,
                    "resource_type": decision.resource_type,
                    "resource_id": decision.resource_id,
                    "failed_conditions": list(decision.failed_conditions),
                },
            )

        return decision


@lru_cache
def get_policy_engine() -> PolicyEngine:
    engine = PolicyEngine.from_file(settings.policy_file_path)
    logger.info("loaded %d authorization policies", len(engine.policies))
    return engine


def authorize(
    user: User | AuthorizationSubject,
    action: Action | str,
    resource: AuthorizationResource,
) -> Decision:
    return get_policy_engine().authorize(user, action, resource)


def check(
    user: User | AuthorizationSubject,
    action: Action | str,
    resource: AuthorizationResource,
) -> Decision:
    subject = user if isinstance(user, AuthorizationSubject) else subject_from_user(user)
    return get_policy_engine().evaluate(subject, action, resource)
