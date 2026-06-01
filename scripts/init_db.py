"""Create the SQLite database and seed sample data."""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.config import DATABASE_PATH  # noqa: E402
from app.database.initializer import initialize_database  # noqa: E402


def main() -> None:
    initialize_database()
    print(f"Database initialized: {DATABASE_PATH}")


if __name__ == "__main__":
    main()
