"""Regression tests for LAN session cleanup safety."""
import ast
from pathlib import Path


def test_lan_session_cleanup_clears_local_state_before_network_logout():
    source = Path("fleet_manager_improved.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    method = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "_clear_lan_session"
    )

    assignments = [
        node.targets[0].attr
        for node in method.body
        if isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Attribute)
        and isinstance(node.targets[0].value, ast.Name)
        and node.targets[0].value.id == "self"
    ]
    assert assignments.index("api_client") < assignments.index("permissions")
    assert assignments.index("sync_monitor") < assignments.index("permissions")

    logout_calls = [
        node for node in ast.walk(method)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "logout"
    ]
    assert len(logout_calls) == 1
    assert any(isinstance(node, ast.Try) for node in ast.walk(method))


def test_lan_session_cleanup_handles_sync_stop_failure():
    source = Path("fleet_manager_improved.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    method = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "_clear_lan_session"
    )
    stop_calls = [
        node for node in ast.walk(method)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "stop"
    ]
    assert len(stop_calls) == 1
    assert any(isinstance(node, ast.Try) for node in ast.walk(method))


def test_on_close_exception_path_attempts_lan_session_cleanup():
    source = Path("fleet_manager_improved.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    method = next(
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "_on_close"
    )
    try_nodes = [node for node in ast.walk(method) if isinstance(node, ast.Try)]
    assert try_nodes
    assert any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "_clear_lan_session"
        for try_node in try_nodes
        for handler in try_node.handlers
        for node in ast.walk(handler)
    )
