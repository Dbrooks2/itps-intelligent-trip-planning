"""
RAG API endpoints for ITPS.
Provides Q&A, advisory drafts, and document indexing.
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Dict, Any, List
import logging
import uuid
from datetime import datetime

from app.db.database import get_db
from app.rag.schemas import (
    RAGAskRequest, RAGAskResponse, RAGAdvisoryRequest, RAGAdvisoryResponse,
    RAGReindexRequest, RAGReindexResponse, RAGSearchRequest, RAGSearchResponse,
    RAGFeedbackRequest, RAGMetrics, RAGHealthResponse, ConfidenceLevel
)
from app.rag.service import RAGService
from app.hitl.service import HITLService
from app.hitl.schemas import ReviewTaskCreate
from app.hitl.models import ModuleType, ReviewSeverity

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rag", tags=["rag"])


def get_rag_service(db: Session = Depends(get_db)) -> RAGService:
    """Get RAG service instance."""
    return RAGService(db)


def get_hitl_service(db: Session = Depends(get_db)) -> HITLService:
    """Get HITL service instance."""
    return HITLService(db)


@router.post("/ask", response_model=RAGAskResponse)
async def ask_question(
    request: RAGAskRequest,
    rag_service: RAGService = Depends(get_rag_service),
    hitl_service: HITLService = Depends(get_hitl_service),
    current_user: str = "system"  # Would come from auth
):
    """Ask a question using RAG system."""
    
    try:
        # Generate answer
        result = await rag_service.ask_question(
            question=request.question,
            filters=request.filters,
            k=request.k,
            user_id=request.user_id,
            session_id=request.session_id
        )
        
        # Check if HITL review is needed
        confidence_score = rag_service.calculate_confidence_score(result)
        
        should_review, reason = hitl_service.should_create_review_task(
            module=ModuleType.VALIDATOR,  # Using validator as proxy for RAG
            severity=ReviewSeverity.WARN if result['confidence'] == ConfidenceLevel.LOW else ReviewSeverity.OK,
            confidence_score=confidence_score
        )
        
        if should_review:
            # Create HITL review task
            review_task = hitl_service.create_review_task(
                ReviewTaskCreate(
                    module=ModuleType.VALIDATOR,
                    object_ref={'question': request.question, 'query_id': result['query_id']},
                    rule_code='rag_confidence',
                    severity=ReviewSeverity.WARN,
                    title=f"Low confidence RAG answer: {request.question[:50]}...",
                    description=f"RAG answer has low confidence ({confidence_score:.2f}): {reason}",
                    context_data={
                        'question': request.question,
                        'answer': result['answer'],
                        'confidence': result['confidence'],
                        'citations': result['citations']
                    },
                    confidence_score=confidence_score,
                    auto_fix_available=False
                ),
                actor=current_user
            )
            
            logger.info(f"Created HITL review task {review_task.id} for low confidence RAG answer")
        
        return RAGAskResponse(**result)
        
    except Exception as e:
        logger.error(f"RAG ask failed: {e}")
        raise HTTPException(status_code=500, detail=f"RAG query failed: {str(e)}")


@router.post("/draft-advisory", response_model=RAGAdvisoryResponse)
async def draft_advisory(
    request: RAGAdvisoryRequest,
    rag_service: RAGService = Depends(get_rag_service)
):
    """Draft weather/NOTAM advisory for airport."""
    
    try:
        result = await rag_service.draft_advisory(
            icao=request.icao,
            eta_utc=request.eta_utc,
            window_minutes=request.window_minutes,
            include_weather=request.include_weather,
            include_notams=request.include_notams,
            user_id=request.user_id
        )
        
        return RAGAdvisoryResponse(**result)
        
    except Exception as e:
        logger.error(f"Advisory draft failed: {e}")
        raise HTTPException(status_code=500, detail=f"Advisory generation failed: {str(e)}")


@router.post("/reindex", response_model=RAGReindexResponse)
async def reindex_documents(
    request: RAGReindexRequest,
    background_tasks: BackgroundTasks,
    rag_service: RAGService = Depends(get_rag_service)
):
    """Reindex documents in RAG system."""
    
    try:
        # Enqueue indexing task
        task_id = str(uuid.uuid4())
        
        # In real implementation, would use Celery
        # For now, add to background tasks
        background_tasks.add_task(
            rag_service.index_documents,
            documents=request.docs,
            task_id=task_id,
            force_reembed=request.force_reembed,
            batch_size=request.batch_size
        )
        
        # Estimate processing time (rough)
        estimated_minutes = len(request.docs) // 10 + 1
        
        return RAGReindexResponse(
            task_id=task_id,
            docs_queued=len(request.docs),
            estimated_time_minutes=estimated_minutes
        )
        
    except Exception as e:
        logger.error(f"Reindex failed: {e}")
        raise HTTPException(status_code=500, detail=f"Reindex failed: {str(e)}")


@router.post("/search", response_model=RAGSearchResponse)
async def search_chunks(
    request: RAGSearchRequest,
    rag_service: RAGService = Depends(get_rag_service)
):
    """Raw chunk search for debugging."""
    
    try:
        start_time = datetime.utcnow()
        
        chunks = await rag_service.search_chunks(
            query=request.query,
            filters=request.filters,
            k=request.k,
            include_embeddings=request.include_embeddings
        )
        
        processing_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        return RAGSearchResponse(
            query=request.query,
            chunks=chunks,
            total_found=len(chunks),
            processing_time_ms=int(processing_time)
        )
        
    except Exception as e:
        logger.error(f"Chunk search failed: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.post("/feedback")
async def submit_feedback(
    request: RAGFeedbackRequest,
    rag_service: RAGService = Depends(get_rag_service),
    current_user: str = "system"
):
    """Submit feedback on RAG answer."""
    
    try:
        await rag_service.record_feedback(
            query_id=request.query_id,
            rating=request.rating,
            feedback=request.feedback,
            correct_answer=request.correct_answer,
            user_id=current_user
        )
        
        return {"status": "success", "message": "Feedback recorded"}
        
    except Exception as e:
        logger.error(f"Feedback recording failed: {e}")
        raise HTTPException(status_code=500, detail=f"Feedback failed: {str(e)}")


@router.get("/metrics", response_model=RAGMetrics)
async def get_metrics(
    rag_service: RAGService = Depends(get_rag_service)
):
    """Get RAG system metrics."""
    
    try:
        metrics = await rag_service.get_metrics()
        return RAGMetrics(**metrics)
        
    except Exception as e:
        logger.error(f"Metrics retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=f"Metrics failed: {str(e)}")


@router.get("/health", response_model=RAGHealthResponse)
async def health_check(
    rag_service: RAGService = Depends(get_rag_service)
):
    """RAG system health check."""
    
    try:
        health = await rag_service.health_check()
        return RAGHealthResponse(**health)
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return RAGHealthResponse(
            status="down",
            embedding_model="unknown",
            vector_index_size=0,
            issues=[f"Health check failed: {str(e)}"]
        )
