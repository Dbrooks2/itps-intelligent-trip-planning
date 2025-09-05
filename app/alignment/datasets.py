"""
Dataset builders for RLHF training.
Converts HITL feedback into preference pairs for training.
"""
import json
from typing import Dict, List, Tuple, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from dataclasses import dataclass
import logging

from app.hitl.models import ReviewTask, ReviewerAction, ReviewerActionType, ModuleType
from app.rag.models import RAGQuery

logger = logging.getLogger(__name__)


@dataclass
class TextPreferencePair:
    """Preference pair for text generation tasks."""
    prompt: str
    chosen: str
    rejected: str
    scores: Dict[str, float]
    citations: List[Dict[str, Any]]
    metadata: Dict[str, Any]


@dataclass
class AlternatePreferencePair:
    """Preference pair for alternate airport ranking."""
    context: Dict[str, Any]  # Flight context, weather, constraints
    alternatives: List[Dict[str, Any]]  # List of alternates with features
    chosen_idx: int
    rejected_idx: int
    features: Dict[str, float]  # Risk delta, fuel delta, etc.
    metadata: Dict[str, Any]


class AlignmentDatasetBuilder:
    """Builds training datasets from HITL feedback."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def build_text_pairs(
        self, 
        days_back: int = 7,
        min_pairs: int = 10,
        modules: List[ModuleType] = None
    ) -> List[TextPreferencePair]:
        """Build text preference pairs from ReviewTask feedback."""
        
        if modules is None:
            modules = [ModuleType.VALIDATOR, ModuleType.WEATHER_NOTAM, ModuleType.PERMITS]
        
        cutoff_date = datetime.utcnow() - timedelta(days=days_back)
        
        # Get review tasks with human actions
        tasks_with_actions = self.db.query(ReviewTask).join(ReviewerAction).filter(
            ReviewTask.module.in_(modules),
            ReviewTask.created_at >= cutoff_date,
            ReviewTask.resolved_at.isnot(None)
        ).all()
        
        pairs = []
        
        for task in tasks_with_actions:
            task_pairs = self._extract_pairs_from_task(task)
            pairs.extend(task_pairs)
        
        # Also get RAG query feedback
        rag_pairs = self._build_rag_pairs(cutoff_date)
        pairs.extend(rag_pairs)
        
        logger.info(f"Built {len(pairs)} text preference pairs from {len(tasks_with_actions)} tasks")
        
        if len(pairs) < min_pairs:
            logger.warning(f"Only {len(pairs)} pairs available, minimum is {min_pairs}")
        
        return pairs
    
    def _extract_pairs_from_task(self, task: ReviewTask) -> List[TextPreferencePair]:
        """Extract preference pairs from a single review task."""
        pairs = []
        
        # Get all actions for this task
        actions = sorted(task.actions, key=lambda a: a.created_at)
        
        if not actions:
            return pairs
        
        # Build prompt from task context
        prompt = self._build_prompt_from_task(task)
        
        # Look for edit actions that show preference
        for action in actions:
            if action.action == ReviewerActionType.APPLY_FIX:
                # System suggested one thing, human chose another
                system_output = self._extract_system_output(task)
                human_output = self._extract_human_output(action)
                
                if system_output and human_output:
                    pair = TextPreferencePair(
                        prompt=prompt,
                        chosen=human_output,
                        rejected=system_output,
                        scores=self._calculate_scores(action, task),
                        citations=self._extract_citations(task, action),
                        metadata={
                            'task_id': str(task.id),
                            'module': task.module.value,
                            'rule_code': task.rule_code,
                            'severity': task.severity.value,
                            'action_type': action.action.value
                        }
                    )
                    pairs.append(pair)
            
            elif action.action == ReviewerActionType.OVERRIDE:
                # Human overrode system decision with reasoning
                system_output = task.description or "System flagged this for review"
                human_reasoning = action.reason or "Override approved"
                
                pair = TextPreferencePair(
                    prompt=prompt,
                    chosen=human_reasoning,
                    rejected=system_output,
                    scores=self._calculate_scores(action, task),
                    citations=[],
                    metadata={
                        'task_id': str(task.id),
                        'module': task.module.value,
                        'override': True
                    }
                )
                pairs.append(pair)
        
        return pairs
    
    def _build_rag_pairs(self, cutoff_date: datetime) -> List[TextPreferencePair]:
        """Build preference pairs from RAG query feedback."""
        pairs = []
        
        # Get RAG queries with user feedback
        rag_queries = self.db.query(RAGQuery).filter(
            RAGQuery.created_at >= cutoff_date,
            RAGQuery.user_rating.isnot(None)
        ).all()
        
        for query in rag_queries:
            if query.user_feedback and query.user_rating:
                # If user provided corrected answer, use as preference
                if "correct answer:" in query.user_feedback.lower():
                    corrected_answer = self._extract_corrected_answer(query.user_feedback)
                    
                    if corrected_answer:
                        pair = TextPreferencePair(
                            prompt=f"Question: {query.question}",
                            chosen=corrected_answer,
                            rejected=query.answer,
                            scores={'user_rating': query.user_rating / 5.0},
                            citations=json.loads(query.citations) if query.citations else [],
                            metadata={
                                'query_id': str(query.query_id),
                                'source': 'rag_feedback',
                                'original_confidence': query.confidence
                            }
                        )
                        pairs.append(pair)
        
        return pairs
    
    def build_alternate_pairs(
        self, 
        days_back: int = 7,
        min_pairs: int = 5
    ) -> List[AlternatePreferencePair]:
        """Build alternate airport preference pairs."""
        pairs = []
        
        cutoff_date = datetime.utcnow() - timedelta(days=days_back)
        
        # Get validation tasks with alternate suggestions
        alternate_tasks = self.db.query(ReviewTask).filter(
            ReviewTask.module == ModuleType.VALIDATOR,
            ReviewTask.created_at >= cutoff_date,
            ReviewTask.suggested_fix.isnot(None)
        ).all()
        
        for task in alternate_tasks:
            if not task.suggested_fix:
                continue
            
            suggested_fix = task.suggested_fix
            if 'alternates' not in suggested_fix:
                continue
            
            # Find which alternate was chosen
            chosen_action = None
            for action in task.actions:
                if action.action == ReviewerActionType.APPLY_FIX and action.payload:
                    chosen_action = action
                    break
            
            if not chosen_action:
                continue
            
            alternates = suggested_fix['alternates']
            chosen_icao = chosen_action.payload.get('chosen_alternate')
            
            if chosen_icao and len(alternates) >= 2:
                # Find chosen and rejected alternates
                chosen_idx = None
                for i, alt in enumerate(alternates):
                    if alt.get('icao') == chosen_icao:
                        chosen_idx = i
                        break
                
                if chosen_idx is not None:
                    # Create pairs with other alternates as rejected
                    for i, alt in enumerate(alternates):
                        if i != chosen_idx:
                            pair = AlternatePreferencePair(
                                context=self._extract_flight_context(task),
                                alternatives=alternates,
                                chosen_idx=chosen_idx,
                                rejected_idx=i,
                                features=self._calculate_alternate_features(
                                    alternates[chosen_idx], 
                                    alternates[i]
                                ),
                                metadata={
                                    'task_id': str(task.id),
                                    'chosen_icao': chosen_icao,
                                    'rejected_icao': alt.get('icao')
                                }
                            )
                            pairs.append(pair)
        
        logger.info(f"Built {len(pairs)} alternate preference pairs")
        return pairs
    
    def _build_prompt_from_task(self, task: ReviewTask) -> str:
        """Build training prompt from review task."""
        prompt_parts = []
        
        if task.module == ModuleType.VALIDATOR:
            prompt_parts.append("Explain the following flight validation issue:")
            if task.rule_code:
                prompt_parts.append(f"Rule: {task.rule_code}")
            if task.context_data:
                context = task.context_data
                if 'origin' in context and 'destination' in context:
                    prompt_parts.append(f"Flight: {context['origin']} → {context['destination']}")
                if 'aircraft_type' in context:
                    prompt_parts.append(f"Aircraft: {context['aircraft_type']}")
        
        elif task.module == ModuleType.WEATHER_NOTAM:
            prompt_parts.append("Summarize the weather/NOTAM situation:")
            if task.context_data:
                context = task.context_data
                if 'icao' in context:
                    prompt_parts.append(f"Airport: {context['icao']}")
                if 'risk_level' in context:
                    prompt_parts.append(f"Risk Level: {context['risk_level']}")
        
        elif task.module == ModuleType.PERMITS:
            prompt_parts.append("Explain the permit requirements:")
            if task.context_data:
                context = task.context_data
                if 'country_pair' in context:
                    prompt_parts.append(f"Route: {context['country_pair']}")
                if 'permit_type' in context:
                    prompt_parts.append(f"Permit Type: {context['permit_type']}")
        
        if task.description:
            prompt_parts.append(f"Issue: {task.description}")
        
        return "\n".join(prompt_parts)
    
    def _extract_system_output(self, task: ReviewTask) -> Optional[str]:
        """Extract the system's original output/suggestion."""
        if task.suggested_fix:
            return task.suggested_fix.get('description', '')
        return task.description
    
    def _extract_human_output(self, action: ReviewerAction) -> Optional[str]:
        """Extract the human's preferred output."""
        if action.payload and 'corrected_text' in action.payload:
            return action.payload['corrected_text']
        return action.reason
    
    def _calculate_scores(self, action: ReviewerAction, task: ReviewTask) -> Dict[str, float]:
        """Calculate preference scores from action."""
        scores = {}
        
        # Time to resolution (faster is better)
        if task.resolved_at and task.created_at:
            resolution_time_hours = (task.resolved_at - task.created_at).total_seconds() / 3600
            scores['resolution_time'] = max(0, 1 - resolution_time_hours / 24)  # Normalize to [0,1]
        
        # Action type preference
        if action.action == ReviewerActionType.APPROVE:
            scores['approval'] = 1.0
        elif action.action == ReviewerActionType.APPLY_FIX:
            scores['approval'] = 0.8  # Good but needed fixing
        elif action.action == ReviewerActionType.OVERRIDE:
            scores['approval'] = 0.3  # System was wrong
        
        # Severity context
        if task.severity:
            scores['severity_handled'] = 1.0 if action.action != ReviewerActionType.BLOCK else 0.0
        
        return scores
    
    def _extract_citations(self, task: ReviewTask, action: ReviewerAction) -> List[Dict[str, Any]]:
        """Extract citations from task/action."""
        citations = []
        
        if action.payload and 'citations' in action.payload:
            citations = action.payload['citations']
        elif task.context_data and 'citations' in task.context_data:
            citations = task.context_data['citations']
        
        return citations
    
    def _extract_corrected_answer(self, feedback: str) -> Optional[str]:
        """Extract corrected answer from user feedback."""
        # Look for patterns like "Correct answer: ..." or "Should be: ..."
        patterns = [
            r"correct answer:\s*(.+?)(?:\n|$)",
            r"should be:\s*(.+?)(?:\n|$)",
            r"actually:\s*(.+?)(?:\n|$)"
        ]
        
        import re
        for pattern in patterns:
            match = re.search(pattern, feedback, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _extract_flight_context(self, task: ReviewTask) -> Dict[str, Any]:
        """Extract flight context for alternate ranking."""
        context = {}
        
        if task.context_data:
            context.update(task.context_data)
        
        if task.object_ref:
            context.update(task.object_ref)
        
        return context
    
    def _calculate_alternate_features(self, chosen: Dict[str, Any], rejected: Dict[str, Any]) -> Dict[str, float]:
        """Calculate features for alternate airport comparison."""
        features = {}
        
        # Distance difference
        chosen_dist = chosen.get('distance_nm', 0)
        rejected_dist = rejected.get('distance_nm', 0)
        features['distance_delta'] = rejected_dist - chosen_dist
        
        # Runway length difference
        chosen_runway = chosen.get('runway_length_ft', 0)
        rejected_runway = rejected.get('runway_length_ft', 0)
        features['runway_delta'] = chosen_runway - rejected_runway
        
        # Service availability
        chosen_services = len(chosen.get('services_available', []))
        rejected_services = len(rejected.get('services_available', []))
        features['services_delta'] = chosen_services - rejected_services
        
        # Confidence difference
        chosen_conf = chosen.get('confidence_score', 0.5)
        rejected_conf = rejected.get('confidence_score', 0.5)
        features['confidence_delta'] = chosen_conf - rejected_conf
        
        return features
    
    def save_dataset(self, pairs: List[TextPreferencePair], filename: str) -> str:
        """Save preference pairs to JSONL file."""
        import os
        
        os.makedirs('data/alignment', exist_ok=True)
        filepath = f'data/alignment/{filename}'
        
        with open(filepath, 'w') as f:
            for pair in pairs:
                json_obj = {
                    'prompt': pair.prompt,
                    'chosen': pair.chosen,
                    'rejected': pair.rejected,
                    'scores': pair.scores,
                    'citations': pair.citations,
                    'metadata': pair.metadata
                }
                f.write(json.dumps(json_obj) + '\n')
        
        logger.info(f"Saved {len(pairs)} preference pairs to {filepath}")
        return filepath
    
    def save_alternate_dataset(self, pairs: List[AlternatePreferencePair], filename: str) -> str:
        """Save alternate preference pairs to JSONL file."""
        import os
        
        os.makedirs('data/alignment', exist_ok=True)
        filepath = f'data/alignment/{filename}'
        
        with open(filepath, 'w') as f:
            for pair in pairs:
                json_obj = {
                    'context': pair.context,
                    'alternatives': pair.alternatives,
                    'chosen_idx': pair.chosen_idx,
                    'rejected_idx': pair.rejected_idx,
                    'features': pair.features,
                    'metadata': pair.metadata
                }
                f.write(json.dumps(json_obj) + '\n')
        
        logger.info(f"Saved {len(pairs)} alternate pairs to {filepath}")
        return filepath
