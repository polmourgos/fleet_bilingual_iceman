"""Validation and authorization coverage for administrator user management."""
import pytest
from pydantic import ValidationError

from server.schemas import AdminUserCreate, AdminUserUpdate
from server.main import require_roles


def test_admin_user_create_validates_role_and_password_length():
    user = AdminUserCreate(username=" operator ", password="long-enough-password", role="viewer")
    assert user.username == "operator"
    assert user.role == "viewer"


@pytest.mark.parametrize("payload", [
    {"username": "name", "password": "short", "role": "operator"},
    {"username": "name", "password": "long-enough-password", "role": "root"},
    {"username": "   ", "password": "long-enough-password", "role": "admin"},
])
def test_admin_user_create_rejects_invalid_values(payload):
    with pytest.raises(ValidationError):
        AdminUserCreate(**payload)


def test_admin_user_update_requires_at_least_one_change():
    with pytest.raises(ValidationError):
        AdminUserUpdate()


def test_admin_user_update_accepts_role_active_and_password_changes():
    update = AdminUserUpdate(role="viewer", active=False, password="another-long-password")
    assert update.role == "viewer"
    assert update.active is False


@pytest.mark.parametrize("role", ["operator", "viewer"])
def test_user_management_dependency_rejects_non_admin(role):
    dependency = require_roles("admin")
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as error:
        dependency(user={"role": role})
    assert error.value.status_code == 403
