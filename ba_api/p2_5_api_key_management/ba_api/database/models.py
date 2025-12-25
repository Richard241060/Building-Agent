"""Database schema and initialization."""
from ba_api.database.connection import db_manager


def init_db() -> None:
    """Initialize database and create tables if they don't exist."""
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS api_keys (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key_id TEXT UNIQUE NOT NULL,
        api_key TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        rate_limit INTEGER NOT NULL,
        is_active BOOLEAN DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_used_at TIMESTAMP,
        total_requests INTEGER DEFAULT 0
    );
    """

    create_index_sql = """
    CREATE INDEX IF NOT EXISTS idx_api_key ON api_keys(api_key);
    CREATE INDEX IF NOT EXISTS idx_key_id ON api_keys(key_id);
    CREATE INDEX IF NOT EXISTS idx_is_active ON api_keys(is_active);
    """

    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(create_table_sql)
        cursor.executescript(create_index_sql)