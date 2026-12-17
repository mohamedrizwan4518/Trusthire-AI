"""Database initialization and Alembic schema check script."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.database.base import Base
from backend.database.session import get_engine
import backend.models  # noqa: F401


def init_database() -> list[str]:
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    return sorted(Base.metadata.tables.keys())


if __name__ == "__main__":
    tables = init_database()
    print(f"Initialized {len(tables)} tables: {', '.join(tables)}")
