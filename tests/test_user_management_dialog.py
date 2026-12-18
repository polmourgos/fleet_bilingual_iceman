import pytest

from client.user_management_dialog import build_user_changes


def test_build_user_changes_role():
    assert build_user_changes(role="viewer") == {"role": "viewer"}


def test_build_user_changes_active_state():
    assert build_user_changes(active=False) == {"active": False}


def test_build_user_changes_password():
    assert build_user_changes(password="a-long-password") == {"password": "a-long-password"}


def test_build_user_changes_combines_fields():
    assert build_user_changes(role="operator", active=True) == {
        "role": "operator", "active": True,
    }


@pytest.mark.parametrize("role", ["root", "", None])
def test_build_user_changes_rejects_invalid_role(role):
    if role is None:
        assert build_user_changes(active=True) == {"active": True}
    else:
        with pytest.raises(ValueError):
            build_user_changes(role=role)


@pytest.mark.parametrize("password", ["short", ""])
def test_build_user_changes_rejects_short_password(password):
    with pytest.raises(ValueError):
        build_user_changes(password=password)


def test_build_user_changes_rejects_empty_patch():
    with pytest.raises(ValueError):
        build_user_changes()


def test_build_user_changes_rejects_non_boolean_active_value():
    with pytest.raises(ValueError):
        build_user_changes(active="false")
