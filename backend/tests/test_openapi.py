import json
from pathlib import Path

from app.main import app


def test_the_exported_schema_matches_the_api():
    """The mobile types come from this file, so an old export would hide a breaking change."""
    exported = json.loads((Path(__file__).parent.parent / "openapi.json").read_text())
    assert exported == app.openapi(), "Run: uv run python -m scripts.export_openapi"
