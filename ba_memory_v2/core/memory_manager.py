"""Memory manager orchestrating all components."""

import logging
import uuid
from typing import Optional, Dict, Any, List

from ba_memory_v2.core.config import Config
from ba_memory_v2.embeddings.mpnet_embedder import MPNetEmbedder
from ba_memory_v2.chunking.hybrid_chunker import HybridChunker
from ba_memory_v2.storage.faiss_store import FAISSStore
from ba_memory_v2.storage.sqlite_store import SQLiteStore

# Neo4j is optional
try:
    from ba_memory_v2.storage.neo4j_connector import Neo4jConnector
    NEO4J_AVAILABLE = True
except ImportError:
    Neo4jConnector = None
    NEO4J_AVAILABLE = False


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MemoryManager:
    """Orchestrates all memory components for unified document management."""

    def __init__(self, config: Optional[Config] = None):
        """Initialize memory manager with all components.

        Args:
            config: Configuration object (uses default if None)
        """
        self.config = config or Config()

        logger.info("Initializing Memory Manager...")

        # Initialize embedder
        self.embedder = MPNetEmbedder(
            model_name=self.config.embedding.model_name,
            device=self.config.embedding.device,
            normalize=self.config.embedding.normalize,
            batch_size=self.config.embedding.batch_size
        )

        # Initialize chunker
        self.chunker = HybridChunker(
            chunk_size=self.config.chunking.chunk_size,
            chunk_overlap=self.config.chunking.chunk_overlap,
            separators=self.config.chunking.separators,
            min_chunk_size=self.config.chunking.min_chunk_size
        )

        # Initialize storage backends
        faiss_path = self.config.storage.storage_path / self.config.storage.faiss_index
        self.faiss_store = FAISSStore(
            dimensions=self.config.embedding.dimensions,
            index_path=faiss_path
        )

        # Try to load existing FAISS index
        if faiss_path.exists():
            try:
                self.faiss_store.load()
                logger.info("Loaded existing FAISS index")
            except Exception as e:
                logger.warning(f"Could not load FAISS index: {e}")

        sqlite_path = self.config.storage.storage_path / self.config.storage.sqlite_db
        self.sqlite_store = SQLiteStore(db_path=sqlite_path)

        # Initialize Neo4j connector (optional)
        self.neo4j_connector = None
        
        if NEO4J_AVAILABLE and self.config.neo4j.enabled:
            try:
                self.neo4j_connector = Neo4jConnector(
                    uri=self.config.neo4j.uri,
                    username=self.config.neo4j.username,
                    password=self.config.neo4j.password,
                    database=self.config.neo4j.database
                )

                if self.neo4j_connector.test_connection():
                    logger.info("Neo4j connection successful")
                else:
                    logger.warning("Neo4j connection test failed")
                    self.neo4j_connector = None

            except Exception as e:
                logger.warning(f"Neo4j not available: {e}")
                self.neo4j_connector = None
        else:
            if not NEO4J_AVAILABLE:
                logger.info("Neo4j package not installed (optional)")
            else:
                logger.info("Neo4j disabled in config")

        logger.info("Memory Manager initialized successfully")

    def add_document(
        self,
        content: str,
        collection: str = "documents",
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        doc_id: Optional[str] = None
    ) -> str:
        """Add a document to memory with full processing.

        Args:
            content: Document content
            collection: Collection name
            title: Optional document title
            metadata: Optional metadata
            doc_id: Optional custom document ID

        Returns:
            Document ID
        """
        # Generate document ID if not provided
        if doc_id is None:
            doc_id = f"doc_{uuid.uuid4().hex[:12]}"

        logger.info(f"Adding document {doc_id} to collection {collection}")

        try:
            # Step 1: Chunk the document
            chunks = self.chunker.chunk(content, metadata={"doc_id": doc_id})
            logger.debug(f"Created {len(chunks)} chunks")

            # Step 2: Generate embeddings for chunks
            chunk_contents = [chunk.content for chunk in chunks]
            embeddings = self.embedder.embed(chunk_contents)
            logger.debug(f"Generated {len(embeddings)} embeddings")

            # Step 3: Store embeddings in FAISS
            chunk_ids = []
            for i, chunk in enumerate(chunks):
                chunk_id = f"{doc_id}_chunk_{i}"
                chunk_ids.append(chunk_id)

            self.faiss_store.add(embeddings, chunk_ids)

            # Step 4: Store document in SQLite
            self.sqlite_store.add_document(
                doc_id=doc_id,
                collection=collection,
                content=content,
                title=title,
                metadata=metadata,
                embedding_ids=chunk_ids
            )

            # Step 5: Store chunks in SQLite
            for i, chunk in enumerate(chunks):
                self.sqlite_store.add_chunk(
                    chunk_id=chunk_ids[i],
                    document_id=doc_id,
                    chunk_index=i,
                    content=chunk.content,
                    tokens=chunk.tokens,
                    start_char=chunk.start_char,
                    end_char=chunk.end_char,
                    embedding_id=chunk_ids[i]
                )

            # Step 6: Store in Neo4j (if available)
            if self.neo4j_connector:
                try:
                    self.neo4j_connector.create_document_node(
                        doc_id=doc_id,
                        collection=collection,
                        title=title,
                        metadata=metadata
                    )

                    for i, chunk in enumerate(chunks):
                        self.neo4j_connector.create_chunk_node(
                            chunk_id=chunk_ids[i],
                            document_id=doc_id,
                            chunk_index=i,
                            tokens=chunk.tokens
                        )
                except Exception as e:
                    logger.warning(f"Neo4j storage failed: {e}")

            # Step 7: Save FAISS index
            self.faiss_store.save()

            logger.info(f"Successfully added document {doc_id}")
            return doc_id

        except Exception as e:
            logger.error(f"Failed to add document: {e}")
            raise

    def search(
        self,
        query: str,
        collection: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for relevant documents.

        Args:
            query: Search query
            collection: Optional collection filter
            top_k: Number of results to return

        Returns:
            List of search results with document and chunk information
        """
        logger.info(f"Searching for: {query}")

        try:
            # Step 1: Embed query
            query_embedding = self.embedder.embed(query)

            # Step 2: Search FAISS
            faiss_results = self.faiss_store.search(query_embedding, top_k=top_k * 2)

            # Step 3: Retrieve chunk metadata from SQLite
            chunk_ids = [chunk_id for chunk_id, _ in faiss_results]
            chunks = self.sqlite_store.get_chunks_by_embedding_ids(chunk_ids)

            # Step 4: Get parent documents
            doc_ids = list(set(chunk['document_id'] for chunk in chunks))
            documents = {
                doc_id: self.sqlite_store.get_document(doc_id)
                for doc_id in doc_ids
            }

            # Step 5: Build results
            results = []
            seen_docs = set()

            for chunk_id, score in faiss_results:
                # Find matching chunk
                chunk = next((c for c in chunks if c['embedding_id'] == chunk_id), None)
                if not chunk:
                    continue

                doc_id = chunk['document_id']
                document = documents.get(doc_id)

                if not document:
                    continue

                # Filter by collection if specified
                if collection and document['collection'] != collection:
                    continue

                # Add result (WP 1.6: Format for tools)
                result = {
                    "doc_id": doc_id,  # WP 1.6: Tool compatibility
                    "document_id": doc_id,  # Keep for backward compatibility
                    "content": chunk['content'],  # WP 1.6: Full chunk content
                    "title": document.get('title'),
                    "collection": document['collection'],
                    "chunk_content": chunk['content'],
                    "chunk_index": chunk['chunk_index'],
                    "score": score,
                    "metadata": document.get('metadata', {})
                }

                results.append(result)
                seen_docs.add(doc_id)

                # Stop if we have enough unique documents
                if len(seen_docs) >= top_k:
                    break

            logger.info(f"Found {len(results)} results")
            return results[:top_k]

        except Exception as e:
            logger.error(f"Search failed: {e}")
            raise

    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Get a document by ID.

        Args:
            doc_id: Document ID

        Returns:
            Document dictionary with chunks or None
        """
        document = self.sqlite_store.get_document(doc_id)

        if document:
            chunks = self.sqlite_store.get_document_chunks(doc_id)
            document['chunks'] = chunks

        return document

    def delete_document(self, doc_id: str) -> bool:
        """Delete a document from all stores.

        Args:
            doc_id: Document ID

        Returns:
            True if document was deleted
        """
        logger.info(f"Deleting document {doc_id}")

        try:
            # Delete from SQLite (cascades to chunks)
            deleted = self.sqlite_store.delete_document(doc_id)

            # Delete from Neo4j if available
            if self.neo4j_connector:
                try:
                    self.neo4j_connector.delete_document(doc_id)
                except Exception as e:
                    logger.warning(f"Neo4j deletion failed: {e}")

            # Note: FAISS doesn't support deletion, need to rebuild index
            # For now, we just mark as deleted in metadata

            return deleted

        except Exception as e:
            logger.error(f"Failed to delete document: {e}")
            raise

    def list_documents(
        self,
        collection: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List documents with optional filtering.

        Args:
            collection: Optional collection filter
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            List of documents
        """
        return self.sqlite_store.list_documents(
            collection=collection,
            limit=limit,
            offset=offset
        )

    def get_collections(self) -> List[str]:
        """Get list of available collections.

        Returns:
            List of collection names
        """
        stats = self.sqlite_store.get_stats()
        return list(stats.get('collections', {}).keys())

    def health_check(self) -> Dict[str, Any]:
        """Check health of all components.

        Returns:
            Dictionary with component statuses
        """
        health = {
            "embedder": "ok",
            "chunker": "ok",
            "faiss": "ok",
            "sqlite": "ok",
            "neo4j": "ok"
        }

        try:
            # Test embedder
            self.embedder.embed("test")
        except Exception as e:
            health["embedder"] = f"error: {e}"

        try:
            # Test chunker
            self.chunker.chunk("test")
        except Exception as e:
            health["chunker"] = f"error: {e}"

        try:
            # Check FAISS
            health["faiss_size"] = len(self.faiss_store)
        except Exception as e:
            health["faiss"] = f"error: {e}"

        try:
            # Check SQLite
            stats = self.sqlite_store.get_stats()
            health["sqlite_stats"] = stats
        except Exception as e:
            health["sqlite"] = f"error: {e}"

        try:
            # Check Neo4j
            if self.neo4j_connector:
                if self.neo4j_connector.test_connection():
                    stats = self.neo4j_connector.get_stats()
                    health["neo4j_stats"] = stats
                else:
                    health["neo4j"] = "connection failed"
            else:
                health["neo4j"] = "not initialized"
        except Exception as e:
            health["neo4j"] = f"error: {e}"

        return health

    def close(self) -> None:
        """Close all connections and save state."""
        logger.info("Closing Memory Manager...")

        try:
            self.faiss_store.save()
        except Exception as e:
            logger.error(f"Failed to save FAISS index: {e}")

        self.sqlite_store.close()

        if self.neo4j_connector:
            self.neo4j_connector.close()

        logger.info("Memory Manager closed")

    def __repr__(self) -> str:
        """String representation of the manager."""
        return f"MemoryManager(config={self.config})"
    
    # WP 1.6: API Wrappers for Tool Compatibility
    
    def store_document(self, content: str, collection: str = "documents", 
                      metadata: Optional[Dict[str, Any]] = None) -> str:
        """Wrapper for add_document() to match tool API."""
        return self.add_document(
            content=content,
            collection=collection,
            metadata=metadata
        )
    
    def list_collections(self) -> List[Dict[str, Any]]:
        """Wrapper for get_collections() returning detailed info."""
        collections = self.get_collections()
        result = []
        for coll in collections:
            docs = self.list_documents(collection=coll, limit=1)
            result.append({
                'name': coll,
                'document_count': len(docs),
                'created_at': None  # Not tracked yet
            })
        return result
    
    def delete_collection(self, collection: str) -> bool:
        """Delete all documents in a collection."""
        try:
            docs = self.list_documents(collection=collection)
            for doc in docs:
                self.delete_document(doc['doc_id'])
            return True
        except Exception as e:
            logger.error(f"Failed to delete collection {collection}: {e}")
            return False
    
    def query_graph(self, cypher_query: str, parameters: Optional[Dict[str, Any]] = None):
        """Execute Neo4j Cypher query (if Neo4j available)."""
        if not self.neo4j_connector:
            raise Exception("Neo4j not initialized")
        
        return self.neo4j_connector.execute_query(cypher_query, parameters or {})