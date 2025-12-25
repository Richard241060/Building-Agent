"""
BA Memory System - FAISS-based Vector Memory
Simple, robust, Python 3.14 compatible
"""
import faiss
import numpy as np
import pickle
import json
from pathlib import Path
from typing import List, Dict, Optional, Any
from datetime import datetime
from sentence_transformers import SentenceTransformer


class BAMemory:
    """
    FAISS-based memory system for Building Agent.
    
    Features:
    - Vector similarity search
    - Metadata storage
    - Persistence to disk
    - Session management
    """
    
    def __init__(
        self,
        memory_dir: Path = Path("ba_memory"),
        model_name: str = "all-MiniLM-L6-v2",
        embedding_dim: int = 384
    ):
        """
        Initialize BA Memory.
        
        Args:
            memory_dir: Directory for storing memory files
            model_name: Sentence transformer model name
            embedding_dim: Embedding dimension (384 for MiniLM)
        """
        self.memory_dir = Path(memory_dir)
        self.memory_dir.mkdir(exist_ok=True)
        
        self.embedding_dim = embedding_dim
        
        # Initialize sentence transformer
        print(f"[BA Memory] Loading model: {model_name}...")
        self.model = SentenceTransformer(model_name)
        print(f"[BA Memory] Model loaded (dim={embedding_dim})")
        
        # Initialize FAISS index
        self.index = faiss.IndexFlatL2(embedding_dim)
        
        # Document storage
        self.documents: List[Dict[str, Any]] = []
        
        # Paths
        self.index_path = self.memory_dir / "index.faiss"
        self.docs_path = self.memory_dir / "documents.pkl"
        self.metadata_path = self.memory_dir / "metadata.json"
        
        # Load existing memory if available
        self._load()
    
    def store(
        self,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        category: str = "general"
    ) -> int:
        """
        Store content in memory.
        
        Args:
            content: Text content to store
            metadata: Optional metadata dict
            category: Category (code, note, spec, etc.)
            
        Returns:
            Document ID
        """
        # Generate embedding
        embedding = self.model.encode([content], convert_to_numpy=True)
        
        # Add to FAISS index
        self.index.add(embedding)
        
        # Store document
        doc_id = len(self.documents)
        document = {
            'id': doc_id,
            'content': content,
            'category': category,
            'metadata': metadata or {},
            'created_at': datetime.now().isoformat()
        }
        self.documents.append(document)
        
        # Persist
        self._save()
        
        print(f"[BA Memory] Stored document {doc_id} ({category})")
        return doc_id
    
    def recall(
        self,
        query: str,
        top_k: int = 5,
        category: Optional[str] = None,
        similarity_threshold: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        Search memory for relevant content.
        
        Args:
            query: Search query
            top_k: Number of results
            category: Optional category filter
            similarity_threshold: Minimum similarity (lower = more similar in L2)
            
        Returns:
            List of documents with similarity scores
        """
        if self.index.ntotal == 0:
            return []
        
        # Generate query embedding
        query_embedding = self.model.encode([query], convert_to_numpy=True)
        
        # Search
        distances, indices = self.index.search(query_embedding, min(top_k * 2, self.index.ntotal))
        
        # Build results
        results = []
        for distance, idx in zip(distances[0], indices[0]):
            if idx == -1:  # FAISS returns -1 for invalid indices
                continue
            
            doc = self.documents[idx].copy()
            
            # Category filter
            if category and doc['category'] != category:
                continue
            
            # Similarity threshold (L2 distance, lower = more similar)
            if distance > similarity_threshold and similarity_threshold > 0:
                continue
            
            # Add similarity score (convert L2 to similarity: 1 / (1 + distance))
            doc['similarity'] = 1.0 / (1.0 + float(distance))
            doc['distance'] = float(distance)
            
            results.append(doc)
            
            if len(results) >= top_k:
                break
        
        print(f"[BA Memory] Recalled {len(results)} documents for: {query[:50]}...")
        return results
    
    def get_by_id(self, doc_id: int) -> Optional[Dict[str, Any]]:
        """Get document by ID."""
        if 0 <= doc_id < len(self.documents):
            return self.documents[doc_id].copy()
        return None
    
    def get_all(
        self,
        category: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get all documents, optionally filtered.
        
        Args:
            category: Optional category filter
            limit: Optional result limit
            
        Returns:
            List of documents
        """
        docs = self.documents.copy()
        
        if category:
            docs = [d for d in docs if d['category'] == category]
        
        if limit:
            docs = docs[:limit]
        
        return docs
    
    def delete(self, doc_id: int) -> bool:
        """
        Delete document by ID.
        
        Note: FAISS doesn't support deletion, so we rebuild index.
        
        Args:
            doc_id: Document ID
            
        Returns:
            True if deleted
        """
        if doc_id < 0 or doc_id >= len(self.documents):
            return False
        
        # Remove document
        del self.documents[doc_id]
        
        # Rebuild index
        self._rebuild_index()
        
        # Persist
        self._save()
        
        print(f"[BA Memory] Deleted document {doc_id}")
        return True
    
    def clear(self, category: Optional[str] = None):
        """
        Clear all memory or specific category.
        
        Args:
            category: Optional category to clear
        """
        if category:
            # Remove by category
            self.documents = [d for d in self.documents if d['category'] != category]
            self._rebuild_index()
            print(f"[BA Memory] Cleared category: {category}")
        else:
            # Clear everything
            self.index = faiss.IndexFlatL2(self.embedding_dim)
            self.documents = []
            print("[BA Memory] Cleared all memory")
        
        self._save()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get memory statistics."""
        categories = {}
        for doc in self.documents:
            cat = doc['category']
            categories[cat] = categories.get(cat, 0) + 1
        
        return {
            'total_documents': len(self.documents),
            'index_size': self.index.ntotal,
            'categories': categories,
            'embedding_dim': self.embedding_dim,
            'memory_dir': str(self.memory_dir)
        }
    
    def _rebuild_index(self):
        """Rebuild FAISS index from documents."""
        self.index = faiss.IndexFlatL2(self.embedding_dim)
        
        if not self.documents:
            return
        
        # Re-encode all documents
        contents = [d['content'] for d in self.documents]
        embeddings = self.model.encode(contents, convert_to_numpy=True)
        
        # Add to index
        self.index.add(embeddings)
        
        # Update IDs
        for i, doc in enumerate(self.documents):
            doc['id'] = i
        
        print(f"[BA Memory] Rebuilt index with {len(self.documents)} documents")
    
    def _save(self):
        """Persist memory to disk."""
        try:
            # Save FAISS index
            faiss.write_index(self.index, str(self.index_path))
            
            # Save documents
            with open(self.docs_path, 'wb') as f:
                pickle.dump(self.documents, f)
            
            # Save metadata
            metadata = {
                'version': '1.0',
                'embedding_dim': self.embedding_dim,
                'total_docs': len(self.documents),
                'last_saved': datetime.now().isoformat()
            }
            with open(self.metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2)
            
        except Exception as e:
            print(f"[BA Memory] Error saving: {e}")
    
    def _load(self):
        """Load memory from disk."""
        try:
            if not self.index_path.exists():
                print("[BA Memory] No existing memory found, starting fresh")
                return
            
            # Load FAISS index
            self.index = faiss.read_index(str(self.index_path))
            
            # Load documents
            with open(self.docs_path, 'rb') as f:
                self.documents = pickle.load(f)
            
            # Load metadata
            with open(self.metadata_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            
            print(f"[BA Memory] Loaded {len(self.documents)} documents from disk")
            
        except Exception as e:
            print(f"[BA Memory] Error loading: {e}")
            print("[BA Memory] Starting with fresh memory")
            self.index = faiss.IndexFlatL2(self.embedding_dim)
            self.documents = []


# Convenience functions for quick usage
def create_memory(memory_dir: str = "ba_memory") -> BAMemory:
    """Create BA Memory instance."""
    return BAMemory(memory_dir=Path(memory_dir))


def quick_store(content: str, category: str = "general") -> int:
    """Quick store without managing instance."""
    memory = create_memory()
    return memory.store(content, category=category)


def quick_recall(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """Quick recall without managing instance."""
    memory = create_memory()
    return memory.recall(query, top_k=top_k)


if __name__ == "__main__":
    # Test
    print("="*60)
    print("BA Memory System Test")
    print("="*60)
    print()
    
    memory = BAMemory()
    
    # Store test documents
    memory.store(
        "POE has 12 microservices including Gateway, Auth, Config, Logger, AI Router, and RAG",
        category="poe_spec"
    )
    
    memory.store(
        "BA uses Llama 3.1 8B for chat and Qwen 2.5 32B for code generation",
        category="ba_config"
    )
    
    memory.store(
        "PostgreSQL is used as the central database with separate schemas for different services",
        category="poe_spec"
    )
    
    print()
    print("Stored 3 test documents")
    print()
    
    # Test recall
    results = memory.recall("How many services does POE have?", top_k=2)
    
    print("Search Results:")
    for r in results:
        print(f"  [{r['category']}] Similarity: {r['similarity']:.3f}")
        print(f"  {r['content'][:80]}...")
        print()
    
    # Stats
    stats = memory.get_stats()
    print("Memory Stats:")
    for key, val in stats.items():
        print(f"  {key}: {val}")
    
    print()
    print("✅ BA Memory System working!")
