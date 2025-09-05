"""
Event-driven architecture for ITPS microservices.
Handles events from iTrip® and coordinates microservice reactions.
"""
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import json
import uuid
import asyncio
from abc import ABC, abstractmethod


class EventType(Enum):
    """Types of events in the ITPS system."""
    # iTrip® Events
    TRIP_CREATED = "trip.created"
    TRIP_UPDATED = "trip.updated"
    TRIP_CANCELLED = "trip.cancelled"
    TRIP_COMPLETED = "trip.completed"
    LEG_STATUS_CHANGED = "leg.status.changed"
    LEG_CREATED = "leg.created"
    LEG_UPDATED = "leg.updated"
    
    # Internal Service Events
    VALIDATION_COMPLETED = "validation.completed"
    VALIDATION_FAILED = "validation.failed"
    CREW_ASSIGNED = "crew.assigned"
    CREW_UNAVAILABLE = "crew.unavailable"
    WEATHER_ALERT = "weather.alert"
    NOTAM_ALERT = "notam.alert"
    PERMIT_REQUIRED = "permit.required"
    PERMIT_APPROVED = "permit.approved"
    PERMITS_SLA_CHECK = "permits.sla.check"
    VENDOR_QUOTE_RECEIVED = "vendor.quote.received"
    VENDOR_INVOICE_RECEIVED = "vendor.invoice.received"
    BILLING_ISSUE = "billing.issue"
    
    # System Events
    SERVICE_HEALTH_CHECK = "system.health.check"
    AUDIT_LOG = "system.audit.log"


class EventPriority(Enum):
    """Event priority levels."""
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


@dataclass
class Event:
    """Base event structure."""
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    event_type: EventType = EventType.TRIP_CREATED
    source_service: str = "unknown"
    timestamp: datetime = field(default_factory=datetime.utcnow)
    priority: EventPriority = EventPriority.NORMAL
    
    # Event data
    trip_id: Optional[str] = None
    leg_id: Optional[str] = None
    payload: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    correlation_id: Optional[str] = None
    causation_id: Optional[str] = None  # ID of event that caused this one
    version: str = "1.0"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary for serialization."""
        return {
            'event_id': self.event_id,
            'event_type': self.event_type.value,
            'source_service': self.source_service,
            'timestamp': self.timestamp.isoformat(),
            'priority': self.priority.value,
            'trip_id': self.trip_id,
            'leg_id': self.leg_id,
            'payload': self.payload,
            'correlation_id': self.correlation_id,
            'causation_id': self.causation_id,
            'version': self.version
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Event':
        """Create event from dictionary."""
        return cls(
            event_id=data['event_id'],
            event_type=EventType(data['event_type']),
            source_service=data['source_service'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            priority=EventPriority(data['priority']),
            trip_id=data.get('trip_id'),
            leg_id=data.get('leg_id'),
            payload=data.get('payload', {}),
            correlation_id=data.get('correlation_id'),
            causation_id=data.get('causation_id'),
            version=data.get('version', '1.0')
        )


class EventHandler(ABC):
    """Abstract base class for event handlers."""
    
    @abstractmethod
    async def handle(self, event: Event) -> Optional[List[Event]]:
        """
        Handle an event and optionally return new events to emit.
        
        Args:
            event: The event to handle
            
        Returns:
            Optional list of new events to emit
        """
        pass
    
    @abstractmethod
    def can_handle(self, event_type: EventType) -> bool:
        """Check if this handler can process the given event type."""
        pass


class EventBus:
    """Central event bus for the ITPS system."""
    
    def __init__(self):
        self.handlers: Dict[EventType, List[EventHandler]] = {}
        self.event_store: List[Event] = []  # In production: use persistent storage
        self.dead_letter_queue: List[Event] = []
        self.retry_queue: List[Event] = []
        
        # Metrics
        self.events_processed = 0
        self.events_failed = 0
        self.handler_metrics: Dict[str, Dict[str, int]] = {}
    
    def register_handler(self, event_type: EventType, handler: EventHandler) -> None:
        """Register an event handler for a specific event type."""
        if event_type not in self.handlers:
            self.handlers[event_type] = []
        
        self.handlers[event_type].append(handler)
        print(f"✅ Registered handler {handler.__class__.__name__} for {event_type.value}")
    
    async def publish(self, event: Event) -> None:
        """Publish an event to all registered handlers."""
        # Store event
        self.event_store.append(event)
        
        # Log event
        print(f"📡 Publishing event: {event.event_type.value}")
        print(f"   Event ID: {event.event_id}")
        print(f"   Source: {event.source_service}")
        print(f"   Priority: {event.priority.value}")
        
        if event.trip_id:
            print(f"   Trip ID: {event.trip_id}")
        if event.leg_id:
            print(f"   Leg ID: {event.leg_id}")
        
        # Get handlers for this event type
        handlers = self.handlers.get(event.event_type, [])
        
        if not handlers:
            print(f"   ⚠️  No handlers registered for {event.event_type.value}")
            return
        
        print(f"   📨 Notifying {len(handlers)} handlers")
        
        # Process handlers
        tasks = []
        for handler in handlers:
            if handler.can_handle(event.event_type):
                tasks.append(self._handle_with_retry(handler, event))
        
        # Execute handlers concurrently
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results and emit any new events
            for result in results:
                if isinstance(result, list):  # New events to emit
                    for new_event in result:
                        await self.publish(new_event)
                elif isinstance(result, Exception):
                    print(f"   ❌ Handler error: {result}")
                    self.events_failed += 1
        
        self.events_processed += 1
    
    async def _handle_with_retry(self, handler: EventHandler, event: Event, max_retries: int = 3) -> Optional[List[Event]]:
        """Handle event with retry logic."""
        handler_name = handler.__class__.__name__
        
        for attempt in range(max_retries + 1):
            try:
                result = await handler.handle(event)
                
                # Update metrics
                if handler_name not in self.handler_metrics:
                    self.handler_metrics[handler_name] = {'success': 0, 'failure': 0}
                self.handler_metrics[handler_name]['success'] += 1
                
                return result
                
            except Exception as e:
                print(f"   ⚠️  Handler {handler_name} failed (attempt {attempt + 1}/{max_retries + 1}): {e}")
                
                if attempt == max_retries:
                    # Final failure - send to dead letter queue
                    self.dead_letter_queue.append(event)
                    
                    # Update metrics
                    if handler_name not in self.handler_metrics:
                        self.handler_metrics[handler_name] = {'success': 0, 'failure': 0}
                    self.handler_metrics[handler_name]['failure'] += 1
                    
                    raise e
                
                # Wait before retry
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
        
        return None
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get event bus metrics."""
        return {
            'events_processed': self.events_processed,
            'events_failed': self.events_failed,
            'events_in_store': len(self.event_store),
            'dead_letter_queue_size': len(self.dead_letter_queue),
            'retry_queue_size': len(self.retry_queue),
            'handler_metrics': self.handler_metrics,
            'registered_handlers': {
                event_type.value: len(handlers) 
                for event_type, handlers in self.handlers.items()
            }
        }
    
    def get_events_by_trip(self, trip_id: str) -> List[Event]:
        """Get all events for a specific trip."""
        return [event for event in self.event_store if event.trip_id == trip_id]
    
    def get_events_by_type(self, event_type: EventType) -> List[Event]:
        """Get all events of a specific type."""
        return [event for event in self.event_store if event.event_type == event_type]


class iTripEventAdapter:
    """Adapter for receiving events from iTrip® system."""
    
    def __init__(self, event_bus: EventBus):
        self.event_bus = event_bus
        self.webhook_endpoints = {
            '/webhook/trip/created': self._handle_trip_created,
            '/webhook/trip/updated': self._handle_trip_updated,
            '/webhook/trip/cancelled': self._handle_trip_cancelled,
            '/webhook/leg/status': self._handle_leg_status_changed,
        }
    
    async def receive_webhook(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Receive webhook from iTrip® and convert to internal event."""
        print(f"📥 Received iTrip® webhook: {endpoint}")
        
        if endpoint not in self.webhook_endpoints:
            return {'status': 'error', 'message': f'Unknown endpoint: {endpoint}'}
        
        try:
            handler = self.webhook_endpoints[endpoint]
            event = await handler(payload)
            
            if event:
                await self.event_bus.publish(event)
                return {'status': 'success', 'event_id': event.event_id}
            
            return {'status': 'success', 'message': 'No event generated'}
            
        except Exception as e:
            print(f"❌ Webhook processing error: {e}")
            return {'status': 'error', 'message': str(e)}
    
    async def _handle_trip_created(self, payload: Dict[str, Any]) -> Event:
        """Handle TripCreated event from iTrip®."""
        return Event(
            event_type=EventType.TRIP_CREATED,
            source_service="itrip",
            trip_id=payload.get('trip_id'),
            priority=EventPriority.HIGH,
            payload=payload,
            correlation_id=payload.get('correlation_id')
        )
    
    async def _handle_trip_updated(self, payload: Dict[str, Any]) -> Event:
        """Handle TripUpdated event from iTrip®."""
        return Event(
            event_type=EventType.TRIP_UPDATED,
            source_service="itrip",
            trip_id=payload.get('trip_id'),
            priority=EventPriority.NORMAL,
            payload=payload,
            correlation_id=payload.get('correlation_id')
        )
    
    async def _handle_trip_cancelled(self, payload: Dict[str, Any]) -> Event:
        """Handle TripCancelled event from iTrip®."""
        return Event(
            event_type=EventType.TRIP_CANCELLED,
            source_service="itrip",
            trip_id=payload.get('trip_id'),
            priority=EventPriority.HIGH,
            payload=payload,
            correlation_id=payload.get('correlation_id')
        )
    
    async def _handle_leg_status_changed(self, payload: Dict[str, Any]) -> Event:
        """Handle LegStatusChanged event from iTrip®."""
        return Event(
            event_type=EventType.LEG_STATUS_CHANGED,
            source_service="itrip",
            trip_id=payload.get('trip_id'),
            leg_id=payload.get('leg_id'),
            priority=EventPriority.NORMAL,
            payload=payload,
            correlation_id=payload.get('correlation_id')
        )


class EventSourcingService:
    """Service for event sourcing and audit trail."""
    
    def __init__(self, event_bus: EventBus):
        self.event_bus = event_bus
        self.snapshots: Dict[str, Dict[str, Any]] = {}  # In production: use database
    
    def rebuild_trip_state(self, trip_id: str) -> Dict[str, Any]:
        """Rebuild trip state from event history."""
        events = self.event_bus.get_events_by_trip(trip_id)
        events.sort(key=lambda e: e.timestamp)
        
        # Start with empty state
        trip_state = {
            'trip_id': trip_id,
            'status': 'unknown',
            'legs': {},
            'validations': {},
            'crew_assignments': {},
            'weather_alerts': [],
            'permits': {},
            'billing_status': 'pending',
            'created_at': None,
            'updated_at': None
        }
        
        # Apply events in chronological order
        for event in events:
            trip_state = self._apply_event_to_state(trip_state, event)
        
        return trip_state
    
    def _apply_event_to_state(self, state: Dict[str, Any], event: Event) -> Dict[str, Any]:
        """Apply a single event to the trip state."""
        if event.event_type == EventType.TRIP_CREATED:
            state['status'] = 'created'
            state['created_at'] = event.timestamp
            state.update(event.payload)
        
        elif event.event_type == EventType.TRIP_UPDATED:
            state['status'] = 'updated'
            state['updated_at'] = event.timestamp
            state.update(event.payload)
        
        elif event.event_type == EventType.TRIP_CANCELLED:
            state['status'] = 'cancelled'
            state['cancelled_at'] = event.timestamp
        
        elif event.event_type == EventType.LEG_STATUS_CHANGED:
            if event.leg_id:
                if 'legs' not in state:
                    state['legs'] = {}
                state['legs'][event.leg_id] = event.payload
        
        elif event.event_type == EventType.VALIDATION_COMPLETED:
            state['validations'][event.event_id] = {
                'status': 'completed',
                'result': event.payload,
                'timestamp': event.timestamp
            }
        
        elif event.event_type == EventType.CREW_ASSIGNED:
            state['crew_assignments'][event.leg_id or 'default'] = event.payload
        
        elif event.event_type == EventType.WEATHER_ALERT:
            state['weather_alerts'].append({
                'alert': event.payload,
                'timestamp': event.timestamp
            })
        
        return state
    
    def create_snapshot(self, trip_id: str) -> None:
        """Create a snapshot of current trip state."""
        state = self.rebuild_trip_state(trip_id)
        self.snapshots[trip_id] = {
            'state': state,
            'snapshot_time': datetime.utcnow(),
            'event_count': len(self.event_bus.get_events_by_trip(trip_id))
        }
        
        print(f"📸 Created snapshot for trip {trip_id}")


def create_sample_itrip_events() -> List[Dict[str, Any]]:
    """Create sample iTrip® webhook payloads for testing."""
    base_time = datetime.utcnow()
    
    return [
        {
            'endpoint': '/webhook/trip/created',
            'payload': {
                'trip_id': 'TRIP_20240325_001',
                'client_id': 'CLIENT_VIP_001',
                'trip_name': 'Executive Travel to Los Angeles',
                'status': 'quote_requested',
                'legs': [
                    {
                        'leg_id': 'LEG_001',
                        'origin': 'KDFW',
                        'destination': 'KLAX',
                        'scheduled_departure': (base_time + timedelta(hours=24)).isoformat(),
                        'scheduled_arrival': (base_time + timedelta(hours=27, minutes=30)).isoformat(),
                        'aircraft_category': 'midsize_jet',
                        'passenger_count': 6
                    }
                ],
                'created_at': base_time.isoformat(),
                'correlation_id': 'CORR_001'
            }
        },
        {
            'endpoint': '/webhook/trip/updated',
            'payload': {
                'trip_id': 'TRIP_20240325_001',
                'changes': {
                    'departure_time': (base_time + timedelta(hours=25)).isoformat(),
                    'reason': 'Client requested later departure'
                },
                'updated_at': (base_time + timedelta(minutes=30)).isoformat(),
                'correlation_id': 'CORR_002'
            }
        },
        {
            'endpoint': '/webhook/leg/status',
            'payload': {
                'trip_id': 'TRIP_20240325_001',
                'leg_id': 'LEG_001',
                'old_status': 'scheduled',
                'new_status': 'confirmed',
                'status_changed_at': (base_time + timedelta(hours=1)).isoformat(),
                'correlation_id': 'CORR_003'
            }
        }
    ]
