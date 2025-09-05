"""
RAG Retriever - Hybrid pgvector + BM25 search system.
"""
from typing import Dict, List, Tuple, Any, Optional
from sqlalchemy.orm import Session
import json
import logging
import numpy as np

from app.rag.models import RAGChunk, RAGDocument
from app.rag.embeddings import EmbeddingService

logger = logging.getLogger(__name__)


class RAGRetriever:
    """Hybrid retrieval system combining vector and lexical search."""
    
    def __init__(self, db: Session, embedding_service: EmbeddingService):
        self.db = db
        self.embedding_service = embedding_service
    
    async def search(
        self,
        query: str,
        k: int = 8,
        filters: Dict[str, Any] = None
    ) -> List[Tuple[RAGChunk, Dict[str, float]]]:
        """Hybrid search combining vector similarity and BM25."""
        
        filters = filters or {}
        
        # Generate query embedding
        query_embedding = self.embedding_service.embed_text(query)
        
        # Vector search
        vector_results = await self._vector_search(query_embedding, k * 2, filters)
        
        # BM25 search
        bm25_results = await self._bm25_search(query, k * 2, filters)
        
        # Combine and rerank
        combined_results = self._combine_results(vector_results, bm25_results, k)
        
        return combined_results
    
    async def _vector_search(
        self,
        query_embedding: np.ndarray,
        k: int,
        filters: Dict[str, Any]
    ) -> List[Tuple[RAGChunk, float]]:
        """Vector similarity search."""
        
        # Build query
        query = self.db.query(RAGChunk)
        
        # Apply filters
        query = self._apply_filters(query, filters)
        
        # Get all chunks (in real implementation, would use pgvector)
        chunks = query.all()
        
        if not chunks:
            return []
        
        # Calculate similarities
        similarities = []
        for chunk in chunks:
            if chunk.embedding:
                try:
                    chunk_embedding = self.embedding_service.decode_embedding_from_db(chunk.embedding)
                    similarity = self.embedding_service.cosine_similarity(query_embedding, chunk_embedding)
                    similarities.append((chunk, float(similarity)))
                except Exception as e:
                    logger.warning(f"Failed to decode embedding for chunk {chunk.chunk_id}: {e}")
        
        # Sort by similarity and return top k
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:k]
    
    async def _bm25_search(
        self,
        query: str,
        k: int,
        filters: Dict[str, Any]
    ) -> List[Tuple[RAGChunk, float]]:
        """BM25 lexical search."""
        
        # Build query
        db_query = self.db.query(RAGChunk)
        
        # Apply filters
        db_query = self._apply_filters(db_query, filters)
        
        # Get all chunks
        chunks = db_query.all()
        
        if not chunks:
            return []
        
        # Simple BM25 approximation (in real implementation, would use PostgreSQL's ts_rank)
        query_terms = query.lower().split()
        scored_chunks = []
        
        for chunk in chunks:
            score = self._calculate_bm25_score(chunk.content, query_terms)
            if score > 0:
                scored_chunks.append((chunk, score))
        
        # Sort by BM25 score and return top k
        scored_chunks.sort(key=lambda x: x[1], reverse=True)
        return scored_chunks[:k]
    
    def _calculate_bm25_score(self, content: str, query_terms: List[str]) -> float:
        """Simple BM25 score calculation."""
        
        content_lower = content.lower()
        content_terms = content_lower.split()
        
        if not content_terms:
            return 0.0
        
        # BM25 parameters
        k1 = 1.2
        b = 0.75
        avgdl = 100  # Average document length (approximation)
        
        score = 0.0
        doc_len = len(content_terms)
        
        for term in query_terms:
            # Term frequency
            tf = content_terms.count(term)
            if tf == 0:
                continue
            
            # IDF approximation (would be calculated from corpus in real implementation)
            idf = 2.0  # Simplified
            
            # BM25 formula
            numerator = tf * (k1 + 1)
            denominator = tf + k1 * (1 - b + b * (doc_len / avgdl))
            
            score += idf * (numerator / denominator)
        
        return score
    
    def _combine_results(
        self,
        vector_results: List[Tuple[RAGChunk, float]],
        bm25_results: List[Tuple[RAGChunk, float]],
        k: int
    ) -> List[Tuple[RAGChunk, Dict[str, float]]]:
        """Combine vector and BM25 results using Reciprocal Rank Fusion."""
        
        # Create score dictionaries
        vector_scores = {str(chunk.chunk_id): score for chunk, score in vector_results}
        bm25_scores = {str(chunk.chunk_id): score for chunk, score in bm25_results}
        
        # Get all unique chunks
        all_chunks = {}
        for chunk, score in vector_results + bm25_results:
            all_chunks[str(chunk.chunk_id)] = chunk
        
        # Calculate RRF scores
        rrf_scores = []
        
        for chunk_id, chunk in all_chunks.items():
            # RRF formula: 1/(rank + k) where k=60 is common
            rrf_k = 60
            
            vector_rank = None
            bm25_rank = None
            
            # Find ranks
            for i, (c, _) in enumerate(vector_results):
                if str(c.chunk_id) == chunk_id:
                    vector_rank = i + 1
                    break
            
            for i, (c, _) in enumerate(bm25_results):
                if str(c.chunk_id) == chunk_id:
                    bm25_rank = i + 1
                    break
            
            # Calculate RRF score
            rrf_score = 0.0
            if vector_rank:
                rrf_score += 1.0 / (vector_rank + rrf_k)
            if bm25_rank:
                rrf_score += 1.0 / (bm25_rank + rrf_k)
            
            # Prepare score dictionary
            scores = {
                'similarity': vector_scores.get(chunk_id, 0.0),
                'bm25': bm25_scores.get(chunk_id, 0.0),
                'rrf': rrf_score,
                'final': rrf_score
            }
            
            rrf_scores.append((chunk, scores))
        
        # Sort by RRF score and return top k
        rrf_scores.sort(key=lambda x: x[1]['final'], reverse=True)
        return rrf_scores[:k]
    
    def _apply_filters(self, query, filters: Dict[str, Any]):
        """Apply filters to database query."""
        
        if filters.get('icao'):
            query = query.filter(RAGChunk.icao == filters['icao'])
        
        if filters.get('country'):
            query = query.filter(RAGChunk.country == filters['country'])
        
        if filters.get('op_type'):
            query = query.filter(RAGChunk.op_type == filters['op_type'])
        
        if filters.get('vendor_kind'):
            query = query.filter(RAGChunk.vendor_kind == filters['vendor_kind'])
        
        if filters.get('source'):
            # Join with document to filter by source
            query = query.join(RAGDocument).filter(RAGDocument.source == filters['source'])
        
        if filters.get('acl_role'):
            # Join with document to filter by ACL role
            query = query.join(RAGDocument)
            # Simple ACL: ops can see ops+lead+admin, lead can see lead+admin, admin sees all
            role = filters['acl_role']
            if role == 'ops':
                query = query.filter(RAGDocument.acl_role.in_(['ops', 'lead', 'admin']))
            elif role == 'lead':
                query = query.filter(RAGDocument.acl_role.in_(['lead', 'admin']))
            # admin sees everything (no additional filter)
        
        return query
