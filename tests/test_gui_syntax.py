import ast
from pathlib import Path


def test_main_tkinter_gui_has_valid_python_syntax():
    source = Path(__file__).resolve().parents[1] / "fleet_manager_improved.py"
    ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
