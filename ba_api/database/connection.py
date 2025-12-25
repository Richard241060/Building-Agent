"""Database connection management."""
import sqlite3
from typing import Optional
from contextlib import contextmanager
from core.config import settings


class DatabaseConnection:
    """Manages SQLite database connections."""

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize database connection manager.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path or settings.DB_PATH

    @contextmanager
    def get_connection(self):
        """
        Get a database connection context manager.

        Yields:
            sqlite3.Connection object
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()


db_manager = DatabaseConnection()


def init_database():
    """Initialize database schema."""
    from database.models import init_db
    init_db()


def migrate_legacy_key(api_key: str, name: str = "Legacy Key") -> bool:
    """
    Migrate a legacy API key from .env to database.

    Args:
        api_key: The legacy API key
        name: Name for the legacy key

    Returns:
        True if migrated, False if already exists
    """
    from database.crud import migrate_legacy_key as crud_migrate
    return crud_migrate(api_key, name)
