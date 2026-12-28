"""Regression tests for the desktop startup fail-closed LAN gate.

These source-level tests deliberately keep LAN startup disabled until the
connection dialog, API repository injection and all shared-data GUI paths are
integrated. They do not replace a Tkinter runtime test.
"""
import ast
from pathlib import Path


def _startup_method():
    path = Path(__file__).resolve().parents[1] / "fleet_manager_improved.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    cls = next(
        node for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "FleetManagerImproved"
    )
    return next(
        node for node in cls.body
        if isinstance(node, ast.FunctionDef) and node.name == "__init__"
    )


def _call_names(node):
    names = []
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            func = child.func
            if isinstance(func, ast.Name):
                names.append(func.id)
            elif isinstance(func, ast.Attribute):
                names.append(func.attr)
    return names


def _top_level_statement_index(method, call_name):
    for index, statement in enumerate(method.body):
        if any(
            isinstance(node, ast.Call)
            and (
                (isinstance(node.func, ast.Name) and node.func.id == call_name)
                or (isinstance(node.func, ast.Attribute) and node.func.attr == call_name)
            )
            for node in ast.walk(statement)
        ):
            return index
    raise AssertionError(f"Call {call_name} not found in startup")


def test_startup_checks_gui_mode_before_opening_sqlite_or_local_login():
    method = _startup_method()
    gate_index = _top_level_statement_index(method, "gui_mode_supported")
    assert gate_index < _top_level_statement_index(method, "_setup_database")
    assert gate_index < _top_level_statement_index(method, "_authenticate_user")

def test_lan_gate_shows_warning_destroys_window_and_returns():
    method = _startup_method()
    gate_call = next(
        node for node in ast.walk(method)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "gui_mode_supported"
    )
    gate_if = next(
        node for node in ast.walk(method)
        if isinstance(node, ast.If)
        and any(
            isinstance(child, ast.Call)
            and isinstance(child.func, ast.Name)
            and child.func.id == "gui_mode_supported"
            for child in ast.walk(node.test)
        )
    )
    branch_calls = _call_names(ast.Module(body=gate_if.body, type_ignores=[]))
    assert "showwarning" in branch_calls
    assert "destroy" in branch_calls
    assert any(isinstance(node, ast.Return) for stmt in gate_if.body for node in ast.walk(stmt))
    assert gate_call is not None


def test_startup_does_not_construct_database_before_connection_gate():
    method = _startup_method()
    gate_index = _top_level_statement_index(method, "gui_mode_supported")
    database_index = _top_level_statement_index(method, "_setup_database")
    assert gate_index < database_index
    assert database_index < _top_level_statement_index(method, "_authenticate_user")
