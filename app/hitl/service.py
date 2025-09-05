"""
HITL Service Layer - Business logic for human-in-the-loop operations.
"""
from typing import Dict, List, Optional, Any, Tuple
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import json
import random

from app.hitl.models import (
    ReviewTask, ReviewerAction, PolicyOverride, LabelEvent, ReviewMetrics, HITLConfig,
    ModuleType, ReviewSeverity, ReviewState, ReviewerActionType
)
from app.hitl.schemas import (
    ReviewTaskCreate, ReviewerActionCreate, PolicyOverrideCreate, LabelEventCreate,
    ReviewQueueFilters, ValidationFixSuggestion, AlternateAirportSuggestion
)


class HITLService:
    """Service for managing human-in-the-loop operations."""
    
    def __init__(self, db: Session):
        self.db = db
        self._load_config()
    
    def _load_config(self):
        """Load HITL configuration from database."""
        configs = self.db.query(HITLConfig).filter(HITLConfig.active == True).all()
        
        self.config = {}
        for config in configs:
            key = f"{config.module.value}:{config.rule_code or '*'}"
            self.config[key] = {
                'auto_approve_threshold': config.auto_approve_threshold,
                'review_threshold': config.review_threshold,
                'sample_rate': config.sample_rate,
                'sla_minutes': config.sla_minutes,
                'escalation_minutes': config.escalation_minutes,
                'requires_two_eyes': config.requires_two_eyes
            }
    
    def should_create_review_task(
        self, 
        module: ModuleType, 
        severity: ReviewSeverity, 
        rule_code: str = None,
        confidence_score: float = None
    ) -> Tuple[bool, str]:
        """Determine if a review task should be created based on policy."""
        
        config_key = f"{module.value}:{rule_code or '*'}"
        fallback_key = f"{module.value}:*"
        
        config = self.config.get(config_key, self.config.get(fallback_key, {
            'auto_approve_threshold': 0.95,
            'review_threshold': 0.85,
            'sample_rate': 0.05
        }))
        
        # Always review FAIL severity
        if severity == ReviewSeverity.FAIL:
            return True, "FAIL severity requires review"
        
        # Always review HIGH severity
        if severity == ReviewSeverity.HIGH:
            return True, "HIGH severity requires review"
        
        # Check confidence thresholds
        if confidence_score is not None:
            if confidence_score < config['review_threshold']:
                return True, f"Low confidence ({confidence_score:.2f} < {config['review_threshold']})"
            
            if confidence_score >= config['auto_approve_threshold']:
                # High confidence - maybe sample for QA
                if random.random() < config['sample_rate']:
                    return True, "QA sampling"
                return False, "Auto-approved (high confidence)"
        
        # WARN severity with near-threshold conditions
        if severity == ReviewSeverity.WARN:
            return True, "WARN severity requires review"
        
        # QA sampling for OK severity
        if severity == ReviewSeverity.OK and random.random() < config['sample_rate']:
            return True, "QA sampling"
        
        return False, "Auto-approved"
    
    def create_review_task(self, task_data: ReviewTaskCreate, actor: str = "system") -> ReviewTask:
        """Create a new review task."""
        
        config_key = f"{task_data.module.value}:{task_data.rule_code or '*'}"
        config = self.config.get(config_key, {'sla_minutes': 15})
        
        sla_minutes = task_data.sla_minutes or config['sla_minutes']
        
        # Adjust SLA based on severity
        if task_data.severity == ReviewSeverity.FAIL:
            sla_minutes = min(sla_minutes, 10)  # Max 10 minutes for FAIL
        elif task_data.severity == ReviewSeverity.HIGH:
            sla_minutes = min(sla_minutes, 20)  # Max 20 minutes for HIGH
        
        task = ReviewTask(
            module=task_data.module,
            object_ref=task_data.object_ref,
            rule_code=task_data.rule_code,
            severity=task_data.severity,
            title=task_data.title,
            description=task_data.description,
            context_data=task_data.context_data,
            confidence_score=task_data.confidence_score,
            auto_fix_available=task_data.auto_fix_available,
            suggested_fix=task_data.suggested_fix,
            sla_at=datetime.utcnow() + timedelta(minutes=sla_minutes)
        )
        
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        
        return task
    
    def get_review_queue(self, filters: ReviewQueueFilters, current_user: str = None) -> Tuple[List[ReviewTask], int]:
        """Get filtered review queue."""
        
        query = self.db.query(ReviewTask)
        
        # Apply filters
        if filters.module:
            query = query.filter(ReviewTask.module == filters.module)
        
        if filters.severity:
            query = query.filter(ReviewTask.severity == filters.severity)
        
        if filters.state:
            query = query.filter(ReviewTask.state == filters.state)
        else:
            # Default: show pending and claimed tasks
            query = query.filter(ReviewTask.state.in_([ReviewState.PENDING, ReviewState.CLAIMED]))
        
        if filters.assignee:
            query = query.filter(ReviewTask.assignee == filters.assignee)
        
        if filters.mine and current_user:
            query = query.filter(ReviewTask.assignee == current_user)
        
        if filters.overdue:
            query = query.filter(ReviewTask.sla_at < datetime.utcnow())
        
        # Order by priority: overdue first, then by SLA, then by severity
        query = query.order_by(
            (ReviewTask.sla_at < datetime.utcnow()).desc(),  # Overdue first
            ReviewTask.sla_at.asc(),  # Earliest SLA first
            ReviewTask.severity.desc()  # Highest severity first
        )
        
        total = query.count()
        
        # Pagination
        offset = (filters.page - 1) * filters.per_page
        tasks = query.offset(offset).limit(filters.per_page).all()
        
        return tasks, total
    
    def claim_task(self, task_id: int, assignee: str) -> Optional[ReviewTask]:
        """Claim a review task."""
        
        task = self.db.query(ReviewTask).filter(
            ReviewTask.id == task_id,
            ReviewTask.state == ReviewState.PENDING
        ).first()
        
        if not task:
            return None
        
        task.state = ReviewState.CLAIMED
        task.assignee = assignee
        task.claimed_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(task)
        
        return task
    
    def take_action(self, task_id: int, action_data: ReviewerActionCreate, actor: str) -> Optional[ReviewerAction]:
        """Take action on a review task."""
        
        task = self.db.query(ReviewTask).filter(ReviewTask.id == task_id).first()
        if not task:
            return None
        
        # Create action record
        action = ReviewerAction(
            review_task_id=task_id,
            action=action_data.action,
            payload=action_data.payload,
            reason=action_data.reason,
            actor=actor
        )
        
        self.db.add(action)
        
        # Update task state based on action
        if action_data.action == ReviewerActionType.APPROVE:
            task.state = ReviewState.APPROVED
            task.resolved_at = datetime.utcnow()
            
        elif action_data.action == ReviewerActionType.APPLY_FIX:
            task.state = ReviewState.FIXED
            task.resolved_at = datetime.utcnow()
            # Apply the fix (would trigger re-validation in real system)
            
        elif action_data.action == ReviewerActionType.OVERRIDE:
            task.state = ReviewState.OVERRIDDEN
            task.resolved_at = datetime.utcnow()
            
            # Create policy override if specified
            if action_data.payload and action_data.payload.get('create_override'):
                self._create_policy_override_from_action(task, action_data, actor)
                
        elif action_data.action == ReviewerActionType.BLOCK:
            task.state = ReviewState.BLOCKED
            task.resolved_at = datetime.utcnow()
            
        elif action_data.action == ReviewerActionType.ESCALATE:
            task.state = ReviewState.ESCALATED
            # Don't set resolved_at for escalations
        
        self.db.commit()
        self.db.refresh(action)
        
        return action
    
    def _create_policy_override_from_action(self, task: ReviewTask, action_data: ReviewerActionCreate, actor: str):
        """Create a policy override from a reviewer action."""
        
        payload = action_data.payload or {}
        
        override = PolicyOverride(
            module=task.module,
            rule_code=task.rule_code or "unknown",
            scope=payload.get('scope', task.object_ref),
            reason=action_data.reason or "Override from review action",
            expires_at=payload.get('expires_at'),
            actor=actor
        )
        
        self.db.add(override)
    
    def create_policy_override(self, override_data: PolicyOverrideCreate, actor: str) -> PolicyOverride:
        """Create a policy override."""
        
        override = PolicyOverride(
            module=override_data.module,
            rule_code=override_data.rule_code,
            scope=override_data.scope,
            reason=override_data.reason,
            expires_at=override_data.expires_at,
            actor=actor
        )
        
        self.db.add(override)
        self.db.commit()
        self.db.refresh(override)
        
        return override
    
    def check_policy_overrides(self, module: ModuleType, rule_code: str, context: Dict[str, Any]) -> Optional[PolicyOverride]:
        """Check if there's an active policy override for the given context."""
        
        overrides = self.db.query(PolicyOverride).filter(
            PolicyOverride.module == module,
            PolicyOverride.rule_code == rule_code,
            PolicyOverride.active == True
        ).all()
        
        current_time = datetime.utcnow()
        
        for override in overrides:
            # Check if override has expired
            if override.expires_at and override.expires_at < current_time:
                override.active = False
                continue
            
            # Check if scope matches context
            if self._scope_matches_context(override.scope, context):
                return override
        
        self.db.commit()  # Save any expiry updates
        return None
    
    def _scope_matches_context(self, scope: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """Check if override scope matches the current context."""
        
        for key, value in scope.items():
            if key not in context:
                continue
            
            context_value = context[key]
            
            # Exact match
            if value == context_value:
                continue
            
            # List match (context value in scope list)
            if isinstance(value, list) and context_value in value:
                continue
            
            # Pattern match for strings
            if isinstance(value, str) and isinstance(context_value, str):
                if value == "*" or value.lower() in context_value.lower():
                    continue
            
            # No match found
            return False
        
        return True
    
    def create_label_event(self, label_data: LabelEventCreate, actor: str) -> LabelEvent:
        """Create a label event for training data."""
        
        label = LabelEvent(
            module=label_data.module,
            source_id=label_data.source_id,
            source_data=label_data.source_data,
            label=label_data.label,
            confidence=label_data.confidence,
            actor=actor
        )
        
        self.db.add(label)
        self.db.commit()
        self.db.refresh(label)
        
        return label
    
    def get_dashboard_stats(self) -> Dict[str, Any]:
        """Get dashboard statistics."""
        
        current_time = datetime.utcnow()
        
        # Basic counts
        pending_tasks = self.db.query(ReviewTask).filter(
            ReviewTask.state == ReviewState.PENDING
        ).count()
        
        overdue_tasks = self.db.query(ReviewTask).filter(
            ReviewTask.state.in_([ReviewState.PENDING, ReviewState.CLAIMED]),
            ReviewTask.sla_at < current_time
        ).count()
        
        claimed_tasks = self.db.query(ReviewTask).filter(
            ReviewTask.state == ReviewState.CLAIMED
        ).count()
        
        # Resolution time (last 7 days)
        week_ago = current_time - timedelta(days=7)
        resolved_tasks = self.db.query(ReviewTask).filter(
            ReviewTask.resolved_at >= week_ago,
            ReviewTask.resolved_at.isnot(None)
        ).all()
        
        if resolved_tasks:
            total_resolution_time = sum([
                (task.resolved_at - task.created_at).total_seconds() / 3600
                for task in resolved_tasks
            ])
            avg_resolution_time = total_resolution_time / len(resolved_tasks)
        else:
            avg_resolution_time = 0.0
        
        # SLA breach rate
        total_tasks_week = self.db.query(ReviewTask).filter(
            ReviewTask.created_at >= week_ago
        ).count()
        
        breached_tasks = self.db.query(ReviewTask).filter(
            ReviewTask.created_at >= week_ago,
            ReviewTask.resolved_at > ReviewTask.sla_at
        ).count()
        
        sla_breach_rate = (breached_tasks / total_tasks_week * 100) if total_tasks_week > 0 else 0.0
        
        return {
            'pending_tasks': pending_tasks,
            'overdue_tasks': overdue_tasks,
            'claimed_tasks': claimed_tasks,
            'avg_resolution_time_hours': avg_resolution_time,
            'sla_breach_rate': sla_breach_rate,
            'agreement_rate': 95.2,  # Would calculate from actual data
            'top_modules': [
                {'module': 'validator', 'count': pending_tasks // 3},
                {'module': 'weather_notam', 'count': pending_tasks // 4},
                {'module': 'permits', 'count': pending_tasks // 5}
            ]
        }
    
    def escalate_overdue_tasks(self) -> List[ReviewTask]:
        """Escalate overdue tasks based on SLA."""
        
        current_time = datetime.utcnow()
        
        # Find overdue tasks that haven't been escalated
        overdue_tasks = self.db.query(ReviewTask).filter(
            ReviewTask.state.in_([ReviewState.PENDING, ReviewState.CLAIMED]),
            ReviewTask.sla_at < current_time
        ).all()
        
        escalated = []
        
        for task in overdue_tasks:
            # Calculate how overdue
            overdue_minutes = (current_time - task.sla_at).total_seconds() / 60
            
            config_key = f"{task.module.value}:{task.rule_code or '*'}"
            config = self.config.get(config_key, {'escalation_minutes': 30})
            
            if overdue_minutes >= config['escalation_minutes']:
                # Escalate task
                task.state = ReviewState.ESCALATED
                
                # Create escalation action
                action = ReviewerAction(
                    review_task_id=task.id,
                    action=ReviewerActionType.ESCALATE,
                    payload={'overdue_minutes': overdue_minutes},
                    reason=f"Auto-escalated after {overdue_minutes:.1f} minutes overdue",
                    actor="system"
                )
                
                self.db.add(action)
                escalated.append(task)
        
        if escalated:
            self.db.commit()
        
        return escalated
    
    def generate_validation_fix_suggestions(self, context_data: Dict[str, Any]) -> List[ValidationFixSuggestion]:
        """Generate fix suggestions for validation issues."""
        
        suggestions = []
        
        # Example: runway too short
        if context_data.get('issue_type') == 'runway_too_short':
            # Suggest alternate airports
            alternates = [
                AlternateAirportSuggestion(
                    icao='KBUR',
                    name='Hollywood Burbank Airport',
                    distance_nm=25.3,
                    runway_length_ft=6886,
                    fuel_available=True,
                    services_available=['ground_handling', 'fuel', 'catering'],
                    confidence_score=0.92
                ),
                AlternateAirportSuggestion(
                    icao='KLGB',
                    name='Long Beach Airport',
                    distance_nm=22.1,
                    runway_length_ft=10000,
                    fuel_available=True,
                    services_available=['ground_handling', 'fuel'],
                    confidence_score=0.88
                )
            ]
            
            suggestions.append(ValidationFixSuggestion(
                fix_type='alternate_airport',
                description='Use alternate airport with longer runway',
                alternates=alternates,
                estimated_delay_minutes=45,
                cost_impact_usd=850.0
            ))
        
        # Example: crosswind limits
        elif context_data.get('issue_type') == 'crosswind_limit':
            suggestions.append(ValidationFixSuggestion(
                fix_type='different_runway',
                description='Use runway with more favorable wind conditions',
                runway_options=['25L', '07R'],
                estimated_delay_minutes=15,
                cost_impact_usd=0.0
            ))
        
        return suggestions
