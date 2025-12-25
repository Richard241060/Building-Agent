"""CRUD operations for API keys."""
from typing import Optional, List, Dict, Any
from datetime import datetime
from ba_api.database.connection import db_manager
from ba_api.core.security import generate_api_key


def create_api_key(name: str, rate_limit: int = 100) -> Dict[str, Any]:
    """
    Create a new API key.

    Args:
        name: Name/description for the key
        rate_limit: Requests per hour limit

    Returns:
        Dictionary with key details including the full API key
    """
    key_id, api_key = generate_api_key()

    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO api_keys (key_id, api_key, name, rate_limit)
            VALUES (?, ?, ?, ?)
            """,
            (key_id, api_key, name, rate_limit)
        )

        return {
            "key_id": key_id,
            "api_key": api_key,
            "name": name,
            "rate_limit": rate_limit,
            "is_active": True,
            "created_at": datetime.now().isoformat(),
            "total_requests": 0
        }


def get_api_key(api_key: str) -> Optional[Dict[str, Any]]:
    """
    Get API key details by key value.

    Args:
        api_key: The API key to look up

    Returns:
        Dictionary with key details or None if not found
    """
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT key_id, api_key, name, rate_limit, is_active,
                   created_at, last_used_at, total_requests
            FROM api_keys
            WHERE api_key = ?
            """,
            (api_key,)
        )
        row = cursor.fetchone()

        if row:
            return dict(row)
        return None


def get_api_key_by_id(key_id: str) -> Optional[Dict[str, Any]]:
    """
    Get API key details by key_id.

    Args:
        key_id: The key_id to look up

    Returns:
        Dictionary with key details or None if not found
    """
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT key_id, api_key, name, rate_limit, is_active,
                   created_at, last_used_at, total_requests
            FROM api_keys
            WHERE key_id = ?
            """,
            (key_id,)
        )
        row = cursor.fetchone()

        if row:
            return dict(row)
        return None


def list_api_keys() -> List[Dict[str, Any]]:
    """
    List all API keys (without exposing full key values).

    Returns:
        List of dictionaries with key details
    """
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT key_id, name, rate_limit, is_active,
                   created_at, last_used_at, total_requests
            FROM api_keys
            ORDER BY created_at DESC
            """
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def revoke_api_key(key_id: str) -> bool:
    """
    Revoke (deactivate) an API key.

    Args:
        key_id: The key_id to revoke

    Returns:
        True if key was revoked, False if not found
    """
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE api_keys
            SET is_active = 0
            WHERE key_id = ?
            """,
            (key_id,)
        )
        return cursor.rowcount > 0


def update_usage(api_key: str) -> None:
    """
    Update usage statistics for an API key.

    Args:
        api_key: The API key that was used
    """
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE api_keys
            SET total_requests = total_requests + 1,
                last_used_at = CURRENT_TIMESTAMP
            WHERE api_key = ?
            """,
            (api_key,)
        )


def get_usage_stats(api_key: Optional[str] = None) -> Dict[str, Any]:
    """
    Get usage statistics.

    Args:
        api_key: Optional specific key to get stats for

    Returns:
        Dictionary with usage statistics
    """
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()

        if api_key:
            cursor.execute(
                """
                SELECT key_id, name, total_requests, last_used_at
                FROM api_keys
                WHERE api_key = ?
                """,
                (api_key,)
            )
            row = cursor.fetchone()
            if row:
                key_data = dict(row)
                return {
                    "total_requests": key_data["total_requests"],
                    "keys": [key_data],
                }
            return {"total_requests": 0, "keys": []}
        else:
            cursor.execute(
                """
                SELECT key_id, name, total_requests, last_used_at
                FROM api_keys
                ORDER BY total_requests DESC
                """
            )
            rows = cursor.fetchall()
            keys_data = [dict(row) for row in rows]
            total = sum(k["total_requests"] for k in keys_data)
            return {
                "total_requests": total,
                "keys": keys_data,
            }


def migrate_legacy_key(api_key: str, name: str = "Legacy Key") -> bool:
    """
    Migrate a legacy API key from .env to database.

    Args:
        api_key: The legacy API key
        name: Name for the legacy key

    Returns:
        True if migrated, False if already exists
    """
    existing = get_api_key(api_key)
    if existing:
        return False

    key_id, _ = generate_api_key()

    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO api_keys (key_id, api_key, name, rate_limit)
            VALUES (?, ?, ?, ?)
            """,
            (key_id, api_key, name, 1000)  # Higher limit for legacy key
        )
        return True