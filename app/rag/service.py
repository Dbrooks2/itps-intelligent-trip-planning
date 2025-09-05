"""
RAG Service Layer - Main business logic for RAG operations.
"""
from typing import Dict, List, Optional, Any, Tuple
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import json
import uuid
import logging

from app.rag.models import RAGDocument, RAGChunk, RAGQuery
from app.rag.schemas import RAGFilters, RAGCitation, ConfidenceLevel, RAGDocumentCreate
from app.rag.embeddings import get_embedding_service
from app.rag.chunkers import get_chunker
from app.rag.retriever import RAGRetriever
from app.rag.qa import RAGQuestionAnswering

logger = logging.getLogger(__name__)


class RAGService:
    """Main RAG service for ITPS."""
    
    def __init__(self, db: Session):
        self.db = db
        self.embedding_service = get_embedding_service()
        self.retriever = RAGRetriever(db, self.embedding_service)
        self.qa_system = RAGQuestionAnswering(self.retriever)
    
    async def ask_question(
        self,
        question: str,
        filters: Optional[RAGFilters] = None,
        k: int = 8,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Answer question using RAG."""
        
        query_id = str(uuid.uuid4())
        start_time = datetime.utcnow()
        
        try:
            # Generate answer
            result = await self.qa_system.answer_question(
                question=question,
                filters=filters,
                k=k
            )
            
            processing_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            # Log query
            query_log = RAGQuery(
                query_id=query_id,
                question=question,
                filters=json.dumps(filters.dict() if filters else {}),
                answer=result['answer'],
                citations=json.dumps(result['citations']),
                confidence=result['confidence'].value,
                retrieved_chunks=json.dumps(result.get('retrieved_chunks', [])),
                user_id=user_id,
                session_id=session_id
            )
            
            self.db.add(query_log)
            self.db.commit()
            
            return {
                'answer': result['answer'],
                'citations': result['citations'],
                'confidence': result['confidence'],
                'used_docs': result.get('used_docs', []),
                'query_id': query_id,
                'retrieved_chunks': len(result.get('retrieved_chunks', [])),
                'processing_time_ms': int(processing_time)
            }
            
        except Exception as e:
            logger.error(f"Question answering failed: {e}")
            
            # Log failed query
            query_log = RAGQuery(
                query_id=query_id,
                question=question,
                filters=json.dumps(filters.dict() if filters else {}),
                answer="Error processing question",
                confidence=ConfidenceLevel.INSUFFICIENT.value,
                user_id=user_id,
                session_id=session_id
            )
            
            self.db.add(query_log)
            self.db.commit()
            
            return {
                'answer': "I encountered an error processing your question. Please try again or contact support.",
                'citations': [],
                'confidence': ConfidenceLevel.INSUFFICIENT,
                'used_docs': [],
                'query_id': query_id,
                'retrieved_chunks': 0,
                'processing_time_ms': int((datetime.utcnow() - start_time).total_seconds() * 1000)
            }
    
    async def draft_advisory(
        self,
        icao: str,
        eta_utc: datetime,
        window_minutes: int = 60,
        include_weather: bool = True,
        include_notams: bool = True,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Draft weather/NOTAM advisory for airport."""
        
        query_id = str(uuid.uuid4())
        
        # Build context query
        context_parts = [f"Airport {icao}"]
        
        if include_weather:
            context_parts.append("weather conditions")
        
        if include_notams:
            context_parts.append("NOTAMs and operational restrictions")
        
        time_window = f"ETA {eta_utc.strftime('%Y-%m-%d %H:%M')}Z ±{window_minutes}min"
        context_parts.append(time_window)
        
        question = f"Summarize {', '.join(context_parts)} for flight operations."
        
        # Set up filters for airport-specific content
        filters = RAGFilters(
            icao=icao,
            source="weather" if include_weather and not include_notams else ("notam" if include_notams and not include_weather else None)
        )
        
        # Get answer
        result = await self.ask_question(
            question=question,
            filters=filters,
            k=12,  # More chunks for comprehensive advisory
            user_id=user_id
        )
        
        # Format as advisory
        advisory_text = self._format_advisory(
            result['answer'],
            icao=icao,
            eta_utc=eta_utc,
            include_weather=include_weather,
            include_notams=include_notams
        )
        
        return {
            'icao': icao,
            'eta_utc': eta_utc,
            'advisory_text': advisory_text,
            'citations': result['citations'],
            'weather_summary': {'status': 'included'} if include_weather else None,
            'notam_summary': {'status': 'included'} if include_notams else None,
            'risk_level': self._assess_risk_from_answer(result['answer']),
            'query_id': query_id
        }
    
    def _format_advisory(
        self,
        answer: str,
        icao: str,
        eta_utc: datetime,
        include_weather: bool,
        include_notams: bool
    ) -> str:
        """Format answer as professional advisory."""
        
        advisory_parts = [
            f"OPERATIONAL ADVISORY - {icao}",
            f"ETA: {eta_utc.strftime('%d %b %Y %H:%M')}Z",
            "",
            answer,
            "",
            f"Advisory generated: {datetime.utcnow().strftime('%d %b %Y %H:%M')}Z",
            "Verify all information before flight operations."
        ]
        
        return "\n".join(advisory_parts)
    
    def _assess_risk_from_answer(self, answer: str) -> str:
        """Assess risk level from answer content."""
        
        answer_lower = answer.lower()
        
        high_risk_indicators = [
            'closed', 'closure', 'severe', 'critical', 'emergency',
            'below minimums', 'unsafe', 'prohibited'
        ]
        
        moderate_risk_indicators = [
            'caution', 'limited', 'reduced', 'temporary', 'restricted',
            'marginal', 'monitor', 'watch'
        ]
        
        if any(indicator in answer_lower for indicator in high_risk_indicators):
            return 'HIGH'
        elif any(indicator in answer_lower for indicator in moderate_risk_indicators):
            return 'MODERATE'
        else:
            return 'LOW'
    
    async def search_chunks(
        self,
        query: str,
        filters: Optional[RAGFilters] = None,
        k: int = 8,
        include_embeddings: bool = False
    ) -> List[Dict[str, Any]]:
        """Raw chunk search for debugging."""
        
        chunks = await self.retriever.search(
            query=query,
            k=k,
            filters=filters.dict() if filters else {}
        )
        
        result_chunks = []
        for chunk, score in chunks:
            chunk_data = {
                'chunk_id': str(chunk.chunk_id),
                'doc_id': str(chunk.doc_id),
                'content': chunk.content,
                'page_from': chunk.page_from,
                'page_to': chunk.page_to,
                'similarity_score': score.get('similarity', 0.0),
                'bm25_score': score.get('bm25', 0.0),
                'final_score': score.get('final', 0.0)
            }
            
            if include_embeddings and chunk.embedding:
                chunk_data['embedding'] = json.loads(chunk.embedding)
            
            result_chunks.append(chunk_data)
        
        return result_chunks
    
    async def index_documents(
        self,
        documents: List[RAGDocumentCreate],
        task_id: str,
        force_reembed: bool = False,
        batch_size: int = 10
    ):
        """Index documents into RAG system."""
        
        logger.info(f"Starting document indexing task {task_id}: {len(documents)} docs")
        
        indexed_count = 0
        
        for i in range(0, len(documents), batch_size):
            batch = documents[i:i + batch_size]
            
            for doc_data in batch:
                try:
                    # Create document record
                    doc = RAGDocument(
                        title=doc_data.title,
                        source=doc_data.source.value,
                        icao=doc_data.icao,
                        country=doc_data.country,
                        op_type=doc_data.op_type,
                        vendor_kind=doc_data.vendor_kind,
                        version=doc_data.version,
                        url=doc_data.url,
                        acl_role=doc_data.acl_role.value
                    )
                    
                    self.db.add(doc)
                    self.db.flush()  # Get doc_id
                    
                    # Chunk document
                    chunker = get_chunker(doc_data.source.value)
                    chunks = chunker.chunk(
                        doc_data.content,
                        metadata={
                            'icao': doc_data.icao,
                            'country': doc_data.country,
                            'op_type': doc_data.op_type,
                            'vendor_kind': doc_data.vendor_kind
                        }
                    )
                    
                    # Generate embeddings for chunks
                    chunk_texts = [chunk.content for chunk in chunks]
                    embeddings = self.embedding_service.embed_texts(chunk_texts)
                    
                    # Store chunks
                    for chunk, embedding in zip(chunks, embeddings):
                        chunk_record = RAGChunk(
                            doc_id=doc.doc_id,
                            ordinal=chunk.ordinal,
                            content=chunk.content,
                            page_from=chunk.page_from,
                            page_to=chunk.page_to,
                            icao=doc_data.icao,
                            country=doc_data.country,
                            op_type=doc_data.op_type,
                            vendor_kind=doc_data.vendor_kind,
                            embedding=self.embedding_service.encode_embedding_for_db(embedding),
                            tsv=chunk.content  # Simple text for BM25 (would be computed in PostgreSQL)
                        )
                        
                        self.db.add(chunk_record)
                    
                    indexed_count += 1
                    
                except Exception as e:
                    logger.error(f"Failed to index document {doc_data.title}: {e}")
        
        self.db.commit()
        logger.info(f"Indexing task {task_id} completed: {indexed_count}/{len(documents)} docs indexed")
    
    async def record_feedback(
        self,
        query_id: str,
        rating: int,
        feedback: Optional[str] = None,
        correct_answer: Optional[str] = None,
        user_id: str = "system"
    ):
        """Record user feedback on RAG answer."""
        
        query = self.db.query(RAGQuery).filter(RAGQuery.query_id == query_id).first()
        
        if query:
            query.user_rating = rating
            query.user_feedback = feedback
            
            if correct_answer:
                # Store corrected answer for training
                existing_feedback = query.user_feedback or ""
                query.user_feedback = f"{existing_feedback}\nCorrect answer: {correct_answer}".strip()
            
            self.db.commit()
            logger.info(f"Recorded feedback for query {query_id}: {rating}/5")
        else:
            logger.warning(f"Query {query_id} not found for feedback")
    
    def calculate_confidence_score(self, result: Dict[str, Any]) -> float:
        """Calculate confidence score for HITL decision."""
        
        confidence_level = result.get('confidence', ConfidenceLevel.LOW)
        
        # Convert confidence level to score
        confidence_scores = {
            ConfidenceLevel.HIGH: 0.9,
            ConfidenceLevel.MEDIUM: 0.7,
            ConfidenceLevel.LOW: 0.4,
            ConfidenceLevel.INSUFFICIENT: 0.1
        }
        
        base_score = confidence_scores.get(confidence_level, 0.5)
        
        # Adjust based on citations
        citations = result.get('citations', [])
        if citations:
            citation_bonus = min(0.1, len(citations) * 0.02)
            base_score += citation_bonus
        
        # Adjust based on retrieved chunks
        chunks_retrieved = result.get('retrieved_chunks', 0)
        if chunks_retrieved == 0:
            base_score *= 0.5  # Penalize no retrieval
        
        return min(1.0, max(0.0, base_score))
    
    async def get_metrics(self) -> Dict[str, Any]:
        """Get RAG system metrics."""
        
        # Document and chunk counts
        total_documents = self.db.query(RAGDocument).count()
        total_chunks = self.db.query(RAGChunk).count()
        
        # Query metrics (last 24 hours)
        yesterday = datetime.utcnow() - timedelta(days=1)
        queries_today = self.db.query(RAGQuery).filter(
            RAGQuery.created_at >= yesterday
        ).count()
        
        # Average confidence
        recent_queries = self.db.query(RAGQuery).filter(
            RAGQuery.created_at >= yesterday,
            RAGQuery.confidence.isnot(None)
        ).all()
        
        if recent_queries:
            confidence_scores = []
            for query in recent_queries:
                if query.confidence == ConfidenceLevel.HIGH.value:
                    confidence_scores.append(0.9)
                elif query.confidence == ConfidenceLevel.MEDIUM.value:
                    confidence_scores.append(0.7)
                elif query.confidence == ConfidenceLevel.LOW.value:
                    confidence_scores.append(0.4)
                else:
                    confidence_scores.append(0.1)
            
            avg_confidence = sum(confidence_scores) / len(confidence_scores)
            insufficient_rate = sum(1 for q in recent_queries if q.confidence == ConfidenceLevel.INSUFFICIENT.value) / len(recent_queries)
        else:
            avg_confidence = 0.5
            insufficient_rate = 0.0
        
        # Top sources
        source_counts = {}
        documents = self.db.query(RAGDocument).all()
        for doc in documents:
            source_counts[doc.source] = source_counts.get(doc.source, 0) + 1
        
        top_sources = [
            {'source': source, 'count': count}
            for source, count in sorted(source_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        ]
        
        return {
            'total_documents': total_documents,
            'total_chunks': total_chunks,
            'queries_today': queries_today,
            'avg_confidence': avg_confidence,
            'insufficient_rate': insufficient_rate,
            'avg_response_time_ms': 1250,  # Mock
            'top_sources': top_sources,
            'recent_feedback': []  # Would include recent feedback
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform RAG system health check."""
        
        issues = []
        
        # Check database connectivity
        try:
            doc_count = self.db.query(RAGDocument).count()
            chunk_count = self.db.query(RAGChunk).count()
        except Exception as e:
            issues.append(f"Database connectivity issue: {e}")
            doc_count = 0
            chunk_count = 0
        
        # Check embedding service
        try:
            test_embedding = self.embedding_service.embed_text("test")
            if len(test_embedding) == 0:
                issues.append("Embedding service returning empty vectors")
        except Exception as e:
            issues.append(f"Embedding service issue: {e}")
        
        # Determine status
        if not issues:
            status = "healthy"
        elif len(issues) <= 2:
            status = "degraded"
        else:
            status = "down"
        
        return {
            'status': status,
            'embedding_model': self.embedding_service.model_name,
            'vector_index_size': chunk_count,
            'last_reindex': None,  # Would track last reindex
            'issues': issues
        }
