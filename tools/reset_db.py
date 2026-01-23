"""
Reset (empty) the local SQLite database used by the scraper/API.

Usage:
  python tools/reset_db.py
"""

import sys
from pathlib import Path

from sqlalchemy import create_engine, text

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config.settings import DATABASE_URL, DB_PATH
from scraper.models import Base


def main() -> None:
    engine = create_engine(DATABASE_URL, echo=False)

    # Ensure schema exists (safe no-op if already created)
    Base.metadata.create_all(bind=engine)

    # Empty tables (children first to avoid FK issues)
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM price_history"))
        conn.execute(text("DELETE FROM rating_history"))
        conn.execute(text("DELETE FROM products"))

    print(f"OK: database emptied: {DB_PATH}")


if __name__ == "__main__":
    main()

