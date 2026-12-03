from typing import Any


class ApplicationError(Exception):
    status_code: int = 500
    error_code: str = "internal_error"
    default_message: str = "An unexpected error occurred."

    def __init__(self, message: str | None = None, details: Any = None) -> None:
        self.message = message or self.default_message
        self.details = details
        super().__init__(self.message)


class AuthenticationError(ApplicationError):
    status_code = 401
    error_code = "authentication_failed"
    default_message = "Authentication credentials were missing or invalid."


class PermissionDeniedError(ApplicationError):
    status_code = 403
    error_code = "permission_denied"
    default_message = "You are not allowed to perform this action."


class ResourceNotFoundError(ApplicationError):
    status_code = 404
    error_code = "resource_not_found"
    default_message = "The requested resource was not found."


class ConflictError(ApplicationError):
    status_code = 409
    error_code = "conflict"
    default_message = "The request conflicts with the current state of the resource."


class ValidationFailedError(ApplicationError):
    status_code = 422
    error_code = "validation_failed"
    default_message = "The submitted data is not valid."


class BusinessRuleError(ApplicationError):
    status_code = 422
    error_code = "business_rule_violation"
    default_message = "The operation is not allowed in the current state."
