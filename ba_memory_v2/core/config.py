"""
BA Memory V2 Configuration
"""

from pathlib import Path
from typing import Optional

# Base paths
BA_PATH = Path("E:/Building_Agent")
MEMORY_DATA_PATH = BA_PATH / "ba_memory_v2" / "data"

MEMORY_CONFIG = {
    # Embedding Configuration
    'embedding_model': 'sentence-transformers/all-mpnet-base-v2',
    'dimensions': 768,
    
    # Chunking Configuration
    'chunk_size': 500,
    'chunk_overlap': 50,
    'strategy': 'hybrid',
    
    # Storage Configuration
    'storage_path': str(MEMORY_DATA_PATH),
    'vector_db': 'faiss',
    'metadata_db': 'sqlite',
    'knowledge_graph': 'neo4j',
    
    # Neo4j Configuration
    'neo4j': {
        'enabled': False,  # Deaktiviert - Neo4j Desktop crasht (18.12.2025)
        'uri': 'neo4j://127.0.0.1:7687',
        'user': 'neo4j',
        'password': 'neo4j',
        'database': 'neo4j',
        'encrypted': False
    },
    
    # Collection Configuration
    'collections': {
        'conversations': {
            'retention_days': 90,
            'auto_cleanup': True
        },
        'documents': {
            'retention_days': None,
            'verification': True
        }
    }
}

def get_config():
    """Get memory configuration"""
    return MEMORY_CONFIG


# WP 1.6: Config class for MemoryManager compatibility
class ConfigSection:
    """Helper class for nested config access."""
    def __init__(self, data: dict):
        self._data = data
    
    def __getattr__(self, name):
        if name.startswith('_'):
            return super().__getattribute__(name)
        
        value = self._data.get(name)
        if isinstance(value, dict):
            return ConfigSection(value)
        return value


class Config:
    """
    Configuration class for BA Memory V2.
    
    Provides attribute-style access to configuration:
    - config.embedding.model_name
    - config.chunking.chunk_size
    - config.storage.storage_path
    - config.neo4j.uri
    """
    
    def __init__(self, config_dict: Optional[dict] = None):
        """Initialize config from dictionary."""
        self._config = config_dict or MEMORY_CONFIG
        
        # Embedding config
        self.embedding = ConfigSection({
            'model_name': self._config.get('embedding_model'),
            'dimensions': self._config.get('dimensions', 768),
            'device': 'cpu',  # Default to CPU
            'normalize': True,
            'batch_size': 32
        })
        
        # Chunking config
        self.chunking = ConfigSection({
            'chunk_size': self._config.get('chunk_size', 500),
            'chunk_overlap': self._config.get('chunk_overlap', 50),
            'strategy': self._config.get('strategy', 'hybrid'),
            'separators': ['\n\n', '\n', '.', ',', ';'],
            'min_chunk_size': 50
        })
        
        # Storage config
        storage_path = Path(self._config.get('storage_path', str(MEMORY_DATA_PATH)))
        storage_path.mkdir(parents=True, exist_ok=True)
        
        self.storage = ConfigSection({
            'storage_path': storage_path,
            'faiss_index': 'memory.faiss',
            'sqlite_db': 'memory.db',
            'vector_db': self._config.get('vector_db', 'faiss'),
            'metadata_db': self._config.get('metadata_db', 'sqlite')
        })
        
        # Neo4j config
        neo4j_config = self._config.get('neo4j', {})
        self.neo4j = ConfigSection({
            'enabled': neo4j_config.get('enabled', False),  # WP 1.6: Default False (optional)
            'uri': neo4j_config.get('uri', 'bolt://localhost:7687'),
            'username': neo4j_config.get('user', 'neo4j'),
            'password': neo4j_config.get('password', 'neo4j'),
            'database': neo4j_config.get('database', 'neo4j'),
            'encrypted': neo4j_config.get('encrypted', False)
        })
    
    def __repr__(self):
        return f"Config(embedding_model={self.embedding.model_name}, storage_path={self.storage.storage_path})"