"""Role-based access control definitions and permission utilities."""

from enum import StrEnum


class UserRole(StrEnum):
    """Application user roles in descending privilege order."""

    ADMIN = "admin"
    MANAGER = "manager"
    VIEWER = "viewer"


ROLE_HIERARCHY: dict[UserRole, int] = {
    UserRole.ADMIN: 3,
    UserRole.MANAGER: 2,
    UserRole.VIEWER: 1,
}


def has_required_role(user_role: str, allowed_roles: tuple[UserRole, ...]) -> bool:
    """Return True if the user's role is permitted."""
    try:
        normalized = UserRole(user_role)
    except ValueError:
        return False
    return normalized in allowed_roles
