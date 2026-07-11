"""Auth domain enums."""

from enum import StrEnum


class UserRole(StrEnum):
    """Available user roles."""

    ADMIN = "admin"
    TRADER = "trader"
    VIEWER = "viewer"
