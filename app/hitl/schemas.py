"""
HITL Pydantic schemas for API requests and responses.
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum

from app.hitl.models import ModuleType, ReviewSeverity, ReviewState, ReviewerActionType


class ReviewTaskCreate(BaseModel):
    """Schema for creating a review task."""
    module: ModuleType
    object_ref: Dict[str, Any]
    rule_code: Optional[str] = None
    severity: ReviewSeverity
    title: str = Field(..., max_length=200)
    description: Optional[str] = None
    context_data: Optional[Dict[str, Any]] = None
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    auto_fix_available: bool = False
    suggested_fix: Optional[Dict[str, Any]] = None
    sla_minutes: int = Field(15, ge=1, le=1440)  # 1 minute to 24 hours


class ReviewTaskResponse(BaseModel):
    """Schema for review task responses."""
    id: int
    module: ModuleType
    object_ref: Dict[str, Any]
    rule_code: Optional[str]
    severity: ReviewSeverity
    state: ReviewState
    assignee: Optional[str]
    claimed_at: Optional[datetime]
    sla_at: datetime
    title: str
    description: Optional[str]
    context_data: Optional[Dict[str, Any]]
    confidence_score: Optional[float]
    auto_fix_available: bool
    suggested_fix: Optional[Dict[str, Any]]
    created_at: datetime
    resolved_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class ReviewTaskList(BaseModel):
    """Schema for paginated review task list."""
    tasks: List[ReviewTaskResponse]
    total: int
    page: int
    per_page: int
    has_next: bool
    has_prev: bool


class ReviewTaskClaim(BaseModel):
    """Schema for claiming a review task."""
    assignee: str


class ReviewerActionCreate(BaseModel):
    """Schema for creating a reviewer action."""
    action: ReviewerActionType
    payload: Optional[Dict[str, Any]] = None
    reason: Optional[str] = None


class ReviewerActionResponse(BaseModel):
    """Schema for reviewer action responses."""
    id: int
    review_task_id: int
    action: ReviewerActionType
    payload: Optional[Dict[str, Any]]
    reason: Optional[str]
    actor: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class PolicyOverrideCreate(BaseModel):
    """Schema for creating a policy override."""
    module: ModuleType
    rule_code: str
    scope: Dict[str, Any]  # e.g., {"airport": "KLAX", "valid_until": "2024-12-31"}
    reason: str = Field(..., min_length=10)  # Require meaningful reason
    expires_at: Optional[datetime] = None


class PolicyOverrideResponse(BaseModel):
    """Schema for policy override responses."""
    id: int
    module: ModuleType
    rule_code: str
    scope: Dict[str, Any]
    reason: str
    expires_at: Optional[datetime]
    active: bool
    actor: str
    created_at: datetime
    approved_by: Optional[str]
    approved_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class LabelEventCreate(BaseModel):
    """Schema for creating a label event."""
    module: ModuleType
    source_id: str
    source_data: Dict[str, Any]
    label: str
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)


class LabelEventResponse(BaseModel):
    """Schema for label event responses."""
    id: int
    module: ModuleType
    source_id: str
    source_data: Dict[str, Any]
    label: str
    confidence: Optional[float]
    actor: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class ReviewQueueFilters(BaseModel):
    """Schema for review queue filtering."""
    module: Optional[ModuleType] = None
    severity: Optional[ReviewSeverity] = None
    state: Optional[ReviewState] = None
    assignee: Optional[str] = None
    mine: bool = False  # Show only tasks assigned to current user
    overdue: bool = False  # Show only overdue tasks
    page: int = Field(1, ge=1)
    per_page: int = Field(20, ge=1, le=100)


class ReviewMetricsResponse(BaseModel):
    """Schema for review metrics."""
    date: datetime
    module: ModuleType
    tasks_created: int
    tasks_resolved: int
    avg_resolution_time_minutes: Optional[float]
    sla_breaches: int
    auto_approved: int
    human_approved: int
    overridden: int
    blocked: int
    false_positives: int
    false_negatives: int
    agreement_rate: Optional[float]
    
    class Config:
        from_attributes = True


class HITLDashboardStats(BaseModel):
    """Schema for HITL dashboard statistics."""
    pending_tasks: int
    overdue_tasks: int
    claimed_tasks: int
    avg_resolution_time_hours: float
    sla_breach_rate: float
    agreement_rate: float
    top_modules: List[Dict[str, Any]]  # Module name and task count
    recent_escalations: List[Dict[str, Any]]


class NOTAMLabel(BaseModel):
    """Schema for NOTAM labeling."""
    notam_id: str
    notam_text: str
    label: str = Field(..., regex=r'^(RUNWAY_CLOSED|TAXIWAY_CLOSED|NAVAID_OUT|INFO|OTHER)$')
    confidence: float = Field(..., ge=0.0, le=1.0)


class AlternateAirportSuggestion(BaseModel):
    """Schema for alternate airport suggestions."""
    icao: str
    name: str
    distance_nm: float
    runway_length_ft: int
    fuel_available: bool
    services_available: List[str]
    confidence_score: float


class ValidationFixSuggestion(BaseModel):
    """Schema for validation fix suggestions."""
    fix_type: str  # 'alternate_airport', 'different_runway', 'fuel_stop'
    description: str
    alternates: Optional[List[AlternateAirportSuggestion]] = None
    runway_options: Optional[List[str]] = None
    estimated_delay_minutes: Optional[int] = None
    cost_impact_usd: Optional[float] = None
