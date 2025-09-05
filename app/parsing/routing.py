"""
Message routing and queue management system for ITPS.
Routes classified messages to appropriate teams and queues.
"""
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json
from app.parsing.classifiers import MessageType, Priority, ClassificationResult


class QueueType(Enum):
    """Types of processing queues."""
    SALES_QUEUE = "sales_queue"
    OPERATIONS_QUEUE = "operations_queue"
    CONCIERGE_QUEUE = "concierge_queue"
    ACCOUNTING_QUEUE = "accounting_queue"
    DISPATCH_QUEUE = "dispatch_queue"
    REVIEW_QUEUE = "review_queue"
    URGENT_QUEUE = "urgent_queue"
    GENERAL_QUEUE = "general_queue"


class ProcessingStatus(Enum):
    """Status of message processing."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ESCALATED = "escalated"
    FAILED = "failed"
    ON_HOLD = "on_hold"


@dataclass
class QueuedMessage:
    """Message in processing queue."""
    id: str
    classification: ClassificationResult
    original_content: Dict[str, Any]
    queue_type: QueueType
    status: ProcessingStatus = ProcessingStatus.PENDING
    assigned_to: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    due_date: Optional[datetime] = None
    processing_notes: List[str] = field(default_factory=list)
    escalation_count: int = 0
    related_trip_id: Optional[str] = None
    itrip_actions: List[str] = field(default_factory=list)


@dataclass
class TeamMember:
    """Team member information."""
    id: str
    name: str
    role: str
    queues: List[QueueType]
    active: bool = True
    max_concurrent: int = 5
    current_workload: int = 0
    skills: List[str] = field(default_factory=list)
    availability_hours: Dict[str, str] = field(default_factory=dict)


@dataclass
class RoutingRule:
    """Rule for routing messages."""
    message_type: MessageType
    priority: Priority
    target_queue: QueueType
    sla_hours: int
    escalation_hours: int
    required_skills: List[str] = field(default_factory=list)
    conditions: Dict[str, Any] = field(default_factory=dict)


class MessageRouter:
    """Intelligent message routing system."""
    
    def __init__(self):
        self.routing_rules = self._load_routing_rules()
        self.team_members = self._load_team_members()
        self.queues: Dict[QueueType, List[QueuedMessage]] = {
            queue_type: [] for queue_type in QueueType
        }
        
    def route_message(
        self,
        classification: ClassificationResult,
        original_content: Dict[str, Any]
    ) -> QueuedMessage:
        """
        Route a classified message to the appropriate queue and assignee.
        
        Args:
            classification: Message classification result
            original_content: Original message content
            
        Returns:
            QueuedMessage with routing information
        """
        # Find matching routing rule
        routing_rule = self._find_routing_rule(classification)
        
        # Create queued message
        message_id = self._generate_message_id()
        
        queued_message = QueuedMessage(
            id=message_id,
            classification=classification,
            original_content=original_content,
            queue_type=routing_rule.target_queue,
            due_date=datetime.utcnow() + timedelta(hours=routing_rule.sla_hours)
        )
        
        # Handle urgent messages
        if classification.priority == Priority.URGENT:
            queued_message.queue_type = QueueType.URGENT_QUEUE
            queued_message.due_date = datetime.utcnow() + timedelta(hours=1)
        
        # Find best assignee
        assignee = self._find_best_assignee(queued_message, routing_rule)
        if assignee:
            queued_message.assigned_to = assignee.id
            queued_message.status = ProcessingStatus.IN_PROGRESS
            assignee.current_workload += 1
        
        # Generate iTrip® actions
        queued_message.itrip_actions = self._generate_itrip_actions(classification)
        
        # Add to queue
        self.queues[queued_message.queue_type].append(queued_message)
        
        return queued_message
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get status of all queues."""
        status = {}
        
        for queue_type, messages in self.queues.items():
            queue_stats = {
                'total_messages': len(messages),
                'pending': len([m for m in messages if m.status == ProcessingStatus.PENDING]),
                'in_progress': len([m for m in messages if m.status == ProcessingStatus.IN_PROGRESS]),
                'overdue': len([m for m in messages if m.due_date and m.due_date < datetime.utcnow()]),
                'avg_age_hours': self._calculate_avg_age(messages),
                'priority_breakdown': self._get_priority_breakdown(messages)
            }
            status[queue_type.value] = queue_stats
        
        return status
    
    def get_team_workload(self) -> Dict[str, Any]:
        """Get current team workload status."""
        workload = {}
        
        for member in self.team_members:
            member_stats = {
                'name': member.name,
                'role': member.role,
                'current_workload': member.current_workload,
                'max_concurrent': member.max_concurrent,
                'utilization': member.current_workload / member.max_concurrent if member.max_concurrent > 0 else 0,
                'active': member.active,
                'queues': [q.value for q in member.queues]
            }
            workload[member.id] = member_stats
        
        return workload
    
    def escalate_overdue_messages(self) -> List[QueuedMessage]:
        """Find and escalate overdue messages."""
        escalated = []
        current_time = datetime.utcnow()
        
        for queue_type, messages in self.queues.items():
            for message in messages:
                if (message.due_date and 
                    message.due_date < current_time and 
                    message.status in [ProcessingStatus.PENDING, ProcessingStatus.IN_PROGRESS]):
                    
                    message.status = ProcessingStatus.ESCALATED
                    message.escalation_count += 1
                    message.processing_notes.append(
                        f"Escalated at {current_time.isoformat()} - Overdue by {current_time - message.due_date}"
                    )
                    
                    # Move to urgent queue if not already there
                    if queue_type != QueueType.URGENT_QUEUE:
                        messages.remove(message)
                        message.queue_type = QueueType.URGENT_QUEUE
                        self.queues[QueueType.URGENT_QUEUE].append(message)
                    
                    escalated.append(message)
        
        return escalated
    
    def update_message_status(
        self,
        message_id: str,
        status: ProcessingStatus,
        notes: str = "",
        itrip_update: Dict[str, Any] = None
    ) -> bool:
        """Update message processing status."""
        for queue_type, messages in self.queues.items():
            for message in messages:
                if message.id == message_id:
                    old_status = message.status
                    message.status = status
                    message.updated_at = datetime.utcnow()
                    
                    if notes:
                        message.processing_notes.append(f"{datetime.utcnow().isoformat()}: {notes}")
                    
                    # Update assignee workload
                    if old_status == ProcessingStatus.IN_PROGRESS and status == ProcessingStatus.COMPLETED:
                        assignee = self._find_team_member(message.assigned_to)
                        if assignee:
                            assignee.current_workload = max(0, assignee.current_workload - 1)
                    
                    # Handle iTrip® integration
                    if itrip_update:
                        message.related_trip_id = itrip_update.get('trip_id')
                        message.itrip_actions.extend(itrip_update.get('actions', []))
                    
                    return True
        
        return False
    
    def _find_routing_rule(self, classification: ClassificationResult) -> RoutingRule:
        """Find the best routing rule for a classification."""
        # Find exact match first
        for rule in self.routing_rules:
            if (rule.message_type == classification.message_type and 
                rule.priority == classification.priority):
                return rule
        
        # Find by message type only
        for rule in self.routing_rules:
            if rule.message_type == classification.message_type:
                return rule
        
        # Default rule
        return RoutingRule(
            message_type=MessageType.UNKNOWN,
            priority=Priority.NORMAL,
            target_queue=QueueType.REVIEW_QUEUE,
            sla_hours=24,
            escalation_hours=48
        )
    
    def _find_best_assignee(
        self,
        message: QueuedMessage,
        rule: RoutingRule
    ) -> Optional[TeamMember]:
        """Find the best available team member for assignment."""
        eligible_members = []
        
        for member in self.team_members:
            # Check if member handles this queue
            if message.queue_type not in member.queues:
                continue
            
            # Check if member is active and available
            if not member.active or member.current_workload >= member.max_concurrent:
                continue
            
            # Check required skills
            if rule.required_skills and not all(skill in member.skills for skill in rule.required_skills):
                continue
            
            eligible_members.append(member)
        
        if not eligible_members:
            return None
        
        # Sort by current workload (load balancing)
        eligible_members.sort(key=lambda m: m.current_workload)
        
        return eligible_members[0]
    
    def _generate_itrip_actions(self, classification: ClassificationResult) -> List[str]:
        """Generate suggested iTrip® actions based on classification."""
        actions = []
        
        if classification.message_type == MessageType.NEW_TRIP:
            actions = [
                "create_new_trip",
                "extract_itinerary_data",
                "generate_quote",
                "assign_trip_coordinator"
            ]
        elif classification.message_type == MessageType.TRIP_CHANGE:
            actions = [
                "update_existing_trip",
                "modify_itinerary",
                "recalculate_costs",
                "notify_crew_scheduling"
            ]
        elif classification.message_type == MessageType.TRIP_CANCEL:
            actions = [
                "cancel_trip",
                "release_crew_assignment",
                "process_cancellation_fees",
                "notify_vendors"
            ]
        elif classification.message_type == MessageType.VENDOR_ETA:
            actions = [
                "update_flight_status",
                "notify_passengers",
                "adjust_ground_transport",
                "update_crew_duty_times"
            ]
        elif classification.message_type == MessageType.CLIENT_REQUEST:
            actions = [
                "add_special_request",
                "coordinate_services",
                "update_trip_notes"
            ]
        elif classification.message_type == MessageType.CONFIRMATION:
            actions = [
                "update_confirmation_status",
                "file_confirmation_document",
                "notify_operations_team"
            ]
        
        # Add extracted data actions
        if classification.extracted_data:
            if 'airports' in classification.extracted_data:
                actions.append("validate_airport_codes")
            if 'dates' in classification.extracted_data:
                actions.append("validate_schedule")
            if 'confirmation_number' in classification.extracted_data:
                actions.append("link_confirmation_number")
        
        return actions
    
    def _load_routing_rules(self) -> List[RoutingRule]:
        """Load routing rules configuration."""
        return [
            # New Trip Requests
            RoutingRule(
                message_type=MessageType.NEW_TRIP,
                priority=Priority.URGENT,
                target_queue=QueueType.SALES_QUEUE,
                sla_hours=2,
                escalation_hours=4,
                required_skills=["sales", "quoting"]
            ),
            RoutingRule(
                message_type=MessageType.NEW_TRIP,
                priority=Priority.HIGH,
                target_queue=QueueType.SALES_QUEUE,
                sla_hours=4,
                escalation_hours=8,
                required_skills=["sales"]
            ),
            RoutingRule(
                message_type=MessageType.NEW_TRIP,
                priority=Priority.NORMAL,
                target_queue=QueueType.SALES_QUEUE,
                sla_hours=24,
                escalation_hours=48,
                required_skills=["sales"]
            ),
            
            # Trip Changes
            RoutingRule(
                message_type=MessageType.TRIP_CHANGE,
                priority=Priority.URGENT,
                target_queue=QueueType.OPERATIONS_QUEUE,
                sla_hours=1,
                escalation_hours=2,
                required_skills=["operations", "scheduling"]
            ),
            RoutingRule(
                message_type=MessageType.TRIP_CHANGE,
                priority=Priority.HIGH,
                target_queue=QueueType.OPERATIONS_QUEUE,
                sla_hours=4,
                escalation_hours=8,
                required_skills=["operations"]
            ),
            
            # Cancellations
            RoutingRule(
                message_type=MessageType.TRIP_CANCEL,
                priority=Priority.URGENT,
                target_queue=QueueType.OPERATIONS_QUEUE,
                sla_hours=1,
                escalation_hours=2,
                required_skills=["operations", "crew_scheduling"]
            ),
            
            # Vendor Updates
            RoutingRule(
                message_type=MessageType.VENDOR_ETA,
                priority=Priority.HIGH,
                target_queue=QueueType.DISPATCH_QUEUE,
                sla_hours=1,
                escalation_hours=2,
                required_skills=["dispatch", "operations"]
            ),
            
            # Client Requests
            RoutingRule(
                message_type=MessageType.CLIENT_REQUEST,
                priority=Priority.NORMAL,
                target_queue=QueueType.CONCIERGE_QUEUE,
                sla_hours=8,
                escalation_hours=24,
                required_skills=["concierge", "customer_service"]
            ),
            
            # Confirmations
            RoutingRule(
                message_type=MessageType.CONFIRMATION,
                priority=Priority.NORMAL,
                target_queue=QueueType.OPERATIONS_QUEUE,
                sla_hours=4,
                escalation_hours=12,
                required_skills=["operations"]
            ),
            
            # Invoices
            RoutingRule(
                message_type=MessageType.INVOICE,
                priority=Priority.LOW,
                target_queue=QueueType.ACCOUNTING_QUEUE,
                sla_hours=48,
                escalation_hours=96,
                required_skills=["accounting", "billing"]
            )
        ]
    
    def _load_team_members(self) -> List[TeamMember]:
        """Load team member configuration."""
        return [
            # Sales Team
            TeamMember(
                id="sales_001",
                name="Jennifer Martinez",
                role="Senior Sales Manager",
                queues=[QueueType.SALES_QUEUE, QueueType.URGENT_QUEUE],
                skills=["sales", "quoting", "client_relations"],
                max_concurrent=8
            ),
            TeamMember(
                id="sales_002",
                name="Michael Thompson",
                role="Sales Associate",
                queues=[QueueType.SALES_QUEUE],
                skills=["sales", "quoting"],
                max_concurrent=6
            ),
            
            # Operations Team
            TeamMember(
                id="ops_001",
                name="Sarah Wilson",
                role="Operations Manager",
                queues=[QueueType.OPERATIONS_QUEUE, QueueType.URGENT_QUEUE],
                skills=["operations", "scheduling", "crew_scheduling"],
                max_concurrent=10
            ),
            TeamMember(
                id="ops_002",
                name="David Chen",
                role="Trip Coordinator",
                queues=[QueueType.OPERATIONS_QUEUE],
                skills=["operations", "scheduling"],
                max_concurrent=8
            ),
            
            # Dispatch Team
            TeamMember(
                id="dispatch_001",
                name="Lisa Rodriguez",
                role="Chief Dispatcher",
                queues=[QueueType.DISPATCH_QUEUE, QueueType.URGENT_QUEUE],
                skills=["dispatch", "operations", "weather"],
                max_concurrent=12
            ),
            
            # Concierge Team
            TeamMember(
                id="concierge_001",
                name="Amanda Foster",
                role="Concierge Manager",
                queues=[QueueType.CONCIERGE_QUEUE],
                skills=["concierge", "customer_service", "special_requests"],
                max_concurrent=6
            ),
            
            # Accounting Team
            TeamMember(
                id="accounting_001",
                name="Robert Kim",
                role="Accounting Manager",
                queues=[QueueType.ACCOUNTING_QUEUE],
                skills=["accounting", "billing", "invoicing"],
                max_concurrent=5
            )
        ]
    
    def _find_team_member(self, member_id: str) -> Optional[TeamMember]:
        """Find team member by ID."""
        return next((m for m in self.team_members if m.id == member_id), None)
    
    def _generate_message_id(self) -> str:
        """Generate unique message ID."""
        import uuid
        return f"MSG_{datetime.utcnow().strftime('%Y%m%d')}_{str(uuid.uuid4())[:8].upper()}"
    
    def _calculate_avg_age(self, messages: List[QueuedMessage]) -> float:
        """Calculate average age of messages in hours."""
        if not messages:
            return 0.0
        
        current_time = datetime.utcnow()
        total_age = sum((current_time - msg.created_at).total_seconds() for msg in messages)
        return total_age / len(messages) / 3600  # Convert to hours
    
    def _get_priority_breakdown(self, messages: List[QueuedMessage]) -> Dict[str, int]:
        """Get breakdown of messages by priority."""
        breakdown = {priority.value: 0 for priority in Priority}
        
        for message in messages:
            breakdown[message.classification.priority.value] += 1
        
        return breakdown


def create_sample_routing_scenarios() -> List[Dict[str, Any]]:
    """Create sample routing scenarios for testing."""
    return [
        {
            'scenario': 'urgent_new_trip',
            'classification': {
                'message_type': MessageType.NEW_TRIP,
                'priority': Priority.URGENT,
                'confidence': 0.9
            },
            'expected_queue': QueueType.URGENT_QUEUE,
            'expected_sla_hours': 1
        },
        {
            'scenario': 'normal_client_request',
            'classification': {
                'message_type': MessageType.CLIENT_REQUEST,
                'priority': Priority.NORMAL,
                'confidence': 0.8
            },
            'expected_queue': QueueType.CONCIERGE_QUEUE,
            'expected_sla_hours': 8
        },
        {
            'scenario': 'vendor_eta_update',
            'classification': {
                'message_type': MessageType.VENDOR_ETA,
                'priority': Priority.HIGH,
                'confidence': 0.95
            },
            'expected_queue': QueueType.DISPATCH_QUEUE,
            'expected_sla_hours': 1
        }
    ]
