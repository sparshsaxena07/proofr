"""Idempotent CLI importer for startup/founder CSV seed datasets.

Usage (from proofr/backend):
    .\\.venv\\Scripts\\python.exe -m scripts.import_seed_csv data\\seed_startups.csv
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from app.core.database import dispose_engine, get_session_factory
from app.services.csv_import_service import import_startups_csv


async def _run_import(csv_path: Path) -> int:
    if not csv_path.is_file():
        print(f"Error: CSV file not found at '{csv_path}'.", file=sys.stderr)
        return 1

    content = csv_path.read_bytes()
    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            summary = await import_startups_csv(db, content)
    finally:
        await dispose_engine()

    print(json.dumps(summary.model_dump(mode="json"), indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Idempotently import a startup/founder CSV dataset into Proofr."
    )
    parser.add_argument(
        "csv_path",
        type=Path,
        help="Path to the UTF-8 CSV file containing startup and founder records.",
    )
    args = parser.parse_args()
    return asyncio.run(_run_import(args.csv_path))


if __name__ == "__main__":
    raise SystemExit(main())
