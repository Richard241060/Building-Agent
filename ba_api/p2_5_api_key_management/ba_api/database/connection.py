"""Database connection management."""
import sqlite3
from typing import Optional
from contextlib import contextmanager
from ba_api.core.config import settings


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