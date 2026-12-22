import ast
from pathlib import Path


def _gui_methods():
    path = Path(__file__).resolve().parents[1] / "fleet_manager_improved.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    cls = next(node for node in tree.body
               if isinstance(node, ast.ClassDef) and node.name == "FleetManagerImproved")
    return {node.name: node for node in cls.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}


def test_system_statistics_and_data_cleanup_are_not_silent_placeholders():
    methods = _gui_methods()
    for name in ("_show_system_stats", "_cleanup_old_data"):
        body = methods[name].body
        assert not (len(body) == 1 and isinstance(body[0], ast.Pass))
        assert not any(isinstance(node, ast.Pass) for node in ast.walk(methods[name]))


def test_completed_movement_editing_does_not_silently_claim_to_edit():
    method = _gui_methods()["_edit_completed_movement"]
    assert not any(isinstance(node, ast.Pass) for node in ast.walk(method))
