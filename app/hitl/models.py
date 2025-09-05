"""
HITL Data Models for ITPS.
Tracks review tasks, reviewer actions, policy overrides, and learning data.
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Boolean, ForeignKey, Enum as SQLEnum, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum

Base = declarative_base()


class ModuleType(Enum):
    """ITPS modules that can generate review tasks."""
    VALIDATOR = "validator"
    WEATHER_NOTAM = "weather_notam"
    PERMITS = "permits"
    SCHEDULER = "scheduler"
    VENDORS = "vendors"
    DOCS_OCR = "docs_ocr"
    BILLING = "billing"


class ReviewSeverity(Enum):
    """Severity levels for review tasks."""
    OK = "ok"
    WARN = "warn"
    FAIL = "fail"
    HIGH = "high"
    QA_SAMPLE = "qa_sample"


class ReviewState(Enum):
    """Review task states."""
    PENDING = "pending"
    CLAIMED = "claimed"
    APPROVED = "approved"
    OVERRIDDEN = "overridden"
    BLOCKED = "blocked"
    FIXED = "fixed"
    ESCALATED = "escalated"


class ReviewerActionType(Enum):
    """Types of reviewer actions."""
    APPROVE = "approve"
    APPLY_FIX = "apply_fix"
    OVERRIDE = "override"
    COMMENT = "comment"
    BLOCK = "block"
    ESCALATE = "escalate"


class ReviewTask(Base):
    """Review task requiring human intervention."""
    __tablename__ = 'review_tasks'
    
    id = Column(Integer, primary_key=True)
    
    # Task identification
    module = Column(SQLEnum(ModuleType), nullable=False, index=True)
    object_ref = Column(JSON, nullable=False)  # Reference to source object (flight_id, etc.)
    rule_code = Column(String(100), index=True)  # Specific rule that triggered
    
    # Severity and state
    severity = Column(SQLEnum(ReviewSeverity), nullable=False, index=True)
    state = Column(SQLEnum(ReviewState), default=ReviewState.PENDING, index=True)
    
    # Assignment and timing
    assignee = Column(String(100), index=True)
    claimed_at = Column(DateTime)
    sla_at = Column(DateTime, nullable=False, index=True)  # SLA deadline
    
    # Content
    title = Column(String(200), nullable=False)
    description = Column(Text)
    context_data = Column(JSON)  # Additional context for UI
    
    # Confidence and automation
    confidence_score = Column(Float)  # 0.0-1.0 confidence in automated decision
    auto_fix_available = Column(Boolean, default=False)
    suggested_fix = Column(JSON)  # Suggested automated fix
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    resolved_at = Column(DateTime)
    
    # Relationships
    actions = relationship("ReviewerAction", back_populates="task", cascade="all, delete-orphan")


class ReviewerAction(Base):
    """Actions taken by reviewers on tasks."""
    __tablename__ = 'reviewer_actions'
    
    id = Column(Integer, primary_key=True)
    review_task_id = Column(Integer, ForeignKey('review_tasks.id'), nullable=False)
    
    # Action details
    action = Column(SQLEnum(ReviewerActionType), nullable=False)
    payload = Column(JSON)  # Action-specific data
    reason = Column(Text)  # Human rationale
    
    # Actor and timing
    actor = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    task = relationship("ReviewTask", back_populates="actions")


class PolicyOverride(Base):
    """Policy overrides for bypassing rules."""
    __tablename__ = 'policy_overrides'
    
    id = Column(Integer, primary_key=True)
    
    # Override scope
    module = Column(SQLEnum(ModuleType), nullable=False, index=True)
    rule_code = Column(String(100), nullable=False, index=True)
    scope = Column(JSON, nullable=False)  # Scope conditions (airport, aircraft, date range)
    
    # Override details
    reason = Column(Text, nullable=False)
    expires_at = Column(DateTime, index=True)  # Optional expiry
    active = Column(Boolean, default=True, index=True)
    
    # Actor and timing
    actor = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    approved_by = Column(String(100))  # For two-eyes approval
    approved_at = Column(DateTime)


class LabelEvent(Base):
    """Human labels for training ML models."""
    __tablename__ = 'label_events'
    
    id = Column(Integer, primary_key=True)
    
    # Source data
    module = Column(SQLEnum(ModuleType), nullable=False, index=True)
    source_id = Column(String(200), nullable=False)  # ID of labeled object
    source_data = Column(JSON)  # Original data that was labeled
    
    # Label
    label = Column(String(100), nullable=False, index=True)
    confidence = Column(Float)  # Human confidence in label
    
    # Metadata
    actor = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class ReviewMetrics(Base):
    """Aggregated metrics for HITL performance."""
    __tablename__ = 'review_metrics'
    
    id = Column(Integer, primary_key=True)
    
    # Time period
    date = Column(DateTime, nullable=False, index=True)
    module = Column(SQLEnum(ModuleType), nullable=False, index=True)
    
    # Queue metrics
    tasks_created = Column(Integer, default=0)
    tasks_resolved = Column(Integer, default=0)
    avg_resolution_time_minutes = Column(Float)
    sla_breaches = Column(Integer, default=0)
    
    # Decision metrics
    auto_approved = Column(Integer, default=0)
    human_approved = Column(Integer, default=0)
    overridden = Column(Integer, default=0)
    blocked = Column(Integer, default=0)
    
    # Quality metrics
    false_positives = Column(Integer, default=0)  # Human disagreed with system
    false_negatives = Column(Integer, default=0)  # System missed issue human found
    agreement_rate = Column(Float)  # Human-system agreement percentage
    
    # Updated timestamp
    updated_at = Column(DateTime, default=datetime.utcnow)


class HITLConfig(Base):
    """Configuration for HITL thresholds and policies."""
    __tablename__ = 'hitl_config'
    
    id = Column(Integer, primary_key=True)
    
    # Configuration scope
    module = Column(SQLEnum(ModuleType), nullable=False, index=True)
    rule_code = Column(String(100), index=True)  # Optional: specific rule
    
    # Thresholds
    auto_approve_threshold = Column(Float, default=0.95)  # Confidence threshold for auto-approval
    review_threshold = Column(Float, default=0.85)  # Below this requires review
    sample_rate = Column(Float, default=0.05)  # QA sampling rate for auto-approved
    
    # SLA timing
    sla_minutes = Column(Integer, default=15)  # Default SLA
    escalation_minutes = Column(Integer, default=30)  # Escalation timeout
    
    # Two-eyes requirement
    requires_two_eyes = Column(Boolean, default=False)
    
    # Active flag
    active = Column(Boolean, default=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
