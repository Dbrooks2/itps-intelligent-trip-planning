"""
Client Communications & Trip Packs System for ITPS.
Generates branded itineraries and sends change notifications when status changes.
"""
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json

from architecture.event_system import Event, EventType, EventHandler, EventPriority


class CommunicationType(Enum):
    """Types of client communications."""
    ITINERARY = "itinerary"
    CHANGE_MEMO = "change_memo"
    ALERT_NOTIFICATION = "alert_notification"
    CONFIRMATION = "confirmation"
    INVOICE = "invoice"
    WELCOME_PACK = "welcome_pack"
    POST_TRIP_SURVEY = "post_trip_survey"


class AlertLevel(Enum):
    """Alert levels for change notifications."""
    INFO = "info"
    WARN = "warn"
    CRITICAL = "critical"
    OK = "ok"


class DeliveryChannel(Enum):
    """Communication delivery channels."""
    EMAIL = "email"
    SMS = "sms"
    MOBILE_APP = "mobile_app"
    PORTAL = "portal"
    PRINT = "print"


@dataclass
class ClientContact:
    """Client contact information."""
    contact_id: str
    name: str
    email: str
    phone: Optional[str] = None
    role: str = "primary"  # primary, assistant, passenger, billing
    
    # Communication preferences
    preferred_channel: DeliveryChannel = DeliveryChannel.EMAIL
    receive_alerts: bool = True
    receive_itineraries: bool = True
    receive_invoices: bool = False
    
    # Notification settings
    alert_levels: List[AlertLevel] = field(default_factory=lambda: [AlertLevel.WARN, AlertLevel.CRITICAL])
    time_zone: str = "UTC"


@dataclass
class TripPack:
    """Complete trip information package."""
    trip_id: str
    client_id: str
    trip_name: str
    
    # Trip details
    departure_date: datetime
    return_date: Optional[datetime] = None
    passenger_count: int = 1
    aircraft_type: str = ""
    
    # Itinerary
    legs: List[Dict[str, Any]] = field(default_factory=list)
    
    # Services
    ground_handling: List[Dict[str, Any]] = field(default_factory=list)
    catering: List[Dict[str, Any]] = field(default_factory=list)
    transportation: List[Dict[str, Any]] = field(default_factory=list)
    hotels: List[Dict[str, Any]] = field(default_factory=list)
    
    # Status and alerts
    overall_status: str = "confirmed"
    active_alerts: List[Dict[str, Any]] = field(default_factory=list)
    
    # Branding and customization
    brand_theme: str = "executive"
    include_weather: bool = True
    include_contacts: bool = True
    
    # Generation metadata
    generated_at: datetime = field(default_factory=datetime.utcnow)
    version: int = 1


@dataclass
class ChangeMemo:
    """Change notification memo."""
    memo_id: str
    trip_id: str
    change_type: str
    
    # Change details
    previous_status: str
    new_status: str
    change_description: str
    
    # Impact assessment
    impact_level: AlertLevel
    affected_services: List[str] = field(default_factory=list)
    
    # Recommendations
    action_required: bool = False
    recommended_actions: List[str] = field(default_factory=list)
    
    # Timing
    effective_date: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)


class ClientCommunicationService:
    """Main client communication service."""
    
    def __init__(self):
        self.client_contacts = self._load_client_contacts()
        self.trip_packs: Dict[str, TripPack] = {}
        self.change_memos: Dict[str, ChangeMemo] = {}
        self.communication_templates = self._load_templates()
        
        # Tracking
        self.communications_sent = 0
        self.last_status_checks: Dict[str, AlertLevel] = {}
    
    async def handle_trip_event(self, event: Event) -> List[Event]:
        """Handle trip events and generate appropriate communications."""
        communications = []
        
        if event.event_type == EventType.TRIP_CREATED:
            communications.extend(await self._generate_welcome_pack(event))
        elif event.event_type == EventType.CREW_ASSIGNED:
            communications.extend(await self._update_itinerary(event))
        elif event.event_type == EventType.WEATHER_ALERT:
            communications.extend(await self._process_alert_change(event))
        elif event.event_type == EventType.VALIDATION_FAILED:
            communications.extend(await self._notify_validation_issues(event))
        elif event.event_type == EventType.VENDOR_QUOTE_RECEIVED:
            communications.extend(await self._update_service_confirmations(event))
        
        return communications
    
    async def _generate_welcome_pack(self, event: Event) -> List[Event]:
        """Generate initial welcome pack and itinerary."""
        trip_data = event.payload
        
        # Create trip pack
        trip_pack = TripPack(
            trip_id=event.trip_id,
            client_id=trip_data.get('client_id', 'UNKNOWN'),
            trip_name=trip_data.get('trip_name', 'Executive Travel'),
            departure_date=datetime.fromisoformat(trip_data['legs'][0]['scheduled_departure']) if trip_data.get('legs') else datetime.utcnow(),
            passenger_count=trip_data.get('passenger_count', 1),
            legs=trip_data.get('legs', [])
        )
        
        self.trip_packs[event.trip_id] = trip_pack
        
        # Generate branded itinerary
        itinerary_content = await self._generate_itinerary(trip_pack)
        
        # Create communication event
        comm_event = Event(
            event_type=EventType.AUDIT_LOG,  # Using existing event type
            source_service="client-communications",
            trip_id=event.trip_id,
            priority=EventPriority.NORMAL,
            payload={
                'communication_type': CommunicationType.WELCOME_PACK.value,
                'recipient': trip_pack.client_id,
                'content_preview': itinerary_content['preview'],
                'delivery_channel': DeliveryChannel.EMAIL.value,
                'generated_at': datetime.utcnow().isoformat()
            },
            correlation_id=event.correlation_id,
            causation_id=event.event_id
        )
        
        print(f"📧 Generated welcome pack for {trip_pack.client_id}")
        print(f"   Trip: {trip_pack.trip_name}")
        print(f"   Itinerary: {len(trip_pack.legs)} legs")
        
        return [comm_event]
    
    async def _generate_itinerary(self, trip_pack: TripPack) -> Dict[str, Any]:
        """Generate branded itinerary content."""
        
        # Create executive-branded itinerary
        itinerary = {
            'header': {
                'company': 'International Trip Planning Services',
                'logo_url': 'https://itps.com/assets/logo.png',
                'trip_name': trip_pack.trip_name,
                'trip_id': trip_pack.trip_id,
                'generated_date': trip_pack.generated_at.strftime('%B %d, %Y at %I:%M %p')
            },
            'client_info': {
                'client_id': trip_pack.client_id,
                'passenger_count': trip_pack.passenger_count,
                'aircraft_type': trip_pack.aircraft_type or 'TBD'
            },
            'flight_schedule': [],
            'services': {
                'ground_handling': trip_pack.ground_handling,
                'catering': trip_pack.catering,
                'transportation': trip_pack.transportation
            },
            'contacts': {
                'operations': '+1 (555) 123-ITPS',
                'emergency': '+1 (555) 911-ITPS',
                'concierge': 'concierge@itps.com'
            },
            'terms': 'This itinerary is subject to change. Please confirm all details 24 hours prior to departure.',
            'preview': f"Executive travel itinerary for {trip_pack.trip_name} - {len(trip_pack.legs)} legs"
        }
        
        # Add flight legs
        for i, leg in enumerate(trip_pack.legs, 1):
            flight_info = {
                'leg_number': i,
                'origin': {
                    'code': leg.get('origin', 'TBD'),
                    'name': self._get_airport_name(leg.get('origin', '')),
                    'departure_time': leg.get('scheduled_departure', 'TBD')
                },
                'destination': {
                    'code': leg.get('destination', 'TBD'),
                    'name': self._get_airport_name(leg.get('destination', '')),
                    'arrival_time': leg.get('scheduled_arrival', 'TBD')
                },
                'flight_time': self._calculate_flight_time(leg),
                'aircraft': trip_pack.aircraft_type or 'TBD'
            }
            itinerary['flight_schedule'].append(flight_info)
        
        # Add weather information if enabled
        if trip_pack.include_weather:
            itinerary['weather_outlook'] = await self._get_weather_summary(trip_pack.legs)
        
        return itinerary
    
    async def _update_itinerary(self, event: Event) -> List[Event]:
        """Update itinerary with new information (crew, aircraft, etc.)."""
        if event.trip_id not in self.trip_packs:
            return []
        
        trip_pack = self.trip_packs[event.trip_id]
        crew_data = event.payload
        
        # Update aircraft information
        if 'aircraft_assigned' in crew_data:
            trip_pack.aircraft_type = crew_data['aircraft_assigned']
        
        # Update crew information (for inclusion in itinerary)
        crew_info = []
        for assignment in crew_data.get('crew_assignments', []):
            crew_info.append(f"{assignment['position']}: {assignment['name']}")
        
        # Regenerate itinerary
        updated_itinerary = await self._generate_itinerary(trip_pack)
        
        # Create update communication
        comm_event = Event(
            event_type=EventType.AUDIT_LOG,
            source_service="client-communications",
            trip_id=event.trip_id,
            priority=EventPriority.NORMAL,
            payload={
                'communication_type': CommunicationType.ITINERARY.value,
                'update_type': 'crew_aircraft_assigned',
                'content_preview': f"Updated with crew and aircraft: {trip_pack.aircraft_type}",
                'crew_info': crew_info,
                'delivery_channel': DeliveryChannel.EMAIL.value
            },
            correlation_id=event.correlation_id,
            causation_id=event.event_id
        )
        
        print(f"📧 Updated itinerary with crew and aircraft information")
        print(f"   Aircraft: {trip_pack.aircraft_type}")
        print(f"   Crew: {', '.join(crew_info)}")
        
        return [comm_event]
    
    async def _process_alert_change(self, event: Event) -> List[Event]:
        """Process alert level changes and send change memos."""
        alert_data = event.payload
        trip_id = event.trip_id
        
        # Determine alert level
        risk_level = alert_data.get('risk_level', 'info')
        alert_level = AlertLevel.WARN if risk_level in ['moderate', 'high'] else AlertLevel.INFO
        
        if risk_level == 'critical':
            alert_level = AlertLevel.CRITICAL
        
        # Check if this represents a status change
        previous_level = self.last_status_checks.get(trip_id, AlertLevel.OK)
        
        if alert_level != previous_level:
            # Status changed - generate change memo
            memo = await self._generate_change_memo(
                trip_id=trip_id,
                change_type="weather_alert",
                previous_status=previous_level.value,
                new_status=alert_level.value,
                description=alert_data.get('message', 'Weather conditions changed'),
                impact_level=alert_level,
                recommendations=alert_data.get('recommendations', [])
            )
            
            # Update status tracking
            self.last_status_checks[trip_id] = alert_level
            
            # Create communication event
            comm_event = Event(
                event_type=EventType.AUDIT_LOG,
                source_service="client-communications",
                trip_id=trip_id,
                priority=EventPriority.HIGH if alert_level == AlertLevel.CRITICAL else EventPriority.NORMAL,
                payload={
                    'communication_type': CommunicationType.CHANGE_MEMO.value,
                    'memo_id': memo.memo_id,
                    'change_type': memo.change_type,
                    'impact_level': memo.impact_level.value,
                    'action_required': memo.action_required,
                    'delivery_channel': DeliveryChannel.EMAIL.value,
                    'also_send_sms': alert_level == AlertLevel.CRITICAL
                },
                correlation_id=event.correlation_id,
                causation_id=event.event_id
            )
            
            print(f"📧 Change memo generated: {previous_level.value.upper()} → {alert_level.value.upper()}")
            print(f"   Type: {memo.change_type}")
            print(f"   Action Required: {memo.action_required}")
            
            return [comm_event]
        
        return []
    
    async def _generate_change_memo(
        self,
        trip_id: str,
        change_type: str,
        previous_status: str,
        new_status: str,
        description: str,
        impact_level: AlertLevel,
        recommendations: List[str] = None
    ) -> ChangeMemo:
        """Generate a change notification memo."""
        
        memo_id = f"MEMO_{trip_id}_{change_type.upper()}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        # Determine if action is required
        action_required = impact_level in [AlertLevel.WARN, AlertLevel.CRITICAL]
        
        memo = ChangeMemo(
            memo_id=memo_id,
            trip_id=trip_id,
            change_type=change_type,
            previous_status=previous_status,
            new_status=new_status,
            change_description=description,
            impact_level=impact_level,
            action_required=action_required,
            recommended_actions=recommendations or []
        )
        
        # Add default recommendations based on impact level
        if impact_level == AlertLevel.CRITICAL:
            memo.recommended_actions.extend([
                "Contact ITPS Operations immediately",
                "Review alternate options",
                "Consider schedule adjustments"
            ])
        elif impact_level == AlertLevel.WARN:
            memo.recommended_actions.extend([
                "Monitor situation closely",
                "Have contingency plans ready"
            ])
        
        self.change_memos[memo_id] = memo
        return memo
    
    async def _notify_validation_issues(self, event: Event) -> List[Event]:
        """Notify client of validation issues."""
        validation_data = event.payload
        issues = validation_data.get('issues', [])
        
        if not issues:
            return []
        
        comm_event = Event(
            event_type=EventType.AUDIT_LOG,
            source_service="client-communications",
            trip_id=event.trip_id,
            priority=EventPriority.HIGH,
            payload={
                'communication_type': CommunicationType.ALERT_NOTIFICATION.value,
                'alert_type': 'validation_issues',
                'issues': issues,
                'action_required': True,
                'delivery_channel': DeliveryChannel.EMAIL.value
            },
            correlation_id=event.correlation_id,
            causation_id=event.event_id
        )
        
        print(f"📧 Validation issue notification sent")
        print(f"   Issues: {len(issues)}")
        
        return [comm_event]
    
    async def _update_service_confirmations(self, event: Event) -> List[Event]:
        """Update client with service confirmations."""
        quote_data = event.payload
        vendor_type = quote_data.get('vendor_type', 'service')
        
        # Only send updates for major service confirmations
        if vendor_type in ['ground_handling', 'catering']:
            comm_event = Event(
                event_type=EventType.AUDIT_LOG,
                source_service="client-communications",
                trip_id=event.trip_id,
                priority=EventPriority.LOW,
                payload={
                    'communication_type': CommunicationType.CONFIRMATION.value,
                    'service_type': vendor_type,
                    'status': 'confirmed',
                    'delivery_channel': DeliveryChannel.EMAIL.value
                },
                correlation_id=event.correlation_id,
                causation_id=event.event_id
            )
            
            print(f"📧 Service confirmation: {vendor_type}")
            return [comm_event]
        
        return []
    
    def _get_airport_name(self, icao_code: str) -> str:
        """Get airport name from ICAO code."""
        airport_names = {
            'KDFW': 'Dallas/Fort Worth International',
            'KLAX': 'Los Angeles International',
            'KJFK': 'John F. Kennedy International',
            'KORD': 'Chicago O\'Hare International',
            'KBOS': 'Boston Logan International',
            'KASE': 'Aspen-Pitkin County Airport'
        }
        return airport_names.get(icao_code, icao_code)
    
    def _calculate_flight_time(self, leg: Dict[str, Any]) -> str:
        """Calculate flight time for leg."""
        try:
            departure = datetime.fromisoformat(leg['scheduled_departure'].replace('Z', '+00:00'))
            arrival = datetime.fromisoformat(leg['scheduled_arrival'].replace('Z', '+00:00'))
            flight_time = arrival - departure
            
            hours = int(flight_time.total_seconds() // 3600)
            minutes = int((flight_time.total_seconds() % 3600) // 60)
            
            return f"{hours}h {minutes}m"
        except (KeyError, ValueError):
            return "TBD"
    
    async def _get_weather_summary(self, legs: List[Dict[str, Any]]) -> Dict[str, str]:
        """Get weather summary for trip legs."""
        # Simplified weather summary
        return {
            'outlook': 'Generally favorable conditions expected',
            'alerts': 'Monitor marine layer at LAX',
            'last_updated': datetime.utcnow().strftime('%B %d, %Y at %I:%M %p')
        }
    
    def _load_client_contacts(self) -> Dict[str, ClientContact]:
        """Load client contact database."""
        contacts = {}
        
        contacts['CLIENT_001'] = ClientContact(
            contact_id='CLIENT_001',
            name='John Executive',
            email='john.executive@vipcompany.com',
            phone='+1-555-123-4567',
            role='primary',
            preferred_channel=DeliveryChannel.EMAIL,
            receive_alerts=True,
            alert_levels=[AlertLevel.WARN, AlertLevel.CRITICAL]
        )
        
        contacts['CLIENT_001_ASST'] = ClientContact(
            contact_id='CLIENT_001_ASST',
            name='Sarah Assistant',
            email='sarah.assistant@vipcompany.com',
            phone='+1-555-123-4568',
            role='assistant',
            preferred_channel=DeliveryChannel.EMAIL,
            receive_alerts=True,
            alert_levels=[AlertLevel.CRITICAL]
        )
        
        return contacts
    
    def _load_templates(self) -> Dict[str, Dict[str, str]]:
        """Load communication templates."""
        return {
            'welcome_pack': {
                'subject': 'Your ITPS Executive Travel Itinerary - {trip_name}',
                'header': 'Welcome to your exclusive travel experience',
                'footer': 'Thank you for choosing ITPS for your executive travel needs.'
            },
            'change_memo': {
                'subject': 'Important Update: {trip_name} - {change_type}',
                'header': 'We wanted to inform you of an important change to your trip',
                'footer': 'Please contact us if you have any questions or concerns.'
            },
            'alert_notification': {
                'subject': 'ALERT: {trip_name} - Immediate Attention Required',
                'header': 'This message requires your immediate attention',
                'footer': 'Please contact ITPS Operations immediately at +1-555-123-ITPS'
            }
        }
    
    def get_communication_metrics(self) -> Dict[str, Any]:
        """Get communication system metrics."""
        total_memos = len(self.change_memos)
        critical_memos = len([m for m in self.change_memos.values() if m.impact_level == AlertLevel.CRITICAL])
        
        return {
            'total_communications_sent': self.communications_sent,
            'active_trip_packs': len(self.trip_packs),
            'change_memos_generated': total_memos,
            'critical_alerts': critical_memos,
            'client_contacts': len(self.client_contacts),
            'avg_response_time_minutes': 2.5  # Simulated
        }


def create_sample_communication_scenarios() -> List[Dict[str, Any]]:
    """Create sample client communication scenarios."""
    return [
        {
            'scenario': 'welcome_pack_generation',
            'description': 'New trip generates branded welcome pack and itinerary',
            'trigger': 'trip_created',
            'expected_communications': 1,
            'delivery_channels': ['email']
        },
        {
            'scenario': 'weather_alert_change',
            'description': 'Weather status changes from OK to WARN triggers change memo',
            'trigger': 'weather_alert',
            'status_change': 'OK → WARN',
            'expected_communications': 1,
            'action_required': True
        },
        {
            'scenario': 'critical_alert',
            'description': 'Critical weather alert triggers immediate notification',
            'trigger': 'critical_weather',
            'status_change': 'WARN → CRITICAL',
            'expected_communications': 1,
            'delivery_channels': ['email', 'sms'],
            'action_required': True
        },
        {
            'scenario': 'service_confirmations',
            'description': 'Vendor confirmations update client itinerary',
            'trigger': 'vendor_quote_accepted',
            'services_confirmed': ['ground_handling', 'catering'],
            'expected_communications': 2
        }
    ]
