"""
Embedding utilities for RAG system.
Supports multiple models with fallback options.
"""
import os
import json
import numpy as np
from typing import List, Optional, Union
import logging

logger = logging.getLogger(__name__)

# Try to import sentence-transformers
try:
    from sentence_transformers import SentenceTransformer
    HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    HAS_SENTENCE_TRANSFORMERS = False
    logger.warning("sentence-transformers not available, using mock embeddings")


class EmbeddingService:
    """Service for generating text embeddings."""
    
    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or os.getenv('EMBED_MODEL', 'all-MiniLM-L6-v2')
        self.model = None
        self.embedding_dim = 384  # Default for all-MiniLM-L6-v2
        
        self._load_model()
    
    def _load_model(self):
        """Load the embedding model."""
        if not HAS_SENTENCE_TRANSFORMERS:
            logger.warning(f"Using mock embeddings (sentence-transformers not installed)")
            return
        
        try:
            self.model = SentenceTransformer(self.model_name)
            self.embedding_dim = self.model.get_sentence_embedding_dimension()
            logger.info(f"Loaded embedding model: {self.model_name} (dim={self.embedding_dim})")
        except Exception as e:
            logger.error(f"Failed to load embedding model {self.model_name}: {e}")
            self.model = None
    
    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for a list of texts."""
        if not texts:
            return np.array([])
        
        if self.model is None:
            # Return mock embeddings for development/testing
            return self._mock_embeddings(texts)
        
        try:
            # Generate embeddings
            embeddings = self.model.encode(
                texts,
                convert_to_numpy=True,
                normalize_embeddings=True,  # Normalize for cosine similarity
                show_progress_bar=len(texts) > 10
            )
            return embeddings
        except Exception as e:
            logger.error(f"Failed to generate embeddings: {e}")
            return self._mock_embeddings(texts)
    
    def embed_text(self, text: str) -> np.ndarray:
        """Generate embedding for a single text."""
        return self.embed_texts([text])[0]
    
    def _mock_embeddings(self, texts: List[str]) -> np.ndarray:
        """Generate mock embeddings for development/testing."""
        # Create deterministic but varied embeddings based on text hash
        embeddings = []
        
        for text in texts:
            # Use text hash to create deterministic embedding
            hash_val = hash(text.lower().strip())
            
            # Create pseudo-random but deterministic vector
            np.random.seed(abs(hash_val) % (2**32))
            embedding = np.random.normal(0, 1, self.embedding_dim)
            
            # Normalize
            embedding = embedding / np.linalg.norm(embedding)
            embeddings.append(embedding)
        
        return np.array(embeddings)
    
    def cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Calculate cosine similarity between two embeddings."""
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    
    def cosine_similarity_matrix(self, query_embedding: np.ndarray, doc_embeddings: np.ndarray) -> np.ndarray:
        """Calculate cosine similarities between query and multiple documents."""
        if doc_embeddings.size == 0:
            return np.array([])
        
        # Normalize embeddings
        query_norm = query_embedding / np.linalg.norm(query_embedding)
        doc_norms = doc_embeddings / np.linalg.norm(doc_embeddings, axis=1, keepdims=True)
        
        # Calculate similarities
        similarities = np.dot(doc_norms, query_norm)
        return similarities
    
    def encode_embedding_for_db(self, embedding: np.ndarray) -> str:
        """Encode embedding as JSON string for database storage."""
        return json.dumps(embedding.tolist())
    
    def decode_embedding_from_db(self, embedding_str: str) -> np.ndarray:
        """Decode embedding from JSON string."""
        try:
            return np.array(json.loads(embedding_str))
        except (json.JSONDecodeError, ValueError) as e:
            logger.error(f"Failed to decode embedding: {e}")
            return np.zeros(self.embedding_dim)


# Global embedding service instance
_embedding_service = None


def get_embedding_service() -> EmbeddingService:
    """Get global embedding service instance."""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service


def embed_texts(texts: List[str]) -> np.ndarray:
    """Convenience function to embed texts."""
    return get_embedding_service().embed_texts(texts)


def embed_text(text: str) -> np.ndarray:
    """Convenience function to embed single text."""
    return get_embedding_service().embed_text(text)


# Model recommendations by use case
EMBEDDING_MODELS = {
    'fast': 'all-MiniLM-L6-v2',  # 384 dim, fast, good quality
    'balanced': 'all-mpnet-base-v2',  # 768 dim, slower, better quality
    'multilingual': 'paraphrase-multilingual-MiniLM-L12-v2',  # 384 dim, multilingual
    'large': 'all-MiniLM-L12-v2',  # 384 dim, larger model
    'production': 'sentence-transformers/all-MiniLM-L6-v2',  # Explicit model name
}


def get_recommended_model(use_case: str = 'fast') -> str:
    """Get recommended embedding model for use case."""
    return EMBEDDING_MODELS.get(use_case, EMBEDDING_MODELS['fast'])
