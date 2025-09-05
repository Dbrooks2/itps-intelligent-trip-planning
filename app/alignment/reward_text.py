"""
Reward models for text generation tasks.
Evaluates groundedness, helpfulness, brevity, and structure.
"""
import re
import json
from typing import List, Dict, Any, Tuple, Optional
import logging
import numpy as np

logger = logging.getLogger(__name__)

# Try to import NLI model for groundedness checking
try:
    from transformers import pipeline
    HAS_TRANSFORMERS = True
except ImportError:
    HAS_TRANSFORMERS = False
    logger.warning("transformers not available, using heuristic groundedness")


class TextRewardModel:
    """Reward model for evaluating text generation quality."""
    
    def __init__(self):
        self.nli_model = None
        self._load_nli_model()
    
    def _load_nli_model(self):
        """Load NLI model for groundedness checking."""
        if not HAS_TRANSFORMERS:
            return
        
        try:
            # Use a lightweight NLI model
            self.nli_model = pipeline(
                "text-classification",
                model="microsoft/DialoGPT-medium",  # Fallback model
                return_all_scores=True
            )
            logger.info("Loaded NLI model for groundedness checking")
        except Exception as e:
            logger.warning(f"Failed to load NLI model: {e}")
            self.nli_model = None
    
    def calculate_reward(
        self,
        answer: str,
        context: str = "",
        citations: List[Dict[str, Any]] = None,
        user_rating: Optional[float] = None,
        target_length: int = 200
    ) -> Dict[str, float]:
        """Calculate comprehensive reward for text generation."""
        
        citations = citations or []
        
        # Individual components
        groundedness = self.calculate_groundedness(answer, context, citations)
        helpfulness = user_rating if user_rating is not None else 0.5
        brevity = self.calculate_brevity_score(answer, target_length)
        structure = self.calculate_structure_score(answer)
        
        # Weighted combination
        total_reward = (
            0.45 * groundedness +
            0.25 * helpfulness +
            0.15 * brevity +
            0.15 * structure
        )
        
        return {
            'total_reward': total_reward,
            'groundedness': groundedness,
            'helpfulness': helpfulness,
            'brevity': brevity,
            'structure': structure
        }
    
    def calculate_groundedness(
        self, 
        answer: str, 
        context: str, 
        citations: List[Dict[str, Any]]
    ) -> float:
        """Calculate how well the answer is grounded in provided context."""
        
        if not context and not citations:
            # No context provided - can't verify groundedness
            return 0.5
        
        # Split answer into sentences
        sentences = self._split_sentences(answer)
        if not sentences:
            return 0.0
        
        grounded_sentences = 0
        
        for sentence in sentences:
            if self._is_sentence_grounded(sentence, context, citations):
                grounded_sentences += 1
        
        groundedness_ratio = grounded_sentences / len(sentences)
        
        # Citation coverage bonus
        citation_bonus = self._calculate_citation_coverage(answer, citations)
        
        # Hallucination penalty
        hallucination_penalty = self._detect_hallucinations(answer, context)
        
        final_score = groundedness_ratio + 0.1 * citation_bonus - 0.2 * hallucination_penalty
        
        return max(0.0, min(1.0, final_score))
    
    def _is_sentence_grounded(
        self, 
        sentence: str, 
        context: str, 
        citations: List[Dict[str, Any]]
    ) -> bool:
        """Check if a sentence is grounded in context or citations."""
        
        # Check against main context
        if context and self._check_entailment(sentence, context):
            return True
        
        # Check against citation sources
        for citation in citations:
            citation_text = citation.get('content', '')
            if citation_text and self._check_entailment(sentence, citation_text):
                return True
        
        # Heuristic checks for common patterns
        return self._heuristic_grounding_check(sentence, context, citations)
    
    def _check_entailment(self, sentence: str, context: str) -> bool:
        """Check if sentence is entailed by context."""
        
        if self.nli_model:
            try:
                # Use NLI model
                result = self.nli_model(f"premise: {context} hypothesis: {sentence}")
                # Look for entailment score
                for score in result:
                    if 'entail' in score['label'].lower():
                        return score['score'] > 0.7
                return False
            except Exception as e:
                logger.warning(f"NLI model error: {e}")
        
        # Fallback: simple keyword overlap
        sentence_words = set(sentence.lower().split())
        context_words = set(context.lower().split())
        
        overlap = len(sentence_words.intersection(context_words))
        return overlap >= len(sentence_words) * 0.3  # 30% overlap threshold
    
    def _heuristic_grounding_check(
        self, 
        sentence: str, 
        context: str, 
        citations: List[Dict[str, Any]]
    ) -> bool:
        """Heuristic checks for common grounded patterns."""
        
        # Check for specific aviation facts that should be grounded
        aviation_facts = [
            r'\b[A-Z]{4}\b',  # ICAO codes
            r'\d+\s*(?:feet|ft|NM|nautical miles)',  # Distances/altitudes
            r'\d+\s*(?:kts|knots)',  # Speeds
            r'runway\s+\d{2}[LRC]?',  # Runways
            r'Part\s+\d+',  # Regulations
        ]
        
        for pattern in aviation_facts:
            if re.search(pattern, sentence, re.IGNORECASE):
                # Aviation fact found - should be verified in context
                if re.search(pattern, context, re.IGNORECASE):
                    return True
                # Check citations
                for citation in citations:
                    citation_text = citation.get('content', '')
                    if re.search(pattern, citation_text, re.IGNORECASE):
                        return True
                # Aviation fact not found in context - not grounded
                return False
        
        # Generic statements are often grounded
        generic_patterns = [
            r'^(?:it is|this is|that is|there are|there is)',
            r'^(?:typically|usually|generally|often)',
            r'^(?:according to|based on|as per)'
        ]
        
        for pattern in generic_patterns:
            if re.search(pattern, sentence, re.IGNORECASE):
                return True
        
        return True  # Default: assume grounded if no specific facts
    
    def _calculate_citation_coverage(self, answer: str, citations: List[Dict[str, Any]]) -> float:
        """Calculate how well citations cover the answer content."""
        
        if not citations:
            return 0.0
        
        # Look for citation markers in answer
        citation_markers = re.findall(r'\[(\d+)\]|\((\d+)\)|source:\s*(\w+)', answer, re.IGNORECASE)
        
        if not citation_markers:
            # No explicit citations - check for implicit references
            citation_words = set()
            for citation in citations:
                title = citation.get('title', '')
                citation_words.update(title.lower().split())
            
            answer_words = set(answer.lower().split())
            overlap = len(citation_words.intersection(answer_words))
            return min(1.0, overlap / 10)  # Normalize
        
        # Has explicit citations
        unique_citations = set()
        for marker_group in citation_markers:
            for marker in marker_group:
                if marker:
                    unique_citations.add(marker)
        
        # Coverage = citations used / citations available
        coverage = len(unique_citations) / len(citations)
        return min(1.0, coverage)
    
    def _detect_hallucinations(self, answer: str, context: str) -> float:
        """Detect potential hallucinations in answer."""
        
        hallucination_indicators = [
            r'I believe|I think|I assume|probably|might be',  # Uncertainty
            r'according to my knowledge|as I recall',  # Memory claims
            r'it is well known that|everyone knows',  # Unsupported claims
        ]
        
        hallucination_score = 0.0
        
        for pattern in hallucination_indicators:
            matches = len(re.findall(pattern, answer, re.IGNORECASE))
            hallucination_score += matches * 0.1
        
        # Check for specific numbers/facts not in context
        numbers_in_answer = re.findall(r'\d+\.?\d*', answer)
        numbers_in_context = re.findall(r'\d+\.?\d*', context)
        
        unsupported_numbers = set(numbers_in_answer) - set(numbers_in_context)
        hallucination_score += len(unsupported_numbers) * 0.05
        
        return min(1.0, hallucination_score)
    
    def calculate_brevity_score(self, text: str, target_length: int = 200) -> float:
        """Calculate brevity score - penalize excessive length."""
        
        actual_length = len(text.split())
        
        if actual_length <= target_length:
            return 1.0
        
        # Soft penalty for going over target
        excess_ratio = (actual_length - target_length) / target_length
        penalty = min(0.5, excess_ratio * 0.3)  # Max 50% penalty
        
        return max(0.5, 1.0 - penalty)
    
    def calculate_structure_score(self, text: str) -> float:
        """Calculate structure score - reward good formatting."""
        
        score = 0.0
        
        # Bullet points or numbered lists
        if re.search(r'^[\s]*[-•*]\s', text, re.MULTILINE):
            score += 0.3
        elif re.search(r'^[\s]*\d+[\.\)]\s', text, re.MULTILINE):
            score += 0.3
        
        # Clear sections or headers
        if re.search(r'^[A-Z][^.!?]*:[\s]*$', text, re.MULTILINE):
            score += 0.2
        
        # "Next steps" or "Recommendations" section
        if re.search(r'(?:next steps?|recommendations?|actions?):?', text, re.IGNORECASE):
            score += 0.2
        
        # Good paragraph structure
        paragraphs = text.split('\n\n')
        if 2 <= len(paragraphs) <= 4:
            score += 0.2
        
        # Proper sentence structure
        sentences = self._split_sentences(text)
        if sentences and all(len(s.split()) >= 3 for s in sentences):
            score += 0.1
        
        return min(1.0, score)
    
    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        # Simple sentence splitting
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def evaluate_pair(
        self,
        chosen: str,
        rejected: str,
        context: str = "",
        chosen_citations: List[Dict[str, Any]] = None,
        rejected_citations: List[Dict[str, Any]] = None,
        user_rating_chosen: Optional[float] = None,
        user_rating_rejected: Optional[float] = None
    ) -> Dict[str, Any]:
        """Evaluate a preference pair."""
        
        chosen_reward = self.calculate_reward(
            chosen, context, chosen_citations, user_rating_chosen
        )
        rejected_reward = self.calculate_reward(
            rejected, context, rejected_citations, user_rating_rejected
        )
        
        # Calculate preference strength
        reward_diff = chosen_reward['total_reward'] - rejected_reward['total_reward']
        preference_strength = abs(reward_diff)
        
        return {
            'chosen_reward': chosen_reward,
            'rejected_reward': rejected_reward,
            'reward_difference': reward_diff,
            'preference_strength': preference_strength,
            'is_correct_preference': reward_diff > 0
        }


def create_reward_model() -> TextRewardModel:
    """Factory function to create reward model."""
    return TextRewardModel()
