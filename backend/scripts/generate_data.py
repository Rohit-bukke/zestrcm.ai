"""CLI runner to generate and validate synthetic PostgreSQL claims data."""

import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.seed_data import seed_all
from database.validate_data import validate_all

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


def main() -> None:
    print("Seeding synthetic healthcare claims data into PostgreSQL...")
    counts = seed_all()
    for table, count in counts.items():
        print(f"  - {table}: {count:,} rows")

    print("Running data validation checks...")
    ok, errors = validate_all()
    if ok:
        print("Validation PASSED: all counts, PKs, and foreign keys verified.")
    else:
        print("Validation FAILED:")
        for err in errors:
            print(f"  * {err}")
        sys.exit(1)


if __name__ == "__main__":
    main()
