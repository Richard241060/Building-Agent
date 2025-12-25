"""Neo4j connector for graph-based relationship storage."""
import logging
from typing import Dict, Any, List, Optional
from neo4j import GraphDatabase, Driver
from neo4j.exceptions import ServiceUnavailable, AuthError


logger = logging.getLogger(__name__)


class Neo4jConnector:
    """Neo4j database connector for managing document relationships."""

    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        username: str = "neo4j",
        password: str = "password",
        database: str = "neo4j"
    ):
        """Initialize Neo4j connector.

        Args:
            uri: Neo4j connection URI
            username: Database username
            password: Database password
            database: Database name
        """
        self.uri = uri
        self.username = username
        self.database = database

        self.driver: Optional[Driver] = None

        try:
            self.driver = GraphDatabase.driver(uri, auth=(username, password))
            logger.info(f"Initialized Neo4j connector to {uri}")
        except Exception as e:
            logger.error(f"Failed to initialize Neo4j driver: {e}")
            raise

    def test_connection(self) -> bool:
        """Test database connection.

        Returns:
            True if connection is successful, False otherwise
        """
        if not self.driver:
            return False

        try:
            with self.driver.session(database=self.database) as session:
                result = session.run("RETURN 1 as test")
                return result.single()["test"] == 1
        except (ServiceUnavailable, AuthError) as e:
            logger.error(f"Connection test failed: {e}")
            return False

    def create_document_node(
        self,
        doc_id: str,
        collection: str,
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Create a document node.

        Args:
            doc_id: Document ID
            collection: Collection name
            title: Document title
            metadata: Additional metadata
        """
        with self.driver.session(database=self.database) as session:
            session.execute_write(
                self._create_document_tx,
                doc_id,
                collection,
                title,
                metadata or {}
            )

        logger.debug(f"Created document node: {doc_id}")

    @staticmethod
    def _create_document_tx(tx, doc_id: str, collection: str, title: Optional[str], metadata: Dict[str, Any]):
        """Transaction function to create document node."""
        query = """
        MERGE (d:Document {id: $doc_id})
        SET d.collection = $collection,
            d.title = $title,
            d.metadata = $metadata,
            d.updated_at = datetime()
        """
        tx.run(query, doc_id=doc_id, collection=collection, title=title, metadata=metadata)

    def create_chunk_node(
        self,
        chunk_id: str,
        document_id: str,
        chunk_index: int,
        tokens: int
    ) -> None:
        """Create a chunk node.

        Args:
            chunk_id: Chunk ID
            document_id: Parent document ID
            chunk_index: Chunk index
            tokens: Token count
        """
        with self.driver.session(database=self.database) as session:
            session.execute_write(
                self._create_chunk_tx,
                chunk_id,
                document_id,
                chunk_index,
                tokens
            )

        logger.debug(f"Created chunk node: {chunk_id}")

    @staticmethod
    def _create_chunk_tx(tx, chunk_id: str, document_id: str, chunk_index: int, tokens: int):
        """Transaction function to create chunk node."""
        query = """
        MERGE (c:Chunk {id: $chunk_id})
        SET c.chunk_index = $chunk_index,
            c.tokens = $tokens,
            c.created_at = datetime()
        WITH c
        MATCH (d:Document {id: $document_id})
        MERGE (d)-[:HAS_CHUNK]->(c)
        """
        tx.run(query, chunk_id=chunk_id, document_id=document_id, chunk_index=chunk_index, tokens=tokens)

    def create_relationship(
        self,
        from_id: str,
        to_id: str,
        relationship_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> None:
        """Create a relationship between two nodes.

        Args:
            from_id: Source node ID
            to_id: Target node ID
            relationship_type: Type of relationship
            properties: Optional relationship properties
        """
        with self.driver.session(database=self.database) as session:
            session.execute_write(
                self._create_relationship_tx,
                from_id,
                to_id,
                relationship_type,
                properties or {}
            )

        logger.debug(f"Created relationship: {from_id} -{relationship_type}-> {to_id}")

    @staticmethod
    def _create_relationship_tx(tx, from_id: str, to_id: str, rel_type: str, properties: Dict[str, Any]):
        """Transaction function to create relationship."""
        query = f"""
        MATCH (a {{id: $from_id}})
        MATCH (b {{id: $to_id}})
        MERGE (a)-[r:{rel_type}]->(b)
        SET r += $properties
        """
        tx.run(query, from_id=from_id, to_id=to_id, properties=properties)

    def execute_query(self, query: str, parameters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Execute a Cypher query.

        Args:
            query: Cypher query string
            parameters: Query parameters

        Returns:
            List of result records as dictionaries
        """
        with self.driver.session(database=self.database) as session:
            result = session.run(query, parameters or {})
            return [dict(record) for record in result]

    def get_document_chunks(self, doc_id: str) -> List[Dict[str, Any]]:
        """Get all chunks for a document.

        Args:
            doc_id: Document ID

        Returns:
            List of chunk nodes
        """
        query = """
        MATCH (d:Document {id: $doc_id})-[:HAS_CHUNK]->(c:Chunk)
        RETURN c
        ORDER BY c.chunk_index
        """
        return self.execute_query(query, {"doc_id": doc_id})

    def get_related_documents(
        self,
        doc_id: str,
        relationship_type: Optional[str] = None,
        max_depth: int = 1
    ) -> List[Dict[str, Any]]:
        """Get documents related to a given document.

        Args:
            doc_id: Source document ID
            relationship_type: Optional relationship type filter
            max_depth: Maximum relationship depth to traverse

        Returns:
            List of related document nodes
        """
        if relationship_type:
            query = f"""
            MATCH (d:Document {{id: $doc_id}})-[:{relationship_type}*1..{max_depth}]-(related:Document)
            RETURN DISTINCT related
            """
        else:
            query = f"""
            MATCH (d:Document {{id: $doc_id}})-[*1..{max_depth}]-(related:Document)
            RETURN DISTINCT related
            """

        return self.execute_query(query, {"doc_id": doc_id})

    def delete_document(self, doc_id: str) -> None:
        """Delete a document and its relationships.

        Args:
            doc_id: Document ID
        """
        query = """
        MATCH (d:Document {id: $doc_id})
        DETACH DELETE d
        """
        self.execute_query(query, {"doc_id": doc_id})
        logger.debug(f"Deleted document node: {doc_id}")

    def delete_chunk(self, chunk_id: str) -> None:
        """Delete a chunk node.

        Args:
            chunk_id: Chunk ID
        """
        query = """
        MATCH (c:Chunk {id: $chunk_id})
        DETACH DELETE c
        """
        self.execute_query(query, {"chunk_id": chunk_id})
        logger.debug(f"Deleted chunk node: {chunk_id}")

    def clear_database(self) -> None:
        """Clear all nodes and relationships (use with caution)."""
        query = "MATCH (n) DETACH DELETE n"
        self.execute_query(query)
        logger.warning("Cleared entire Neo4j database")

    def get_stats(self) -> Dict[str, Any]:
        """Get database statistics.

        Returns:
            Dictionary with node and relationship counts
        """
        queries = {
            "documents": "MATCH (d:Document) RETURN count(d) as count",
            "chunks": "MATCH (c:Chunk) RETURN count(c) as count",
            "relationships": "MATCH ()-[r]->() RETURN count(r) as count"
        }

        stats = {}
        for key, query in queries.items():
            result = self.execute_query(query)
            stats[key] = result[0]["count"] if result else 0

        return stats

    def close(self) -> None:
        """Close database connection."""
        if self.driver:
            self.driver.close()
            logger.debug("Closed Neo4j connection")

    def __del__(self):
        """Cleanup on deletion."""
        self.close()

    def __repr__(self) -> str:
        """String representation of the connector."""
        return f"Neo4jConnector(uri={self.uri}, database={self.database})"