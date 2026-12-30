import json
from pathlib import Path

from app.main import app

SCHEMA_FILE = Path(__file__).parent.parent / "openapi.json"

if __name__ == "__main__":
    SCHEMA_FILE.write_text(json.dumps(app.openapi(), indent=2) + "\n")
