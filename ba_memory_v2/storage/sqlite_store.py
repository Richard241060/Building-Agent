"""SQLite-based storage for documents and chunks."""

import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List


logger = logging.getLogger(__name__)


class SQLiteStore:
    """SQLite store for documents and chunks metadata."""

    def __init__(self, db_path: Path):
        """Initialize SQLite store.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.connection: Optional[sqlite3.Connection] = None

        self._connect()
        self._create_tables()

        logger.info(f"Initialized SQLite store at {db_path}")

    def _connect(self) -> None:
        """Establish database connection."""
        try:
            self.connection = sqlite3.connect(str(self.db_path), check_same_thread=False)
            self.connection.row_factory = sqlite3.Row  # Enable dict-like access
            logger.debug("Connected to database")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise

    def _create_tables(self) -> None:
        """Create database tables if they don't exist."""
        cursor = self.connection.cursor()

        # Documents table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                collection TEXT NOT NULL,
                title TEXT,
                content TEXT NOT NULL,
                summary TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                metadata TEXT,
                embedding_ids TEXT
            )
        """)

        # Chunks table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chunks (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                tokens INTEGER NOT NULL,
                start_char INTEGER,
                end_char INTEGER,
                embedding_id TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
            )
        """)

        # Create indices
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_documents_collection ON documents(collection)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_documents_created ON documents(created_at)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_chunks_document ON chunks(document_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_chunks_embedding ON chunks(embedding_id)")

        self.connection.commit()
        logger.debug("Database tables created/verified")

    def add_document(
        self,
        doc_id: str,
        collection: str,
        content: str,
        title: Optional[str] = None,
        summary: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        embedding_ids: Optional[List[str]] = None
    ) -> None:
        """Add a document to the store.

        Args:
            doc_id: Unique document ID
            collection: Collection name
            content: Document content
            title: Optional document title
            summary: Optional document summary
            metadata: Optional metadata dictionary
            embedding_ids: Optional list of embedding IDs
        """
        cursor = self.connection.cursor()

        now = datetime.utcnow().isoformat()

        cursor.execute("""
            INSERT OR REPLACE INTO documents
            (id, collection, title, content, summary, created_at, updated_at, metadata, embedding_ids)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            doc_id,
            collection,
            title,
            content,
            summary,
            now,
            now,
            json.dumps(metadata) if metadata else None,
            json.dumps(embedding_ids) if embedding_ids else None
        ))

        self.connection.commit()
        logger.debug(f"Added document {doc_id} to collection {collection}")

    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Get a document by ID.

        Args:
            doc_id: Document ID

        Returns:
            Document dictionary or None if not found
        """
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM documents WHERE id = ?", (doc_id,))
        row = cursor.fetchone()

        if row is None:
            return None

        return self._row_to_dict(row)

    def update_document(
        self,
        doc_id: str,
        title: Optional[str] = None,
        summary: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Update document metadata.

        Args:
            doc_id: Document ID
            title: New title
            summary: New summary
            metadata: New metadata

        Returns:
            True if document was updated, False if not found
        """
        cursor = self.connection.cursor()

        # Build update query dynamically
        updates = []
        params = []

        if title is not None:
            updates.append("title = ?")
            params.append(title)

        if summary is not None:
            updates.append("summary = ?")
            params.append(summary)

        if metadata is not None:
            updates.append("metadata = ?")
            params.append(json.dumps(metadata))

        if not updates:
            return False

        updates.append("updated_at = ?")
        params.append(datetime.utcnow().isoformat())

        params.append(doc_id)

        query = f"UPDATE documents SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(query, params)
        self.connection.commit()

        return cursor.rowcount > 0

    def delete_document(self, doc_id: str) -> bool:
        """Delete a document and its chunks.

        Args:
            doc_id: Document ID

        Returns:
            True if document was deleted, False if not found
        """
        cursor = self.connection.cursor()

        # Delete chunks first (due to foreign key)
        cursor.execute("DELETE FROM chunks WHERE document_id = ?", (doc_id,))

        # Delete document
        cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        self.connection.commit()

        deleted = cursor.rowcount > 0
        if deleted:
            logger.debug(f"Deleted document {doc_id}")

        return deleted

    def list_documents(
        self,
        collection: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List documents with optional filtering.

        Args:
            collection: Filter by collection
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            List of document dictionaries
        """
        cursor = self.connection.cursor()

        if collection:
            query = "SELECT * FROM documents WHERE collection = ? ORDER BY created_at DESC LIMIT ? OFFSET ?"
            cursor.execute(query, (collection, limit, offset))
        else:
            query = "SELECT * FROM documents ORDER BY created_at DESC LIMIT ? OFFSET ?"
            cursor.execute(query, (limit, offset))

        rows = cursor.fetchall()
        return [self._row_to_dict(row) for row in rows]

    def add_chunk(
        self,
        chunk_id: str,
        document_id: str,
        chunk_index: int,
        content: str,
        tokens: int,
        start_char: int,
        end_char: int,
        embedding_id: Optional[str] = None
    ) -> None:
        """Add a chunk to the store.

        Args:
            chunk_id: Unique chunk ID
            document_id: Parent document ID
            chunk_index: Index of chunk in document
            content: Chunk content
            tokens: Number of tokens
            start_char: Start character position
            end_char: End character position
            embedding_id: Optional embedding ID
        """
        cursor = self.connection.cursor()

        cursor.execute("""
            INSERT OR REPLACE INTO chunks
            (id, document_id, chunk_index, content, tokens, start_char, end_char, embedding_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            chunk_id,
            document_id,
            chunk_index,
            content,
            tokens,
            start_char,
            end_char,
            embedding_id,
            datetime.utcnow().isoformat()
        ))

        self.connection.commit()
        logger.debug(f"Added chunk {chunk_id} for document {document_id}")

    def get_chunk(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        """Get a chunk by ID.

        Args:
            chunk_id: Chunk ID

        Returns:
            Chunk dictionary or None if not found
        """
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM chunks WHERE id = ?", (chunk_id,))
        row = cursor.fetchone()

        if row is None:
            return None

        return self._row_to_dict(row)

    def get_document_chunks(self, document_id: str) -> List[Dict[str, Any]]:
        """Get all chunks for a document.

        Args:
            document_id: Document ID

        Returns:
            List of chunk dictionaries
        """
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT * FROM chunks WHERE document_id = ? ORDER BY chunk_index",
            (document_id,)
        )
        rows = cursor.fetchall()
        return [self._row_to_dict(row) for row in rows]

    def get_chunks_by_embedding_ids(self, embedding_ids: List[str]) -> List[Dict[str, Any]]:
        """Get chunks by their embedding IDs.

        Args:
            embedding_ids: List of embedding IDs

        Returns:
            List of chunk dictionaries
        """
        if not embedding_ids:
            return []

        cursor = self.connection.cursor()
        placeholders = ','.join('?' * len(embedding_ids))
        query = f"SELECT * FROM chunks WHERE embedding_id IN ({placeholders})"
        cursor.execute(query, embedding_ids)
        rows = cursor.fetchall()
        return [self._row_to_dict(row) for row in rows]

    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        """Convert SQLite row to dictionary.

        Args:
            row: SQLite row object

        Returns:
            Dictionary representation
        """
        result = dict(row)

        # Parse JSON fields
        if 'metadata' in result and result['metadata']:
            try:
                result['metadata'] = json.loads(result['metadata'])
            except json.JSONDecodeError:
                result['metadata'] = {}

        if 'embedding_ids' in result and result['embedding_ids']:
            try:
                result['embedding_ids'] = json.loads(result['embedding_ids'])
            except json.JSONDecodeError:
                result['embedding_ids'] = []

        return result

    def get_stats(self) -> Dict[str, Any]:
        """Get database statistics.

        Returns:
            Dictionary with statistics
        """
        cursor = self.connection.cursor()

        cursor.execute("SELECT COUNT(*) as count FROM documents")
        doc_count = cursor.fetchone()['count']

        cursor.execute("SELECT COUNT(*) as count FROM chunks")
        chunk_count = cursor.fetchone()['count']

        cursor.execute("SELECT collection, COUNT(*) as count FROM documents GROUP BY collection")
        collections = {row['collection']: row['count'] for row in cursor.fetchall()}

        return {
            "documents": doc_count,
            "chunks": chunk_count,
            "collections": collections
        }

    def close(self) -> None:
        """Close database connection."""
        if self.connection:
            self.connection.close()
            logger.debug("Closed database connection")

    def __del__(self):
        """Cleanup on deletion."""
        self.close()

    def __repr__(self) -> str:
        """String representation of the store."""
        stats = self.get_stats()
        return f"SQLiteStore(documents={stats['documents']}, chunks={stats['chunks']})"