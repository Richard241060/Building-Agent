"""
P1.2 - Conversation Logger (Single Persistent Session)

Lightweight conversation tracking for BA.
Uses ONE persistent session ("ba_main_session") - no multi-session complexity.

Design:
- Single session ID: "ba_main_session" 
- Conversation history never expires
- Thread-safe SQLite access
- Simple search and retrieval
"""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import threading


# Fixed session ID for BA
BA_SESSION_ID = "ba_main_session"


class ConversationLogger:
    """
    Single-session conversation logging system.
    
    Stores all BA conversations in one persistent session.
    No multi-session management needed.
    
    Usage:
        logger = ConversationLogger()
        logger.log_message("user", "Hallo!")
        logger.log_message("assistant", "Hallo! Wie kann ich helfen?")
        
        history = logger.get_history(limit=10)
        results = logger.search("Projekt")
    """
    
    def __init__(self, db_path: str = "conversations.db"):
        """Initialize conversation logger with SQLite."""
        self.db_path = Path(db_path)
        self.session_id = BA_SESSION_ID
        self._lock = threading.Lock()
        self._init_database()
        self._ensure_session()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        return False
    
    def close(self):
        """Close logger (no persistent connection needed)."""
        pass  # SQLite connections are per-operation
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get thread-safe database connection."""
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_database(self):
        """Initialize database schema."""
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                
                # Messages table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS conversations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL DEFAULT 'ba_main_session',
                        timestamp TEXT NOT NULL,
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        model TEXT,
                        metadata TEXT,
                        created_at TEXT NOT NULL
                    )
                """)
                
                # Session metadata table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS sessions (
                        session_id TEXT PRIMARY KEY,
                        started_at TEXT NOT NULL,
                        last_activity TEXT NOT NULL,
                        message_count INTEGER DEFAULT 0
                    )
                """)
                
                # Indexes for fast search
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_timestamp 
                    ON conversations(timestamp)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_role 
                    ON conversations(role)
                """)
                
                conn.commit()
            finally:
                conn.close()
    
    def _ensure_session(self):
        """Ensure the single session exists."""
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                now = datetime.now().isoformat()
                
                cursor.execute("""
                    INSERT OR IGNORE INTO sessions 
                    (session_id, started_at, last_activity, message_count)
                    VALUES (?, ?, ?, 0)
                """, (self.session_id, now, now))
                
                conn.commit()
            finally:
                conn.close()
    
    def start_session(self, session_id: Optional[str] = None) -> str:
        """
        Return the single session ID.
        
        Args:
            session_id: Ignored (kept for compatibility)
            
        Returns:
            Always returns BA_SESSION_ID
        """
        # Always return the single session ID
        return self.session_id
    
    def log_message(
        self,
        role: str,
        content: str,
        model: Optional[str] = None,
        metadata: Optional[Dict] = None,
        session_id: Optional[str] = None  # Ignored, kept for compatibility
    ) -> bool:
        """
        Log a conversation message.
        
        Args:
            role: Message role (user, assistant, system)
            content: Message content
            model: Model used (optional)
            metadata: Additional metadata (optional)
            session_id: Ignored (always uses ba_main_session)
            
        Returns:
            True if logged successfully
        """
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                now = datetime.now().isoformat()
                metadata_json = json.dumps(metadata) if metadata else None
                
                # Insert message
                cursor.execute("""
                    INSERT INTO conversations 
                    (session_id, timestamp, role, content, model, metadata, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (self.session_id, now, role, content, model, metadata_json, now))
                
                # Update session activity
                cursor.execute("""
                    UPDATE sessions 
                    SET last_activity = ?,
                        message_count = message_count + 1
                    WHERE session_id = ?
                """, (now, self.session_id))
                
                conn.commit()
                return True
                
            except Exception as e:
                print(f"[ConversationLogger] Error logging message: {e}")
                return False
                
            finally:
                conn.close()
    
    def get_history(self, limit: Optional[int] = None) -> List[Dict]:
        """
        Get conversation history.
        
        Args:
            limit: Maximum messages to return (None = all)
            
        Returns:
            List of message dicts
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            
            if limit:
                cursor.execute("""
                    SELECT timestamp, role, content, model, metadata
                    FROM conversations
                    WHERE session_id = ?
                    ORDER BY timestamp DESC
                    LIMIT ?
                """, (self.session_id, limit))
            else:
                cursor.execute("""
                    SELECT timestamp, role, content, model, metadata
                    FROM conversations
                    WHERE session_id = ?
                    ORDER BY timestamp ASC
                """, (self.session_id,))
            
            rows = cursor.fetchall()
            
            # Reverse if we used LIMIT (to get chronological order)
            if limit:
                rows = list(reversed(rows))
            
            history = []
            for row in rows:
                metadata = json.loads(row['metadata']) if row['metadata'] else {}
                history.append({
                    "timestamp": row['timestamp'],
                    "role": row['role'],
                    "content": row['content'],
                    "model": row['model'],
                    "metadata": metadata
                })
            
            return history
            
        finally:
            conn.close()
    
    def get_recent_messages(self, limit: int = 10) -> List[Dict]:
        """Get most recent messages."""
        return self.get_history(limit=limit)
    
    def search(self, query: str, limit: int = 20) -> List[Dict]:
        """
        Search conversations by keyword.
        
        Args:
            query: Search term
            limit: Maximum results
            
        Returns:
            List of matching message dicts
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT timestamp, role, content, model
                FROM conversations
                WHERE session_id = ? AND content LIKE ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (self.session_id, f"%{query}%", limit))
            
            rows = cursor.fetchall()
            
            results = []
            for row in rows:
                results.append({
                    "timestamp": row['timestamp'],
                    "role": row['role'],
                    "content": row['content'],
                    "model": row['model']
                })
            
            return results
            
        finally:
            conn.close()
    
    def get_statistics(self) -> Dict:
        """Get conversation statistics."""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            
            # Total messages
            cursor.execute("""
                SELECT COUNT(*) as count FROM conversations
                WHERE session_id = ?
            """, (self.session_id,))
            total_messages = cursor.fetchone()['count']
            
            # Messages by role
            cursor.execute("""
                SELECT role, COUNT(*) as count 
                FROM conversations
                WHERE session_id = ?
                GROUP BY role
            """, (self.session_id,))
            by_role = {row['role']: row['count'] for row in cursor.fetchall()}
            
            # Recent activity (last 7 days)
            cursor.execute("""
                SELECT COUNT(*) as count FROM conversations
                WHERE session_id = ? 
                AND datetime(timestamp) > datetime('now', '-7 days')
            """, (self.session_id,))
            recent = cursor.fetchone()['count']
            
            # Session info
            cursor.execute("""
                SELECT started_at, last_activity 
                FROM sessions 
                WHERE session_id = ?
            """, (self.session_id,))
            session = cursor.fetchone()
            
            return {
                "session_id": self.session_id,
                "total_messages": total_messages,
                "user_messages": by_role.get('user', 0),
                "assistant_messages": by_role.get('assistant', 0),
                "recent_messages_7d": recent,
                "started_at": session['started_at'] if session else None,
                "last_activity": session['last_activity'] if session else None,
                # Legacy fields for compatibility
                "total_sessions": 1,
            }
            
        finally:
            conn.close()
    
    def clear_history(self) -> bool:
        """
        Clear all conversation history.
        
        WARNING: This deletes all messages!
        
        Returns:
            True if cleared successfully
        """
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                
                cursor.execute("""
                    DELETE FROM conversations 
                    WHERE session_id = ?
                """, (self.session_id,))
                
                cursor.execute("""
                    UPDATE sessions 
                    SET message_count = 0,
                        last_activity = ?
                    WHERE session_id = ?
                """, (datetime.now().isoformat(), self.session_id))
                
                conn.commit()
                return True
                
            except Exception as e:
                print(f"[ConversationLogger] Error clearing history: {e}")
                return False
                
            finally:
                conn.close()
    
    # ═══════════════════════════════════════════
    # LEGACY COMPATIBILITY METHODS
    # ═══════════════════════════════════════════
    
    def get_session_history(
        self, 
        session_id: str,  # Ignored
        limit: Optional[int] = None
    ) -> List[Dict]:
        """Legacy method - redirects to get_history()."""
        return self.get_history(limit=limit)
    
    def search_conversations(
        self,
        query: str,
        session_id: Optional[str] = None,  # Ignored
        limit: int = 10
    ) -> List[Dict]:
        """Legacy method - redirects to search()."""
        return self.search(query=query, limit=limit)
    
    def get_recent_sessions(self, limit: int = 10) -> List[Dict]:
        """Legacy method - returns single session info."""
        stats = self.get_statistics()
        return [{
            "session_id": self.session_id,
            "started_at": stats.get('started_at'),
            "last_activity": stats.get('last_activity'),
            "message_count": stats.get('total_messages', 0),
            "summary": "BA Single Persistent Session"
        }]


# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = ['ConversationLogger', 'BA_SESSION_ID']
