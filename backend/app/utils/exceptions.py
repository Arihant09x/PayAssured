"""Custom domain exceptions mapped cleanly to structured HTTP error responses."""


class DomainError(Exception):
    """Base application domain exception."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        error_code: str = "INVALID_OPERATION",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


class NotFoundError(DomainError):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str = "Resource not found", error_code: str = "NOT_FOUND") -> None:
        super().__init__(message, status_code=404, error_code=error_code)


class ConflictError(DomainError):
    """Raised on uniqueness violations or invalid state transitions."""

    def __init__(self, message: str = "Resource conflict", error_code: str = "CONFLICT") -> None:
        super().__init__(message, status_code=409, error_code=error_code)


class AuthenticationError(DomainError):
    """Raised when credentials or tokens are invalid."""

    def __init__(
        self,
        message: str = "Invalid authentication credentials",
        error_code: str = "AUTHENTICATION_FAILED",
    ) -> None:
        super().__init__(message, status_code=401, error_code=error_code)


class AuthorizationError(DomainError):
    """Raised when the user lacks sufficient role permissions."""

    def __init__(
        self,
        message: str = "Insufficient permissions",
        error_code: str = "FORBIDDEN",
    ) -> None:
        super().__init__(message, status_code=403, error_code=error_code)
