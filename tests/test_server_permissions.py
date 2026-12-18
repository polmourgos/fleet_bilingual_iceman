"""Server-side role enforcement tests."""
import pytest
from fastapi import HTTPException
from server.main import require_roles


@pytest.mark.parametrize("role", ["operator", "viewer"])
def test_admin_only_dependency_rejects_non_admin_roles(role):
    dependency = require_roles("admin")
    with pytest.raises(HTTPException) as error:
        dependency(user={"role": role})
    assert error.value.status_code == 403


def test_admin_only_dependency_accepts_admin_role():
    dependency = require_roles("admin")
    assert dependency(user={"role": "admin"}) == {"role": "admin"}


def test_record_write_dependency_accepts_operator():
    dependency = require_roles("admin", "operator")
    assert dependency(user={"role": "operator"}) == {"role": "operator"}
