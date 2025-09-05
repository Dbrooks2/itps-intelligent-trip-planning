"""
Microservices architecture definition for ITPS.
Defines the individual services and their event handling capabilities.
"""
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import json

from architecture.event_system import Event, EventType, EventHandler, EventPriority


class ServiceStatus(Enum):
    """Service health status."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    STARTING = "starting"
    STOPPED = "stopped"


@dataclass
class ServiceMetrics:
    """Service performance metrics."""
    requests_per_second: float = 0.0
    average_response_time_ms: float = 0.0
    error_rate: float = 0.0
    cpu_usage: float = 0.0
    memory_usage_mb: float = 0.0
    active_connections: int = 0
    
    # Business metrics
    events_processed: int = 0
    events_failed: int = 0
    last_processed_event: Optional[datetime] = None


@dataclass
class MicroService:
    """Base microservice definition."""
    name: str
    version: str
    description: str
    status: ServiceStatus = ServiceStatus.STARTING
    metrics: ServiceMetrics = field(default_factory=ServiceMetrics)
    
    # Service configuration
    max_concurrent_requests: int = 100
    timeout_seconds: int = 30
    retry_attempts: int = 3
    
    # Dependencies
    depends_on: List[str] = field(default_factory=list)
    provides: List[str] = field(default_factory=list)
    
    def get_health_check(self) -> Dict[str, Any]:
        """Get service health status."""
        return {
            'service': self.name,
            'version': self.version,
            'status': self.status.value,
            'timestamp': datetime.utcnow().isoformat(),
            'metrics': {
                'rps': self.metrics.requests_per_second,
                'response_time_ms': self.metrics.average_response_time_ms,
                'error_rate': self.metrics.error_rate,
                'cpu_usage': self.metrics.cpu_usage,
                'memory_mb': self.metrics.memory_usage_mb,
                'events_processed': self.metrics.events_processed,
                'events_failed': self.metrics.events_failed
            },
            'dependencies': self.depends_on
        }


class ValidatorService(EventHandler):
    """Flight plan validation microservice."""
    
    def __init__(self):
        self.service_info = MicroService(
            name="validator",
            version="1.0.0",
            description="Flight plan validation with regulatory compliance",
            depends_on=["postgres", "redis"],
            provides=["flight_validation", "regulatory_compliance"]
        )
        self.validation_cache = {}
    
    async def handle(self, event: Event) -> Optional[List[Event]]:
        """Handle validation-related events."""
        print(f"🔍 Validator processing: {event.event_type.value}")
        
        if event.event_type == EventType.TRIP_CREATED:
            return await self._validate_new_trip(event)
        elif event.event_type == EventType.TRIP_UPDATED:
            return await self._revalidate_trip(event)
        elif event.event_type == EventType.LEG_STATUS_CHANGED:
            return await self._validate_leg_change(event)
        
        return None
    
    def can_handle(self, event_type: EventType) -> bool:
        """Check if this service handles the event type."""
        return event_type in [
            EventType.TRIP_CREATED,
            EventType.TRIP_UPDATED,
            EventType.LEG_STATUS_CHANGED
        ]
    
    async def _validate_new_trip(self, event: Event) -> List[Event]:
        """Validate a new trip."""
        trip_data = event.payload
        validation_results = []
        
        # Simulate validation logic
        await asyncio.sleep(0.1)  # Simulate processing time
        
        # Check if validation passes
        validation_passed = True
        issues = []
        
        # Sample validation checks
        for leg in trip_data.get('legs', []):
            if not leg.get('origin') or not leg.get('destination'):
                validation_passed = False
                issues.append("Missing origin or destination")
            
            if leg.get('passenger_count', 0) > 19:
                issues.append("Large aircraft may require additional crew")
        
        # Create validation result event
        result_event = Event(
            event_type=EventType.VALIDATION_COMPLETED if validation_passed else EventType.VALIDATION_FAILED,
            source_service="validator",
            trip_id=event.trip_id,
            priority=EventPriority.HIGH if not validation_passed else EventPriority.NORMAL,
            payload={
                'validation_passed': validation_passed,
                'issues': issues,
                'validated_at': datetime.utcnow().isoformat(),
                'validation_id': f"VAL_{event.trip_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
            },
            correlation_id=event.correlation_id,
            causation_id=event.event_id
        )
        
        validation_results.append(result_event)
        
        # Update metrics
        self.service_info.metrics.events_processed += 1
        self.service_info.metrics.last_processed_event = datetime.utcnow()
        
        print(f"   ✅ Validation {'PASSED' if validation_passed else 'FAILED'}")
        if issues:
            print(f"   ⚠️  Issues: {', '.join(issues)}")
        
        return validation_results
    
    async def _revalidate_trip(self, event: Event) -> List[Event]:
        """Revalidate an updated trip."""
        print(f"   🔄 Revalidating trip due to updates")
        return await self._validate_new_trip(event)
    
    async def _validate_leg_change(self, event: Event) -> Optional[List[Event]]:
        """Validate leg status changes."""
        leg_data = event.payload
        new_status = leg_data.get('new_status')
        
        if new_status == 'confirmed':
            print(f"   ✅ Leg confirmation validated")
        elif new_status == 'cancelled':
            print(f"   🚫 Leg cancellation processed")
        
        return None


class WeatherNotamWatcherService(EventHandler):
    """Weather and NOTAM monitoring microservice."""
    
    def __init__(self):
        self.service_info = MicroService(
            name="wx-notam-watcher",
            version="1.0.0",
            description="Continuous weather and NOTAM monitoring",
            depends_on=["redis", "external_weather_api"],
            provides=["weather_monitoring", "notam_alerts"]
        )
        self.monitored_trips = {}
    
    async def handle(self, event: Event) -> Optional[List[Event]]:
        """Handle weather monitoring events."""
        print(f"🌤️ Weather Watcher processing: {event.event_type.value}")
        
        if event.event_type == EventType.TRIP_CREATED:
            return await self._start_monitoring_trip(event)
        elif event.event_type == EventType.TRIP_CANCELLED:
            return await self._stop_monitoring_trip(event)
        elif event.event_type == EventType.LEG_STATUS_CHANGED:
            return await self._update_monitoring(event)
        
        return None
    
    def can_handle(self, event_type: EventType) -> bool:
        """Check if this service handles the event type."""
        return event_type in [
            EventType.TRIP_CREATED,
            EventType.TRIP_CANCELLED,
            EventType.LEG_STATUS_CHANGED
        ]
    
    async def _start_monitoring_trip(self, event: Event) -> List[Event]:
        """Start monitoring weather for a new trip."""
        trip_data = event.payload
        self.monitored_trips[event.trip_id] = {
            'trip_id': event.trip_id,
            'legs': trip_data.get('legs', []),
            'monitoring_start': datetime.utcnow(),
            'alerts_sent': []
        }
        
        # Simulate weather check
        await asyncio.sleep(0.1)
        
        # Check if any legs have weather concerns
        alerts = []
        for leg in trip_data.get('legs', []):
            # Simulate weather risk assessment
            if leg.get('destination') == 'KLAX':
                # Simulate marine layer risk at LAX
                alert_event = Event(
                    event_type=EventType.WEATHER_ALERT,
                    source_service="wx-notam-watcher",
                    trip_id=event.trip_id,
                    leg_id=leg.get('leg_id'),
                    priority=EventPriority.HIGH,
                    payload={
                        'alert_type': 'marine_layer_risk',
                        'airport': 'KLAX',
                        'risk_level': 'moderate',
                        'message': 'Marine layer forecast - monitor visibility',
                        'recommendations': ['Monitor TAF updates', 'Have alternate ready'],
                        'expires_at': (datetime.utcnow() + timedelta(hours=6)).isoformat()
                    },
                    correlation_id=event.correlation_id,
                    causation_id=event.event_id
                )
                alerts.append(alert_event)
        
        print(f"   📡 Started monitoring {len(trip_data.get('legs', []))} legs")
        if alerts:
            print(f"   ⚠️  Generated {len(alerts)} weather alerts")
        
        self.service_info.metrics.events_processed += 1
        return alerts
    
    async def _stop_monitoring_trip(self, event: Event) -> None:
        """Stop monitoring a cancelled trip."""
        if event.trip_id in self.monitored_trips:
            del self.monitored_trips[event.trip_id]
            print(f"   🛑 Stopped monitoring trip {event.trip_id}")
    
    async def _update_monitoring(self, event: Event) -> None:
        """Update monitoring based on leg status changes."""
        print(f"   🔄 Updated monitoring for leg status change")


class PermitsEngineService(EventHandler):
    """International permits and overflight clearance service."""
    
    def __init__(self):
        self.service_info = MicroService(
            name="permits-engine",
            version="1.0.0",
            description="International permits and overflight clearances",
            depends_on=["postgres", "external_permit_apis"],
            provides=["permit_processing", "overflight_clearances"]
        )
        self.permit_cache = {}
    
    async def handle(self, event: Event) -> Optional[List[Event]]:
        """Handle permit-related events."""
        print(f"📋 Permits Engine processing: {event.event_type.value}")
        
        if event.event_type == EventType.TRIP_CREATED:
            return await self._check_permit_requirements(event)
        elif event.event_type == EventType.VALIDATION_COMPLETED:
            return await self._process_validated_trip(event)
        
        return None
    
    def can_handle(self, event_type: EventType) -> bool:
        """Check if this service handles the event type."""
        return event_type in [
            EventType.TRIP_CREATED,
            EventType.VALIDATION_COMPLETED
        ]
    
    async def _check_permit_requirements(self, event: Event) -> List[Event]:
        """Check if trip requires permits."""
        trip_data = event.payload
        permit_events = []
        
        # Check each leg for international requirements
        for leg in trip_data.get('legs', []):
            origin = leg.get('origin', '')
            destination = leg.get('destination', '')
            
            # Simulate international flight detection
            if self._is_international_flight(origin, destination):
                permit_event = Event(
                    event_type=EventType.PERMIT_REQUIRED,
                    source_service="permits-engine",
                    trip_id=event.trip_id,
                    leg_id=leg.get('leg_id'),
                    priority=EventPriority.HIGH,
                    payload={
                        'permit_type': 'overflight_clearance',
                        'origin_country': self._get_country_code(origin),
                        'destination_country': self._get_country_code(destination),
                        'required_by': (datetime.utcnow() + timedelta(days=7)).isoformat(),
                        'estimated_processing_days': 3
                    },
                    correlation_id=event.correlation_id,
                    causation_id=event.event_id
                )
                permit_events.append(permit_event)
        
        if permit_events:
            print(f"   📋 Identified {len(permit_events)} permit requirements")
        else:
            print(f"   ✅ No permits required - domestic flights only")
        
        return permit_events
    
    def _is_international_flight(self, origin: str, destination: str) -> bool:
        """Check if flight crosses international boundaries."""
        # Simplified logic - in production would use comprehensive database
        us_airports = ['KDFW', 'KLAX', 'KJFK', 'KORD', 'KBOS', 'KASE']
        origin_us = origin in us_airports
        dest_us = destination in us_airports
        return origin_us != dest_us  # Different countries
    
    def _get_country_code(self, airport: str) -> str:
        """Get country code for airport."""
        if airport.startswith('K'):
            return 'US'
        elif airport.startswith('EG'):
            return 'GB'
        elif airport.startswith('LF'):
            return 'FR'
        else:
            return 'UNKNOWN'
    
    async def _process_validated_trip(self, event: Event) -> Optional[List[Event]]:
        """Process permits for validated trips."""
        if event.payload.get('validation_passed'):
            print(f"   ✅ Trip validated - processing permits")
            # In production: submit permit applications
        return None


class SchedulerService(EventHandler):
    """Crew and resource scheduling service."""
    
    def __init__(self):
        self.service_info = MicroService(
            name="scheduler",
            version="1.0.0",
            description="Intelligent crew and resource scheduling",
            depends_on=["postgres", "redis"],
            provides=["crew_scheduling", "resource_optimization"]
        )
        self.crew_assignments = {}
    
    async def handle(self, event: Event) -> Optional[List[Event]]:
        """Handle scheduling events."""
        print(f"👥 Scheduler processing: {event.event_type.value}")
        
        if event.event_type == EventType.VALIDATION_COMPLETED:
            return await self._schedule_crew(event)
        elif event.event_type == EventType.TRIP_CANCELLED:
            return await self._release_crew(event)
        
        return None
    
    def can_handle(self, event_type: EventType) -> bool:
        """Check if this service handles the event type."""
        return event_type in [
            EventType.VALIDATION_COMPLETED,
            EventType.TRIP_CANCELLED
        ]
    
    async def _schedule_crew(self, event: Event) -> List[Event]:
        """Schedule crew for validated trip."""
        if not event.payload.get('validation_passed'):
            print(f"   ⏭️  Skipping crew scheduling - validation failed")
            return []
        
        # Simulate crew assignment
        await asyncio.sleep(0.1)
        
        crew_event = Event(
            event_type=EventType.CREW_ASSIGNED,
            source_service="scheduler",
            trip_id=event.trip_id,
            priority=EventPriority.NORMAL,
            payload={
                'crew_assignments': [
                    {'position': 'PIC', 'crew_id': 'PIC001', 'name': 'Captain Smith'},
                    {'position': 'SIC', 'crew_id': 'SIC001', 'name': 'First Officer Davis'}
                ],
                'aircraft_assigned': 'N123AB',
                'assigned_at': datetime.utcnow().isoformat()
            },
            correlation_id=event.correlation_id,
            causation_id=event.event_id
        )
        
        print(f"   ✅ Crew assigned: PIC001, SIC001")
        print(f"   ✈️  Aircraft: N123AB")
        
        return [crew_event]
    
    async def _release_crew(self, event: Event) -> None:
        """Release crew for cancelled trip."""
        if event.trip_id in self.crew_assignments:
            del self.crew_assignments[event.trip_id]
            print(f"   🔄 Released crew for cancelled trip")


class VendorBotService(EventHandler):
    """Automated vendor communication and booking service."""
    
    def __init__(self):
        self.service_info = MicroService(
            name="vendor-bot",
            version="1.0.0",
            description="Automated vendor communication and bookings",
            depends_on=["postgres", "external_vendor_apis"],
            provides=["vendor_automation", "booking_management"]
        )
        self.vendor_bookings = {}
    
    async def handle(self, event: Event) -> Optional[List[Event]]:
        """Handle vendor-related events."""
        print(f"🤖 Vendor Bot processing: {event.event_type.value}")
        
        if event.event_type == EventType.CREW_ASSIGNED:
            return await self._book_services(event)
        elif event.event_type == EventType.WEATHER_ALERT:
            return await self._notify_vendors(event)
        
        return None
    
    def can_handle(self, event_type: EventType) -> bool:
        """Check if this service handles the event type."""
        return event_type in [
            EventType.CREW_ASSIGNED,
            EventType.WEATHER_ALERT
        ]
    
    async def _book_services(self, event: Event) -> List[Event]:
        """Automatically book required services."""
        # Simulate vendor bookings
        await asyncio.sleep(0.1)
        
        quote_event = Event(
            event_type=EventType.VENDOR_QUOTE_RECEIVED,
            source_service="vendor-bot",
            trip_id=event.trip_id,
            priority=EventPriority.NORMAL,
            payload={
                'vendor': 'Signature Flight Support',
                'services': ['fuel', 'ground_handling', 'catering'],
                'total_cost': 2500.00,
                'currency': 'USD',
                'quote_expires': (datetime.utcnow() + timedelta(hours=24)).isoformat()
            },
            correlation_id=event.correlation_id,
            causation_id=event.event_id
        )
        
        print(f"   💰 Received vendor quote: $2,500 (Signature Flight Support)")
        
        return [quote_event]
    
    async def _notify_vendors(self, event: Event) -> None:
        """Notify vendors of weather alerts."""
        print(f"   📧 Notified vendors of weather alert")


class BillingCheckerService(EventHandler):
    """Billing validation and payment processing service."""
    
    def __init__(self):
        self.service_info = MicroService(
            name="billing-checker",
            version="1.0.0",
            description="Billing validation and payment processing",
            depends_on=["postgres", "payment_gateway"],
            provides=["billing_validation", "payment_processing"]
        )
        self.billing_records = {}
    
    async def handle(self, event: Event) -> Optional[List[Event]]:
        """Handle billing events."""
        print(f"💳 Billing Checker processing: {event.event_type.value}")
        
        if event.event_type == EventType.VENDOR_QUOTE_RECEIVED:
            return await self._validate_billing(event)
        elif event.event_type == EventType.TRIP_CANCELLED:
            return await self._process_cancellation_fees(event)
        
        return None
    
    def can_handle(self, event_type: EventType) -> bool:
        """Check if this service handles the event type."""
        return event_type in [
            EventType.VENDOR_QUOTE_RECEIVED,
            EventType.TRIP_CANCELLED
        ]
    
    async def _validate_billing(self, event: Event) -> List[Event]:
        """Validate billing for vendor quotes."""
        quote_data = event.payload
        total_cost = quote_data.get('total_cost', 0)
        
        # Simulate billing validation
        await asyncio.sleep(0.1)
        
        # Check if billing is approved (simulate)
        billing_approved = total_cost < 10000  # Simplified approval logic
        
        if not billing_approved:
            billing_event = Event(
                event_type=EventType.BILLING_ISSUE,
                source_service="billing-checker",
                trip_id=event.trip_id,
                priority=EventPriority.HIGH,
                payload={
                    'issue_type': 'approval_required',
                    'amount': total_cost,
                    'currency': quote_data.get('currency', 'USD'),
                    'vendor': quote_data.get('vendor'),
                    'requires_approval': True
                },
                correlation_id=event.correlation_id,
                causation_id=event.event_id
            )
            
            print(f"   ⚠️  Billing approval required for ${total_cost:,.2f}")
            return [billing_event]
        
        print(f"   ✅ Billing approved for ${total_cost:,.2f}")
        return []
    
    async def _process_cancellation_fees(self, event: Event) -> None:
        """Process cancellation fees for cancelled trips."""
        print(f"   💰 Processing cancellation fees")


class ServiceOrchestrator:
    """Orchestrates all microservices."""
    
    def __init__(self):
        self.services = {
            'validator': ValidatorService(),
            'wx-notam-watcher': WeatherNotamWatcherService(),
            'permits-engine': PermitsEngineService(),
            'scheduler': SchedulerService(),
            'vendor-bot': VendorBotService(),
            'billing-checker': BillingCheckerService()
        }
        
        # Service dependency graph
        self.dependency_graph = {
            'validator': [],
            'wx-notam-watcher': [],
            'permits-engine': ['validator'],
            'scheduler': ['validator'],
            'vendor-bot': ['scheduler'],
            'billing-checker': ['vendor-bot']
        }
    
    def get_service_topology(self) -> Dict[str, Any]:
        """Get the service dependency topology."""
        return {
            'services': {
                name: {
                    'info': service.service_info.get_health_check(),
                    'dependencies': self.dependency_graph.get(name, [])
                }
                for name, service in self.services.items()
            },
            'dependency_graph': self.dependency_graph,
            'total_services': len(self.services)
        }
    
    def get_all_services(self) -> Dict[str, EventHandler]:
        """Get all services for event bus registration."""
        return self.services
    
    def get_service_metrics(self) -> Dict[str, Any]:
        """Get metrics for all services."""
        return {
            name: service.service_info.get_health_check()
            for name, service in self.services.items()
        }


def create_sample_microservice_events() -> List[Event]:
    """Create sample events to demonstrate microservice interactions."""
    base_time = datetime.utcnow()
    
    return [
        Event(
            event_type=EventType.TRIP_CREATED,
            source_service="itrip",
            trip_id="TRIP_DEMO_001",
            priority=EventPriority.HIGH,
            payload={
                'client_id': 'CLIENT_001',
                'trip_name': 'Executive Travel Demo',
                'legs': [
                    {
                        'leg_id': 'LEG_001',
                        'origin': 'KDFW',
                        'destination': 'KLAX',
                        'scheduled_departure': (base_time + timedelta(hours=24)).isoformat(),
                        'passenger_count': 6,
                        'aircraft_category': 'midsize_jet'
                    }
                ]
            },
            correlation_id="DEMO_CORR_001"
        ),
        Event(
            event_type=EventType.LEG_STATUS_CHANGED,
            source_service="itrip",
            trip_id="TRIP_DEMO_001",
            leg_id="LEG_001",
            priority=EventPriority.NORMAL,
            payload={
                'old_status': 'scheduled',
                'new_status': 'confirmed',
                'changed_at': (base_time + timedelta(hours=1)).isoformat()
            },
            correlation_id="DEMO_CORR_002"
        )
    ]
