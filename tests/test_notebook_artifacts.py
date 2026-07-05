import json
from pathlib import Path

NOTEBOOK_PATH = Path("notebooks/01_portfolio_walkthrough.ipynb")


def test_portfolio_walkthrough_notebook_is_valid_and_output_free():
    notebook = json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))

    assert notebook["nbformat"] == 4
    assert notebook["cells"]
    assert any(
        cell["cell_type"] == "markdown"
        and "Urban Commerce Intelligence Platform Walkthrough" in "".join(cell["source"])
        for cell in notebook["cells"]
    )
    assert any(
        cell["cell_type"] == "code" and "load_named_queries" in "".join(cell["source"])
        for cell in notebook["cells"]
    )
    assert all(not cell.get("outputs") for cell in notebook["cells"] if cell["cell_type"] == "code")
