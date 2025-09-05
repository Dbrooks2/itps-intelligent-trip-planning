"""
Reward models for structured outputs (alternates, rankings, etc.).
"""
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class AlternateRewardModel:
    """Reward model for alternate airport suggestions."""
    
    def __init__(self):
        # Reward weights
        self.acceptance_weight = 1.0
        self.risk_penalty_weight = 0.5
        self.fuel_penalty_weight = 0.2
        self.time_penalty_weight = 0.1
    
    def calculate_reward(
        self,
        alternate: Dict[str, Any],
        context: Dict[str, Any],
        was_accepted: bool = False,
        baseline_risk: float = 0.0,
        baseline_fuel: float = 0.0,
        baseline_time: float = 0.0
    ) -> float:
        """Calculate reward for alternate airport suggestion."""
        
        reward = 0.0
        
        # Base reward for acceptance
        if was_accepted:
            reward += self.acceptance_weight
        
        # Risk improvement reward/penalty
        alternate_risk = alternate.get('risk_score', 50.0)
        risk_delta = (alternate_risk - baseline_risk) / 10.0  # Normalize to ~[-10, 10]
        reward -= self.risk_penalty_weight * max(0, risk_delta)  # Penalty for higher risk
        
        # Fuel penalty (extra fuel needed)
        fuel_pct_extra = alternate.get('fuel_extra_pct', 0.0)
        reward -= self.fuel_penalty_weight * (fuel_pct_extra / 100.0)
        
        # Time penalty (extra block time)
        time_extra_pct = alternate.get('block_time_extra_pct', 0.0)
        reward -= self.time_penalty_weight * (time_extra_pct / 100.0)
        
        # Normalize to [-1, 1] range
        reward = np.tanh(reward)
        
        return reward
    
    def calculate_pairwise_reward(
        self,
        chosen_alternate: Dict[str, Any],
        rejected_alternate: Dict[str, Any],
        context: Dict[str, Any]
    ) -> float:
        """Calculate pairwise reward (chosen vs rejected)."""
        
        chosen_reward = self.calculate_reward(
            chosen_alternate, 
            context, 
            was_accepted=True
        )
        
        rejected_reward = self.calculate_reward(
            rejected_alternate, 
            context, 
            was_accepted=False
        )
        
        return chosen_reward - rejected_reward
    
    def extract_features(
        self,
        alternate: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, float]:
        """Extract features for ML ranking model."""
        
        features = {}
        
        # Alternate characteristics
        features['distance_nm'] = alternate.get('distance_nm', 0.0)
        features['runway_length_ft'] = alternate.get('runway_length_ft', 0.0)
        features['services_count'] = len(alternate.get('services_available', []))
        features['fuel_available'] = 1.0 if alternate.get('fuel_available', False) else 0.0
        features['confidence_score'] = alternate.get('confidence_score', 0.5)
        
        # Context-relative features
        original_airport = context.get('destination', '')
        if original_airport and alternate.get('icao'):
            # Distance from original (would need actual calculation)
            features['distance_from_original'] = alternate.get('distance_nm', 0.0)
        
        # Historical performance
        features['historical_acceptance_rate'] = self._get_historical_acceptance(
            alternate.get('icao', ''), context
        )
        
        # Weather factors
        features['weather_risk_delta'] = alternate.get('risk_score', 50.0) - context.get('baseline_risk', 50.0)
        
        # Operational factors
        features['fuel_extra_pct'] = alternate.get('fuel_extra_pct', 0.0)
        features['block_time_extra_pct'] = alternate.get('block_time_extra_pct', 0.0)
        
        return features
    
    def _get_historical_acceptance(self, icao: str, context: Dict[str, Any]) -> float:
        """Get historical acceptance rate for this airport (mock)."""
        # In real implementation, would query database
        airport_scores = {
            'KBUR': 0.85,
            'KLGB': 0.78,
            'KSNA': 0.72,
            'KONT': 0.65,
        }
        return airport_scores.get(icao, 0.5)


class VendorEmailRewardModel:
    """Reward model for vendor email generation."""
    
    def __init__(self):
        self.response_weight = 0.7
        self.acceptance_weight = 0.3
        self.spam_penalty = 1.0
    
    def calculate_reward(
        self,
        email_content: str,
        vendor_response_data: Dict[str, Any]
    ) -> float:
        """Calculate reward for vendor email."""
        
        reward = 0.0
        
        # Response rate reward
        responded_in_2h = vendor_response_data.get('responded_in_2h', False)
        if responded_in_2h:
            reward += self.response_weight
        
        # Quote acceptance reward
        quote_accepted = vendor_response_data.get('quote_accepted', False)
        if quote_accepted:
            reward += self.acceptance_weight
        
        # Spam/complaints penalty
        spam_flagged = vendor_response_data.get('spam_flagged', False)
        if spam_flagged:
            reward -= self.spam_penalty
        
        # Email quality factors
        reward += self._assess_email_quality(email_content)
        
        return np.tanh(reward)  # Normalize to [-1, 1]
    
    def _assess_email_quality(self, email_content: str) -> float:
        """Assess email quality factors."""
        
        quality_score = 0.0
        
        # Length check (not too short, not too long)
        word_count = len(email_content.split())
        if 50 <= word_count <= 200:
            quality_score += 0.1
        elif word_count < 30 or word_count > 300:
            quality_score -= 0.1
        
        # Professional tone indicators
        professional_phrases = [
            'please provide', 'thank you', 'appreciate', 'professional',
            'requirements', 'specifications', 'quote', 'proposal'
        ]
        
        for phrase in professional_phrases:
            if phrase in email_content.lower():
                quality_score += 0.02
        
        # Avoid pushy language
        pushy_phrases = [
            'urgent', 'asap', 'immediately', 'must respond',
            'time sensitive', 'deadline'
        ]
        
        for phrase in pushy_phrases:
            if phrase in email_content.lower():
                quality_score -= 0.05
        
        # Clear structure
        if '\n\n' in email_content:  # Paragraphs
            quality_score += 0.05
        
        if any(marker in email_content for marker in ['•', '-', '1.', '2.']):  # Lists
            quality_score += 0.05
        
        return quality_score


class RankingRewardModel:
    """Generic ranking reward model."""
    
    def __init__(self, ranking_type: str = "alternates"):
        self.ranking_type = ranking_type
    
    def calculate_ndcg(
        self,
        predicted_ranking: List[int],
        true_ranking: List[int],
        k: int = 3
    ) -> float:
        """Calculate Normalized Discounted Cumulative Gain."""
        
        if not predicted_ranking or not true_ranking:
            return 0.0
        
        # Calculate DCG for predicted ranking
        dcg = 0.0
        for i, item_id in enumerate(predicted_ranking[:k]):
            if item_id in true_ranking:
                relevance = len(true_ranking) - true_ranking.index(item_id)
                dcg += relevance / np.log2(i + 2)  # i+2 because log2(1) = 0
        
        # Calculate ideal DCG
        ideal_ranking = sorted(true_ranking, reverse=True)
        idcg = 0.0
        for i, relevance in enumerate(ideal_ranking[:k]):
            idcg += relevance / np.log2(i + 2)
        
        return dcg / idcg if idcg > 0 else 0.0
    
    def calculate_ranking_reward(
        self,
        predicted_items: List[Dict[str, Any]],
        chosen_item: Dict[str, Any],
        context: Dict[str, Any]
    ) -> float:
        """Calculate reward for ranking quality."""
        
        if not predicted_items:
            return 0.0
        
        # Find position of chosen item in predicted ranking
        chosen_id = chosen_item.get('id') or chosen_item.get('icao')
        if not chosen_id:
            return 0.0
        
        chosen_position = None
        for i, item in enumerate(predicted_items):
            item_id = item.get('id') or item.get('icao')
            if item_id == chosen_id:
                chosen_position = i
                break
        
        if chosen_position is None:
            return 0.0  # Chosen item not in predicted list
        
        # Reward higher positions more
        total_items = len(predicted_items)
        position_score = (total_items - chosen_position) / total_items
        
        return position_score
    
    def calculate_pairwise_ranking_loss(
        self,
        item_a_features: Dict[str, float],
        item_b_features: Dict[str, float],
        a_preferred: bool
    ) -> float:
        """Calculate pairwise ranking loss for training."""
        
        # Simple linear scoring (would be learned in practice)
        feature_weights = {
            'distance_nm': -0.1,  # Closer is better
            'runway_length_ft': 0.0001,  # Longer is better
            'services_count': 0.2,  # More services better
            'fuel_available': 0.3,  # Fuel availability important
            'confidence_score': 0.4,  # Higher confidence better
            'historical_acceptance_rate': 0.5,  # Historical performance
        }
        
        def score_item(features):
            score = 0.0
            for feature, value in features.items():
                weight = feature_weights.get(feature, 0.0)
                score += weight * value
            return score
        
        score_a = score_item(item_a_features)
        score_b = score_item(item_b_features)
        
        # Predicted preference
        predicted_a_better = score_a > score_b
        
        # Loss (0 if correct, positive if wrong)
        if a_preferred == predicted_a_better:
            return 0.0
        else:
            return abs(score_a - score_b)  # Larger difference = larger loss


def create_alternate_reward_model() -> AlternateRewardModel:
    """Factory function for alternate reward model."""
    return AlternateRewardModel()


def create_vendor_email_reward_model() -> VendorEmailRewardModel:
    """Factory function for vendor email reward model."""
    return VendorEmailRewardModel()


def create_ranking_reward_model(ranking_type: str = "alternates") -> RankingRewardModel:
    """Factory function for ranking reward model."""
    return RankingRewardModel(ranking_type)
