"""Auth domain exceptions."""


class AuthenticationError(Exception):
    """Raised when credentials are invalid or a token cannot be verified."""

    def __init__(self, detail: str = "Invalid credentials") -> None:
        self.detail = detail
        super().__init__(detail)


class AuthorizationError(Exception):
    """Raised when an authenticated user lacks the required role/permission."""

    def __init__(self, detail: str = "Insufficient permissions") -> None:
        self.detail = detail
        super().__init__(detail)


class UserExistsError(Exception):
    """Raised when a registration attempt conflicts with an existing user."""

    def __init__(self, detail: str = "User already exists") -> None:
        self.detail = detail
        super().__init__(detail)
