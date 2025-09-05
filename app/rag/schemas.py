"""
RAG Pydantic schemas for API requests and responses.
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class RAGSource(str, Enum):
    """RAG document sources."""
    SOP = "sop"
    NOTAM = "notam"
    WEATHER = "weather"
    VENDOR = "vendor"
    AUDIT = "audit"
    POLICY = "policy"
    TRIP_PACK = "trip_pack"


class ACLRole(str, Enum):
    """Access control roles."""
    OPS = "ops"
    LEAD = "lead"
    ADMIN = "admin"


class ConfidenceLevel(str, Enum):
    """Confidence levels for RAG answers."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INSUFFICIENT = "insufficient"


class RAGFilters(BaseModel):
    """Filters for RAG retrieval."""
    icao: Optional[str] = Field(None, max_length=4, description="Airport ICAO code")
    country: Optional[str] = Field(None, max_length=2, description="Country code")
    op_type: Optional[str] = Field(None, description="Operation type")
    vendor_kind: Optional[str] = Field(None, description="Vendor type")
    source: Optional[RAGSource] = Field(None, description="Document source")
    acl_role: Optional[ACLRole] = Field(ACLRole.OPS, description="Access control role")


class RAGCitation(BaseModel):
    """Citation for RAG answer."""
    doc_id: str
    title: str
    source: RAGSource
    page_from: Optional[int] = None
    page_to: Optional[int] = None
    url: Optional[str] = None
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)


class RAGAskRequest(BaseModel):
    """Request for RAG Q&A."""
    question: str = Field(..., min_length=5, max_length=1000)
    filters: Optional[RAGFilters] = None
    k: int = Field(8, ge=1, le=20, description="Number of chunks to retrieve")
    user_id: Optional[str] = None
    session_id: Optional[str] = None


class RAGAskResponse(BaseModel):
    """Response for RAG Q&A."""
    answer: str
    citations: List[RAGCitation]
    confidence: ConfidenceLevel
    used_docs: List[str]  # Document IDs used
    query_id: str
    retrieved_chunks: Optional[int] = None  # Number of chunks retrieved
    processing_time_ms: Optional[int] = None


class RAGAdvisoryRequest(BaseModel):
    """Request for RAG weather/NOTAM advisory."""
    icao: str = Field(..., min_length=4, max_length=4)
    eta_utc: datetime
    window_minutes: int = Field(60, ge=15, le=240)
    include_weather: bool = True
    include_notams: bool = True
    user_id: Optional[str] = None


class RAGAdvisoryResponse(BaseModel):
    """Response for RAG advisory."""
    icao: str
    eta_utc: datetime
    advisory_text: str
    citations: List[RAGCitation]
    weather_summary: Optional[Dict[str, Any]] = None
    notam_summary: Optional[Dict[str, Any]] = None
    risk_level: Optional[str] = None
    query_id: str


class RAGDocumentCreate(BaseModel):
    """Schema for creating RAG documents."""
    title: str = Field(..., max_length=500)
    source: RAGSource
    content: str
    icao: Optional[str] = Field(None, max_length=4)
    country: Optional[str] = Field(None, max_length=2)
    op_type: Optional[str] = None
    vendor_kind: Optional[str] = None
    version: Optional[str] = None
    url: Optional[str] = None
    acl_role: ACLRole = ACLRole.OPS


class RAGReindexRequest(BaseModel):
    """Request for reindexing documents."""
    docs: List[RAGDocumentCreate] = Field(..., max_items=100)
    force_reembed: bool = False
    batch_size: int = Field(10, ge=1, le=50)


class RAGReindexResponse(BaseModel):
    """Response for reindex request."""
    task_id: str
    docs_queued: int
    estimated_time_minutes: int


class RAGChunkResponse(BaseModel):
    """Response for individual chunk."""
    chunk_id: str
    doc_id: str
    content: str
    page_from: Optional[int]
    page_to: Optional[int]
    similarity_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    bm25_score: Optional[float] = None
    final_score: Optional[float] = Field(None, ge=0.0, le=1.0)


class RAGSearchRequest(BaseModel):
    """Request for raw chunk search (for debugging)."""
    query: str
    filters: Optional[RAGFilters] = None
    k: int = Field(8, ge=1, le=50)
    include_embeddings: bool = False


class RAGSearchResponse(BaseModel):
    """Response for raw chunk search."""
    query: str
    chunks: List[RAGChunkResponse]
    total_found: int
    processing_time_ms: int


class RAGFeedbackRequest(BaseModel):
    """User feedback on RAG answer."""
    query_id: str
    rating: int = Field(..., ge=1, le=5)
    feedback: Optional[str] = None
    correct_answer: Optional[str] = None


class RAGEvaluationCreate(BaseModel):
    """Schema for creating evaluation cases."""
    question: str
    expected_answer: str
    expected_doc_ids: List[str]
    category: str
    difficulty: str = Field("medium", regex=r'^(easy|medium|hard)$')
    test_filters: Optional[RAGFilters] = None


class RAGEvaluationResult(BaseModel):
    """Evaluation result."""
    eval_id: str
    question: str
    expected_answer: str
    actual_answer: str
    score: str  # 'pass'|'fail'|'partial'
    citations_correct: bool
    answer_similarity: float = Field(..., ge=0.0, le=1.0)
    processing_time_ms: int


class RAGMetrics(BaseModel):
    """RAG system metrics."""
    total_documents: int
    total_chunks: int
    queries_today: int
    avg_confidence: float = Field(..., ge=0.0, le=1.0)
    insufficient_rate: float = Field(..., ge=0.0, le=1.0)
    avg_response_time_ms: int
    top_sources: List[Dict[str, Any]]
    recent_feedback: List[Dict[str, Any]]


class RAGHealthResponse(BaseModel):
    """RAG system health check."""
    status: str  # 'healthy'|'degraded'|'down'
    embedding_model: str
    vector_index_size: int
    last_reindex: Optional[datetime]
    issues: List[str] = []
