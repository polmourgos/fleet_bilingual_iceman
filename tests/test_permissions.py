import pytest

from client.permissions import UserPermissions, permissions_for_role


def test_admin_can_manage_records_users_and_settings():
    p = permissions_for_role("admin")
    assert p.can_read
    assert p.can_write_records
    assert p.can_manage_users
    assert p.can_manage_system_settings
    p.require_write()
    p.require_admin()


def test_operator_can_write_records_but_not_manage_users_or_settings():
    p = permissions_for_role("operator")
    assert p.can_read
    assert p.can_write_records
    assert not p.can_manage_users
    assert not p.can_manage_system_settings
    p.require_write()
    with pytest.raises(PermissionError):
        p.require_admin()


def test_viewer_is_read_only():
    p = permissions_for_role("viewer")
    assert p.can_read
    assert not p.can_write_records
    assert not p.can_manage_users
    with pytest.raises(PermissionError):
        p.require_write()
    with pytest.raises(PermissionError):
        p.require_admin()


def test_unknown_role_is_rejected():
    with pytest.raises(ValueError):
        UserPermissions("superuser")
