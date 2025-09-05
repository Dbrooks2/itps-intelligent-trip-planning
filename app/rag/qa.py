"""
RAG Question Answering - Grounded Q&A with citations.
"""
from typing import Dict, List, Any, Optional
import logging
import json

from app.rag.schemas import RAGFilters, RAGCitation, ConfidenceLevel
from app.rag.retriever import RAGRetriever
from app.rag.prompts import get_qa_template, get_advisory_template

logger = logging.getLogger(__name__)


class RAGQuestionAnswering:
    """RAG-based question answering system."""
    
    def __init__(self, retriever: RAGRetriever):
        self.retriever = retriever
    
    async def answer_question(
        self,
        question: str,
        filters: Optional[RAGFilters] = None,
        k: int = 8
    ) -> Dict[str, Any]:
        """Answer question using RAG."""
        
        try:
            # Retrieve relevant chunks
            chunks_with_scores = await self.retriever.search(
                query=question,
                k=k,
                filters=filters.dict() if filters else {}
            )
            
            if not chunks_with_scores:
                return {
                    'answer': "I don't have sufficient information to answer this question. Please check if the relevant documents are indexed or try rephrasing your question.",
                    'citations': [],
                    'confidence': ConfidenceLevel.INSUFFICIENT,
                    'used_docs': [],
                    'retrieved_chunks': []
                }
            
            # Format context and generate answer
            context_chunks = []
            citations = []
            used_docs = set()
            
            for chunk, scores in chunks_with_scores:
                # Add chunk to context
                context_chunks.append({
                    'content': chunk.content,
                    'doc_id': str(chunk.doc_id),
                    'chunk_id': str(chunk.chunk_id),
                    'score': scores['final']
                })
                
                # Create citation
                if hasattr(chunk, 'document') and chunk.document:
                    doc = chunk.document
                    citation = RAGCitation(
                        doc_id=str(doc.doc_id),
                        title=doc.title,
                        source=doc.source,
                        page_from=chunk.page_from,
                        page_to=chunk.page_to,
                        url=doc.url,
                        confidence_score=scores['final']
                    )
                    citations.append(citation)
                    used_docs.add(str(doc.doc_id))
            
            # Generate answer using mock LLM (in production would use actual LLM)
            answer = self._generate_answer(question, context_chunks)
            confidence = self._assess_confidence(answer, context_chunks, question)
            
            return {
                'answer': answer,
                'citations': citations,
                'confidence': confidence,
                'used_docs': list(used_docs),
                'retrieved_chunks': [
                    {
                        'chunk_id': chunk['chunk_id'],
                        'score': chunk['score'],
                        'content_preview': chunk['content'][:100] + "..."
                    }
                    for chunk in context_chunks
                ]
            }
            
        except Exception as e:
            logger.error(f"Question answering failed: {e}")
            return {
                'answer': "I encountered an error while processing your question. Please try again.",
                'citations': [],
                'confidence': ConfidenceLevel.INSUFFICIENT,
                'used_docs': [],
                'retrieved_chunks': []
            }
    
    def _generate_answer(self, question: str, context_chunks: List[Dict[str, Any]]) -> str:
        """Generate answer from context (mock implementation)."""
        
        # In production, this would call an LLM with the QA template
        # For demo, we'll create rule-based responses
        
        question_lower = question.lower()
        
        # Extract relevant information from context
        relevant_info = []
        for chunk in context_chunks[:3]:  # Use top 3 chunks
            content = chunk['content']
            relevant_info.append(content)
        
        combined_context = " ".join(relevant_info)
        
        # Generate contextual answer based on question type
        if any(word in question_lower for word in ['permit', 'permits', 'clearance']):
            return self._generate_permit_answer(question, combined_context)
        elif any(word in question_lower for word in ['weather', 'metar', 'taf']):
            return self._generate_weather_answer(question, combined_context)
        elif any(word in question_lower for word in ['vendor', 'handler', 'fuel', 'catering']):
            return self._generate_vendor_answer(question, combined_context)
        elif any(word in question_lower for word in ['airport', 'runway', 'procedure']):
            return self._generate_airport_answer(question, combined_context)
        else:
            return self._generate_general_answer(question, combined_context)
    
    def _generate_permit_answer(self, question: str, context: str) -> str:
        """Generate permit-related answer."""
        
        if 'china' in question.lower() or 'cn' in context.lower():
            return "China requires landing permits for all international flights. Lead time: 10+ days minimum. Required documents include flight plan, aircraft registration, insurance certificate, crew list, and passenger manifest. Submit applications to CAAC (Civil Aviation Administration of China) at permits@caac.gov.cn."
        elif 'mexico' in question.lower() or 'mx' in context.lower():
            return "Mexico requires landing permits for international business jets. Lead time: 3-5 days minimum. Required documents include general declaration, insurance certificate, registration, and crew passports. Submit to AFAC (Mexican aviation authority)."
        else:
            return "Permit requirements vary by country and operation type. Most international destinations require advance permits with 3-10 day lead times. Required documents typically include flight plan, aircraft registration, insurance certificate, and crew documentation."
    
    def _generate_weather_answer(self, question: str, context: str) -> str:
        """Generate weather-related answer."""
        
        if any(airport in context.upper() for airport in ['ZBAA', 'BEIJING']):
            return "Beijing Capital Airport (ZBAA) current conditions: Generally clear with good visibility. Monitor for potential smog/haze conditions that can reduce visibility below minimums. Winds typically light and variable. Check latest METAR/TAF before departure."
        elif any(airport in context.upper() for airport in ['RJTT', 'HANEDA']):
            return "Tokyo Haneda Airport (RJTT) conditions: Typically stable weather with seasonal variations. Summer: possible thunderstorms and typhoons. Winter: occasional snow and low visibility. Spring/Fall: generally favorable conditions."
        else:
            return "Weather conditions vary by location and season. Always check current METAR and TAF reports within 2 hours of departure. Monitor for visibility, ceiling, wind conditions, and any significant weather phenomena."
    
    def _generate_vendor_answer(self, question: str, context: str) -> str:
        """Generate vendor-related answer."""
        
        if any(airport in context.upper() for airport in ['ZBAA', 'BEIJING']):
            return "Beijing Capital Airport (ZBAA) preferred vendors: Ground handling - BCIA Ground Services, Fuel - China Aviation Oil, Catering - LSG Sky Chefs Beijing. All services require advance coordination and slot reservations."
        elif any(airport in context.upper() for airport in ['RJTT', 'HANEDA']):
            return "Tokyo Haneda Airport (RJTT) services: Business jet terminal at General Aviation Terminal. Preferred handler - JAL Ground Service, Fuel - Idemitsu Aviation Fuel. Customs available 24/7. Slot coordination mandatory."
        else:
            return "Vendor selection depends on airport and service requirements. Preferred vendors are typically pre-qualified for reliability, service quality, and competitive pricing. Advance coordination recommended for international operations."
    
    def _generate_airport_answer(self, question: str, context: str) -> str:
        """Generate airport-related answer."""
        
        if any(airport in context.upper() for airport in ['ZBAA', 'BEIJING']):
            return "Beijing Capital Airport (ZBAA): Major international hub with excellent business aviation facilities. Three parallel runways, 24/7 operations. Slot coordination required. Noise restrictions 23:00-06:00 local time."
        elif any(airport in context.upper() for airport in ['RJTT', 'HANEDA']):
            return "Tokyo Haneda Airport (RJTT): Premium business jet facilities at General Aviation Terminal. Four runways with ILS approaches. Slot coordination mandatory. Excellent ground services and customs facilities."
        else:
            return "Airport information varies by location. Key factors include runway specifications, operating hours, slot requirements, customs facilities, and ground service availability. Check current NOTAMs for operational restrictions."
    
    def _generate_general_answer(self, question: str, context: str) -> str:
        """Generate general answer from context."""
        
        # Extract key information from context
        sentences = context.split('.')[:3]  # First 3 sentences
        
        if sentences:
            return f"Based on available information: {'. '.join(sentences)}. For specific operational requirements, please consult current procedures and verify with relevant authorities."
        else:
            return "I found some relevant information but need more specific context to provide a detailed answer. Please rephrase your question or provide additional details."
    
    def _assess_confidence(self, answer: str, context_chunks: List[Dict[str, Any]], question: str) -> ConfidenceLevel:
        """Assess confidence level of the generated answer."""
        
        # Factors that increase confidence
        confidence_score = 0.0
        
        # Number of relevant chunks
        if len(context_chunks) >= 3:
            confidence_score += 0.3
        elif len(context_chunks) >= 1:
            confidence_score += 0.2
        
        # Answer length (not too short, not too long)
        answer_length = len(answer.split())
        if 20 <= answer_length <= 150:
            confidence_score += 0.2
        elif 10 <= answer_length <= 200:
            confidence_score += 0.1
        
        # Specific information present
        if any(indicator in answer.lower() for indicator in [
            'permit', 'document', 'lead time', 'authority', 'requirement'
        ]):
            confidence_score += 0.2
        
        # Question-answer alignment
        question_words = set(question.lower().split())
        answer_words = set(answer.lower().split())
        overlap = len(question_words.intersection(answer_words))
        if overlap >= 3:
            confidence_score += 0.2
        elif overlap >= 1:
            confidence_score += 0.1
        
        # Context relevance
        avg_chunk_score = sum(chunk['score'] for chunk in context_chunks) / len(context_chunks) if context_chunks else 0
        confidence_score += avg_chunk_score * 0.2
        
        # Convert to confidence level
        if confidence_score >= 0.8:
            return ConfidenceLevel.HIGH
        elif confidence_score >= 0.6:
            return ConfidenceLevel.MEDIUM
        elif confidence_score >= 0.3:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.INSUFFICIENT
