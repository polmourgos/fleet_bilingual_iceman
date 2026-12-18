"""Client-side role helpers for presenting the LAN UI safely.

The server remains authoritative and enforces every permission. These helpers
only control which actions the desktop interface should offer to each role.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class UserPermissions:
    role: str

    def __post_init__(self):
        if self.role not in {"admin", "operator", "viewer"}:
            raise ValueError("Unknown Fleet user role")

    @property
    def can_read(self):
        return True

    @property
    def can_write_records(self):
        return self.role in {"admin", "operator"}

    @property
    def can_manage_users(self):
        return self.role == "admin"

    @property
    def can_manage_system_settings(self):
        return self.role == "admin"

    def require_write(self):
        if not self.can_write_records:
            raise PermissionError("This account has read-only access")

    def require_admin(self):
        if not self.can_manage_users:
            raise PermissionError("Administrator permission is required")


def permissions_for_role(role):
    return UserPermissions(role=role)
