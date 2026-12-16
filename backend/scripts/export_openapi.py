"""Print the API's OpenAPI schema as JSON, for the frontend's generated client (NFR-6).

Needs no database: the app is built but never started. Run from backend/:
    uv run python scripts/export_openapi.py > openapi.json
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Environment, Settings
from app.main import create_app

# Never connected to; create_app only builds a lazy engine.
_UNUSED_URL = "postgresql+asyncpg://unused@127.0.0.1:1/unused"


def main() -> None:
    settings = Settings(environment=Environment.TEST, database_url=_UNUSED_URL, frontend_dist=None)
    schema = create_app(settings).openapi()
    json.dump(schema, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
