"""
RAG Database Models for ITPS.
Supports pgvector + BM25 hybrid retrieval with ACL.
"""
from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID, TSVECTOR
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid

Base = declarative_base()


class RAGDocument(Base):
    """RAG document metadata."""
    __tablename__ = 'rag_documents'
    
    doc_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(500), nullable=False)
    source = Column(String(50), nullable=False, index=True)  # 'sop'|'notam'|'weather'|'vendor'|'audit'|'policy'
    
    # Filtering metadata
    icao = Column(String(4), index=True)
    country = Column(String(2), index=True)
    op_type = Column(String(20), index=True)  # 'private'|'charter'|'commercial'
    vendor_kind = Column(String(50), index=True)  # 'ground_handling'|'fuel'|'catering'
    
    # Version and source tracking
    version = Column(String(50))
    url = Column(String(500))
    
    # Access control
    acl_role = Column(String(20), nullable=False, index=True)  # 'ops'|'lead'|'admin'
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    chunks = relationship("RAGChunk", back_populates="document", cascade="all, delete-orphan")


class RAGChunk(Base):
    """RAG document chunks with embeddings."""
    __tablename__ = 'rag_chunks'
    
    chunk_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    doc_id = Column(UUID(as_uuid=True), ForeignKey('rag_documents.doc_id'), nullable=False)
    ordinal = Column(Integer, nullable=False)  # Order within document
    
    # Content
    content = Column(Text, nullable=False)
    page_from = Column(Integer)
    page_to = Column(Integer)
    
    # Inherited filtering metadata (denormalized for performance)
    icao = Column(String(4), index=True)
    country = Column(String(2), index=True)
    op_type = Column(String(20), index=True)
    vendor_kind = Column(String(50), index=True)
    
    # Vector search
    # Note: In real implementation, this would be vector(768) for e5-base embeddings
    # For now, we'll use a placeholder that works with SQLite
    embedding = Column(Text)  # JSON-encoded vector for SQLite compatibility
    
    # Full-text search (BM25)
    # Note: In PostgreSQL, this would be:
    # tsv = Column(TSVECTOR, Computed("to_tsvector('english', coalesce(content,''))"))
    tsv = Column(Text)  # Placeholder for SQLite
    
    # Relationship
    document = relationship("RAGDocument", back_populates="chunks")
    
    # Indexes (would be created in PostgreSQL migration)
    __table_args__ = (
        Index('ix_rag_chunks_filters', 'icao', 'country', 'op_type'),
        Index('ix_rag_chunks_doc_ordinal', 'doc_id', 'ordinal'),
    )


class RAGQuery(Base):
    """RAG query log for evaluation and improvement."""
    __tablename__ = 'rag_queries'
    
    query_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Query details
    question = Column(Text, nullable=False)
    filters = Column(Text)  # JSON-encoded filters
    
    # Results
    answer = Column(Text)
    citations = Column(Text)  # JSON-encoded citations
    confidence = Column(String(10))  # 'high'|'medium'|'low'|'insufficient'
    
    # Retrieved chunks (for evaluation)
    retrieved_chunks = Column(Text)  # JSON-encoded chunk IDs and scores
    
    # User feedback
    user_rating = Column(Integer)  # 1-5 rating
    user_feedback = Column(Text)
    
    # Metadata
    user_id = Column(String(100))
    session_id = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class RAGEvaluation(Base):
    """Golden dataset for RAG evaluation."""
    __tablename__ = 'rag_evaluations'
    
    eval_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Question and expected answer
    question = Column(Text, nullable=False)
    expected_answer = Column(Text, nullable=False)
    expected_doc_ids = Column(Text)  # JSON list of relevant document IDs
    
    # Test metadata
    category = Column(String(50), index=True)  # 'permits'|'weather'|'vendor'|'sop'
    difficulty = Column(String(20))  # 'easy'|'medium'|'hard'
    
    # Filters for this question
    test_filters = Column(Text)  # JSON-encoded filters
    
    # Evaluation results
    last_tested_at = Column(DateTime)
    last_answer = Column(Text)
    last_score = Column(String(20))  # 'pass'|'fail'|'partial'
    
    # Metadata
    created_by = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
