from app.core.exceptions import ApplicationError, BusinessRuleError, PermissionDeniedError


class AuthorizationDeniedError(PermissionDeniedError):
    error_code = "authorization_denied"
    default_message = "You are not allowed to perform this action on this resource."


class TaskCompletionNotAllowedError(BusinessRuleError):
    error_code = "task_completion_not_allowed"
    default_message = "This task does not satisfy the requirements to be marked as Completed."


class PolicyConfigurationError(ApplicationError):
    error_code = "policy_configuration_error"
    default_message = "The authorization policy configuration is invalid."
