"""
Vendor Orchestration System for ITPS.
Auto-requests quotes from preferred vendors, tracks responses, and manages commitments.
"""
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import json

from architecture.event_system import Event, EventType, EventHandler, EventPriority


class VendorType(Enum):
    """Types of vendor services."""
    GROUND_HANDLING = "ground_handling"
    FUEL = "fuel"
    CATERING = "catering"
    HANGAR = "hangar"
    CUSTOMS = "customs"
    TRANSPORT = "transport"
    HOTEL = "hotel"
    MAINTENANCE = "maintenance"


class VendorStatus(Enum):
    """Vendor status levels."""
    PREFERRED = "preferred"
    APPROVED = "approved"
    BLACKLISTED = "blacklisted"
    PENDING_APPROVAL = "pending_approval"


class QuoteStatus(Enum):
    """Quote request and response status."""
    REQUESTED = "requested"
    PENDING = "pending"
    RECEIVED = "received"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


@dataclass
class Vendor:
    """Vendor information and capabilities."""
    vendor_id: str
    name: str
    vendor_type: VendorType
    status: VendorStatus
    
    # Contact information
    contact_email: str
    contact_phone: str
    contact_person: str = ""
    
    # Service locations
    airports_served: List[str] = field(default_factory=list)
    countries_served: List[str] = field(default_factory=list)
    
    # Service capabilities
    services: List[str] = field(default_factory=list)
    min_notice_hours: int = 24
    max_capacity: Optional[int] = None
    
    # Performance metrics
    response_time_avg_hours: float = 4.0
    reliability_score: float = 95.0  # Percentage
    price_competitiveness: float = 85.0  # Percentage
    
    # SLA and terms
    quote_validity_hours: int = 24
    payment_terms: str = "Net 30"
    cancellation_policy: str = "24h notice required"


@dataclass
class QuoteRequest:
    """Quote request to vendor."""
    request_id: str
    trip_id: str
    leg_id: Optional[str] = None
    vendor_id: str = ""
    vendor_type: VendorType = VendorType.GROUND_HANDLING
    
    # Request details
    airport: str = ""
    service_date: datetime = field(default_factory=datetime.utcnow)
    services_requested: List[str] = field(default_factory=list)
    
    # Flight information
    aircraft_type: str = ""
    passenger_count: int = 0
    arrival_time: Optional[datetime] = None
    departure_time: Optional[datetime] = None
    
    # Special requirements
    special_requests: List[str] = field(default_factory=list)
    dietary_restrictions: List[str] = field(default_factory=list)
    
    # Request tracking
    status: QuoteStatus = QuoteStatus.REQUESTED
    requested_at: datetime = field(default_factory=datetime.utcnow)
    response_due: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(hours=4))
    
    # Response tracking
    quote_received_at: Optional[datetime] = None
    quote_amount: Optional[float] = None
    quote_currency: str = "USD"
    quote_expires_at: Optional[datetime] = None
    
    # Vendor response
    vendor_response: Dict[str, Any] = field(default_factory=dict)
    vendor_notes: str = ""


@dataclass
class VendorCommitment:
    """Confirmed vendor service commitment."""
    commitment_id: str
    trip_id: str
    vendor_id: str
    quote_request_id: str
    
    # Service details
    services: List[str]
    service_date: datetime
    airport: str
    
    # Financial terms
    total_amount: float
    currency: str = "USD"
    payment_terms: str = "Net 30"
    
    # Commitment tracking
    confirmed_at: datetime = field(default_factory=datetime.utcnow)
    confirmation_number: str = ""
    
    # Status tracking
    status: str = "confirmed"  # confirmed, completed, cancelled
    completed_at: Optional[datetime] = None
    
    # Invoice reconciliation
    invoice_received: bool = False
    invoice_amount: Optional[float] = None
    invoice_date: Optional[datetime] = None
    variance_amount: float = 0.0
    variance_notes: str = ""


class VendorOrchestrator:
    """Main vendor orchestration system."""
    
    def __init__(self):
        self.vendors = self._load_vendor_database()
        self.quote_requests: Dict[str, QuoteRequest] = {}
        self.commitments: Dict[str, VendorCommitment] = {}
        
        # Configuration
        self.auto_quote_enabled = True
        self.nudge_interval_hours = 2
        self.max_nudges = 3
        
        # Metrics
        self.quotes_requested = 0
        self.quotes_received = 0
        self.response_time_avg = 0.0
    
    async def handle_trip_event(self, event: Event) -> List[Event]:
        """Handle trip-related events and orchestrate vendor quotes."""
        if event.event_type == EventType.CREW_ASSIGNED:
            return await self._request_vendor_quotes(event)
        elif event.event_type == EventType.TRIP_CANCELLED:
            return await self._cancel_vendor_requests(event)
        elif event.event_type == EventType.LEG_STATUS_CHANGED:
            return await self._update_vendor_requirements(event)
        
        return []
    
    async def _request_vendor_quotes(self, event: Event) -> List[Event]:
        """Automatically request quotes from preferred vendors."""
        trip_data = event.payload
        quote_events = []
        
        print(f"🤖 Auto-requesting vendor quotes for trip {event.trip_id}")
        
        # Extract flight information
        aircraft_type = trip_data.get('aircraft_assigned', 'Unknown')
        crew_assignments = trip_data.get('crew_assignments', [])
        
        # For demo, assume we have trip legs from context
        sample_legs = [
            {
                'leg_id': 'LEG_001',
                'origin': 'KDFW',
                'destination': 'KLAX',
                'departure_time': datetime.utcnow() + timedelta(hours=24),
                'arrival_time': datetime.utcnow() + timedelta(hours=27, minutes=30),
                'passenger_count': 6
            }
        ]
        
        for leg in sample_legs:
            # Request quotes for destination airport services
            destination = leg['destination']
            
            # Ground handling quote
            gh_request = await self._create_quote_request(
                trip_id=event.trip_id,
                leg_id=leg['leg_id'],
                vendor_type=VendorType.GROUND_HANDLING,
                airport=destination,
                service_date=leg['arrival_time'],
                aircraft_type=aircraft_type,
                passenger_count=leg['passenger_count'],
                services=['ramp_handling', 'passenger_services', 'baggage_handling']
            )
            
            # Fuel quote
            fuel_request = await self._create_quote_request(
                trip_id=event.trip_id,
                leg_id=leg['leg_id'],
                vendor_type=VendorType.FUEL,
                airport=destination,
                service_date=leg['arrival_time'],
                aircraft_type=aircraft_type,
                services=['jet_fuel', 'fuel_uplift']
            )
            
            # Catering quote (if passengers > 4)
            if leg['passenger_count'] > 4:
                catering_request = await self._create_quote_request(
                    trip_id=event.trip_id,
                    leg_id=leg['leg_id'],
                    vendor_type=VendorType.CATERING,
                    airport=destination,
                    service_date=leg['departure_time'],
                    aircraft_type=aircraft_type,
                    passenger_count=leg['passenger_count'],
                    services=['executive_catering', 'beverages']
                )
                
                # Create events for each quote request
                for request in [gh_request, fuel_request, catering_request]:
                    if request:
                        quote_event = Event(
                            event_type=EventType.VENDOR_QUOTE_RECEIVED,  # Using existing event type
                            source_service="vendor-orchestrator",
                            trip_id=event.trip_id,
                            leg_id=leg['leg_id'],
                            priority=EventPriority.NORMAL,
                            payload={
                                'quote_request_id': request.request_id,
                                'vendor_type': request.vendor_type.value,
                                'airport': request.airport,
                                'services': request.services_requested,
                                'status': 'requested'
                            },
                            correlation_id=event.correlation_id,
                            causation_id=event.event_id
                        )
                        quote_events.append(quote_event)
        
        print(f"   📨 Sent {len(quote_events)} quote requests to preferred vendors")
        return quote_events
    
    async def _create_quote_request(
        self,
        trip_id: str,
        leg_id: str,
        vendor_type: VendorType,
        airport: str,
        service_date: datetime,
        aircraft_type: str,
        passenger_count: int = 0,
        services: List[str] = None
    ) -> Optional[QuoteRequest]:
        """Create and send quote request to preferred vendor."""
        
        # Find preferred vendor for this airport and service type
        preferred_vendor = self._find_preferred_vendor(airport, vendor_type)
        
        if not preferred_vendor:
            print(f"   ⚠️  No preferred {vendor_type.value} vendor for {airport}")
            return None
        
        # Create quote request
        request_id = f"QR_{trip_id}_{vendor_type.value.upper()}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        quote_request = QuoteRequest(
            request_id=request_id,
            trip_id=trip_id,
            leg_id=leg_id,
            vendor_id=preferred_vendor.vendor_id,
            vendor_type=vendor_type,
            airport=airport,
            service_date=service_date,
            services_requested=services or [],
            aircraft_type=aircraft_type,
            passenger_count=passenger_count,
            response_due=datetime.utcnow() + timedelta(hours=preferred_vendor.response_time_avg_hours)
        )
        
        # Store request
        self.quote_requests[request_id] = quote_request
        
        # Simulate sending request to vendor
        await self._send_quote_request_to_vendor(quote_request, preferred_vendor)
        
        self.quotes_requested += 1
        
        print(f"   📨 Quote requested from {preferred_vendor.name} for {vendor_type.value}")
        
        return quote_request
    
    async def _send_quote_request_to_vendor(self, request: QuoteRequest, vendor: Vendor) -> None:
        """Send quote request to vendor (simulated)."""
        # In production, this would:
        # 1. Send email/API request to vendor
        # 2. Include all flight details and requirements
        # 3. Set up tracking for response
        
        # Simulate vendor response delay
        asyncio.create_task(self._simulate_vendor_response(request, vendor))
    
    async def _simulate_vendor_response(self, request: QuoteRequest, vendor: Vendor) -> None:
        """Simulate vendor quote response with optional ML enhancement."""
        # Wait for simulated response time
        response_delay = min(vendor.response_time_avg_hours, 0.1)  # Max 0.1 seconds for demo
        await asyncio.sleep(response_delay)
        
        # Try to use ML pricing prediction if available
        base_amount = await self._get_ml_enhanced_pricing(request, vendor)
        
        if base_amount is None:
            # Fallback to rule-based pricing
            quote_amounts = {
                VendorType.GROUND_HANDLING: 850.0,
                VendorType.FUEL: 2400.0,
                VendorType.CATERING: 450.0,
                VendorType.HANGAR: 300.0,
                VendorType.TRANSPORT: 200.0
            }
            
            base_amount = quote_amounts.get(request.vendor_type, 500.0)
            
            # Add passenger-based pricing for catering
            if request.vendor_type == VendorType.CATERING:
                base_amount = base_amount + (request.passenger_count * 35.0)
        
        # Update quote request with response
        request.status = QuoteStatus.RECEIVED
        request.quote_received_at = datetime.utcnow()
        request.quote_amount = base_amount
        request.quote_expires_at = datetime.utcnow() + timedelta(hours=vendor.quote_validity_hours)
        request.vendor_response = {
            'quote_id': f"Q_{vendor.vendor_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            'services_included': request.services_requested,
            'terms': vendor.payment_terms,
            'cancellation_policy': vendor.cancellation_policy,
            'special_notes': 'Quote valid for 24 hours'
        }
        
        self.quotes_received += 1
        
        print(f"   ✅ Quote received from {vendor.name}: ${base_amount:,.2f}")
    
    async def accept_quote(self, request_id: str) -> Optional[VendorCommitment]:
        """Accept a vendor quote and create commitment."""
        if request_id not in self.quote_requests:
            return None
        
        request = self.quote_requests[request_id]
        
        if request.status != QuoteStatus.RECEIVED:
            print(f"   ❌ Cannot accept quote - status: {request.status.value}")
            return None
        
        # Create vendor commitment
        commitment_id = f"COMMIT_{request.trip_id}_{request.vendor_type.value.upper()}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        commitment = VendorCommitment(
            commitment_id=commitment_id,
            trip_id=request.trip_id,
            vendor_id=request.vendor_id,
            quote_request_id=request_id,
            services=request.services_requested,
            service_date=request.service_date,
            airport=request.airport,
            total_amount=request.quote_amount or 0.0,
            currency=request.quote_currency,
            confirmation_number=request.vendor_response.get('quote_id', '')
        )
        
        # Update request status
        request.status = QuoteStatus.ACCEPTED
        
        # Store commitment
        self.commitments[commitment_id] = commitment
        
        vendor = self._get_vendor(request.vendor_id)
        vendor_name = vendor.name if vendor else request.vendor_id
        
        print(f"   ✅ Quote accepted: {vendor_name} - ${commitment.total_amount:,.2f}")
        print(f"   📋 Commitment ID: {commitment_id}")
        
        return commitment
    
    async def _cancel_vendor_requests(self, event: Event) -> List[Event]:
        """Cancel vendor requests for cancelled trip."""
        cancelled_requests = []
        
        for request_id, request in self.quote_requests.items():
            if request.trip_id == event.trip_id and request.status in [QuoteStatus.REQUESTED, QuoteStatus.PENDING]:
                request.status = QuoteStatus.CANCELLED
                cancelled_requests.append(request)
        
        # Cancel commitments
        cancelled_commitments = []
        for commitment_id, commitment in self.commitments.items():
            if commitment.trip_id == event.trip_id and commitment.status == 'confirmed':
                commitment.status = 'cancelled'
                cancelled_commitments.append(commitment)
        
        if cancelled_requests or cancelled_commitments:
            print(f"   🚫 Cancelled {len(cancelled_requests)} quote requests and {len(cancelled_commitments)} commitments")
        
        return []
    
    async def nudge_vendors(self) -> List[str]:
        """Send nudges to vendors who haven't responded."""
        nudged_vendors = []
        current_time = datetime.utcnow()
        
        for request_id, request in self.quote_requests.items():
            if (request.status == QuoteStatus.REQUESTED and 
                current_time > request.response_due and
                request.vendor_response.get('nudge_count', 0) < self.max_nudges):
                
                # Send nudge
                vendor = self._get_vendor(request.vendor_id)
                if vendor:
                    await self._send_nudge_to_vendor(request, vendor)
                    nudged_vendors.append(f"{vendor.name} ({request.vendor_type.value})")
                    
                    # Update nudge count
                    if 'nudge_count' not in request.vendor_response:
                        request.vendor_response['nudge_count'] = 0
                    request.vendor_response['nudge_count'] += 1
                    request.vendor_response['last_nudge'] = current_time.isoformat()
        
        if nudged_vendors:
            print(f"   📢 Nudged {len(nudged_vendors)} vendors for overdue quotes")
        
        return nudged_vendors
    
    async def _send_nudge_to_vendor(self, request: QuoteRequest, vendor: Vendor) -> None:
        """Send nudge to vendor for overdue quote."""
        # In production: send follow-up email/SMS
        print(f"   📢 Nudging {vendor.name} for overdue quote (Request: {request.request_id})")
    
    def _find_preferred_vendor(self, airport: str, vendor_type: VendorType) -> Optional[Vendor]:
        """Find preferred vendor for airport and service type."""
        preferred_vendors = [
            v for v in self.vendors.values()
            if (v.vendor_type == vendor_type and
                v.status == VendorStatus.PREFERRED and
                (airport in v.airports_served or len(v.airports_served) == 0))
        ]
        
        if preferred_vendors:
            # Return vendor with best reliability score
            return max(preferred_vendors, key=lambda v: v.reliability_score)
        
        return None
    
    def _get_vendor(self, vendor_id: str) -> Optional[Vendor]:
        """Get vendor by ID."""
        return self.vendors.get(vendor_id)
    
    def _load_vendor_database(self) -> Dict[str, Vendor]:
        """Load vendor database (simulated)."""
        vendors = {}
        
        # Ground handling vendors
        vendors['SIGNATURE_DFW'] = Vendor(
            vendor_id='SIGNATURE_DFW',
            name='Signature Flight Support DFW',
            vendor_type=VendorType.GROUND_HANDLING,
            status=VendorStatus.PREFERRED,
            contact_email='ops@signature.aero',
            contact_phone='(214) 555-0123',
            contact_person='John Martinez',
            airports_served=['KDFW', 'KADS', 'KFTW'],
            services=['ramp_handling', 'passenger_services', 'baggage_handling', 'customs'],
            response_time_avg_hours=2.0,
            reliability_score=98.5,
            price_competitiveness=90.0
        )
        
        vendors['ATLANTIC_LAX'] = Vendor(
            vendor_id='ATLANTIC_LAX',
            name='Atlantic Aviation LAX',
            vendor_type=VendorType.GROUND_HANDLING,
            status=VendorStatus.PREFERRED,
            contact_email='lax@atlanticaviation.com',
            contact_phone='(310) 555-0456',
            contact_person='Sarah Wilson',
            airports_served=['KLAX', 'KBUR', 'KLGB'],
            services=['ramp_handling', 'passenger_services', 'baggage_handling'],
            response_time_avg_hours=1.5,
            reliability_score=96.8,
            price_competitiveness=88.0
        )
        
        # Fuel vendors
        vendors['AVFUEL_DFW'] = Vendor(
            vendor_id='AVFUEL_DFW',
            name='Avfuel Dallas',
            vendor_type=VendorType.FUEL,
            status=VendorStatus.PREFERRED,
            contact_email='dallas@avfuel.com',
            contact_phone='(214) 555-0789',
            contact_person='Mike Thompson',
            airports_served=['KDFW', 'KADS', 'KDAL'],
            services=['jet_fuel', 'fuel_uplift', 'fuel_testing'],
            response_time_avg_hours=1.0,
            reliability_score=99.2,
            price_competitiveness=92.0
        )
        
        vendors['WORLD_FUEL_LAX'] = Vendor(
            vendor_id='WORLD_FUEL_LAX',
            name='World Fuel Services LAX',
            vendor_type=VendorType.FUEL,
            status=VendorStatus.PREFERRED,
            contact_email='lax@wfscorp.com',
            contact_phone='(310) 555-0321',
            contact_person='Lisa Chen',
            airports_served=['KLAX', 'KBUR', 'KSNA'],
            services=['jet_fuel', 'fuel_uplift', 'into_plane_services'],
            response_time_avg_hours=0.5,
            reliability_score=97.5,
            price_competitiveness=89.0
        )
        
        # Catering vendors
        vendors['JETSTREAM_CATERING'] = Vendor(
            vendor_id='JETSTREAM_CATERING',
            name='Jetstream Executive Catering',
            vendor_type=VendorType.CATERING,
            status=VendorStatus.PREFERRED,
            contact_email='orders@jetstreamcatering.com',
            contact_phone='(555) 123-FOOD',
            contact_person='Chef Amanda Foster',
            airports_served=['KDFW', 'KLAX', 'KJFK', 'KORD'],
            services=['executive_catering', 'beverages', 'special_diets'],
            min_notice_hours=4,
            response_time_avg_hours=2.0,
            reliability_score=94.5,
            price_competitiveness=85.0
        )
        
        return vendors
    
    async def _get_ml_enhanced_pricing(self, request: QuoteRequest, vendor: Vendor) -> Optional[float]:
        """Get ML-enhanced pricing prediction if available."""
        try:
            # Try to import and use ML pricing predictor
            from ml_implementations.pricing_predictor import VendorPricingPredictor
            
            # Create pricing predictor instance (in production, this would be cached)
            pricing_predictor = VendorPricingPredictor()
            
            # Prepare quote request for ML prediction
            quote_request_data = {
                'vendor_type': request.vendor_type.value,
                'airport': request.airport,
                'passenger_count': request.passenger_count,
                'aircraft_type': request.aircraft_type,
                'service_date': request.service_date,
                'requested_at': request.requested_at,
                'special_requests': request.special_requests
            }
            
            # Get ML prediction
            prediction = pricing_predictor.predict_price(quote_request_data)
            
            if prediction and prediction.get('confidence_score', 0) > 0.6:
                predicted_price = prediction['predicted_price']
                
                # Add some realistic variation (±10%) to simulate market conditions
                import random
                variation = random.uniform(0.9, 1.1)
                final_price = predicted_price * variation
                
                print(f"   🤖 ML pricing used: ${final_price:.2f} (confidence: {prediction['confidence_score']:.2f})")
                return final_price
            else:
                print(f"   ⚠️  ML pricing low confidence: {prediction.get('confidence_score', 0):.2f}")
                return None
                
        except ImportError:
            # ML components not available
            return None
        except Exception as e:
            print(f"   ❌ ML pricing error: {e}")
            return None
    
    def get_orchestration_metrics(self) -> Dict[str, Any]:
        """Get vendor orchestration metrics."""
        total_requests = len(self.quote_requests)
        completed_requests = len([r for r in self.quote_requests.values() if r.status == QuoteStatus.RECEIVED])
        pending_requests = len([r for r in self.quote_requests.values() if r.status == QuoteStatus.REQUESTED])
        
        response_rate = (completed_requests / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'total_quote_requests': total_requests,
            'quotes_received': completed_requests,
            'pending_quotes': pending_requests,
            'response_rate_percent': response_rate,
            'average_response_time_hours': self.response_time_avg,
            'total_commitments': len(self.commitments),
            'preferred_vendors': len([v for v in self.vendors.values() if v.status == VendorStatus.PREFERRED]),
            'total_vendors': len(self.vendors)
        }
    
    def get_vendor_performance(self) -> Dict[str, Any]:
        """Get vendor performance analytics."""
        vendor_stats = {}
        
        for vendor_id, vendor in self.vendors.items():
            requests = [r for r in self.quote_requests.values() if r.vendor_id == vendor_id]
            responses = [r for r in requests if r.status == QuoteStatus.RECEIVED]
            
            vendor_stats[vendor_id] = {
                'name': vendor.name,
                'type': vendor.vendor_type.value,
                'requests_sent': len(requests),
                'responses_received': len(responses),
                'response_rate': (len(responses) / len(requests) * 100) if requests else 0,
                'reliability_score': vendor.reliability_score,
                'avg_response_time': vendor.response_time_avg_hours
            }
        
        return vendor_stats


def create_sample_vendor_scenarios() -> List[Dict[str, Any]]:
    """Create sample vendor orchestration scenarios."""
    return [
        {
            'scenario': 'new_trip_auto_quotes',
            'description': 'New trip triggers automatic vendor quote requests',
            'expected_quotes': 3,  # Ground handling, fuel, catering
            'airports': ['KDFW', 'KLAX'],
            'services': ['ground_handling', 'fuel', 'catering']
        },
        {
            'scenario': 'vendor_nudging',
            'description': 'Vendors who don\'t respond get nudged',
            'overdue_quotes': 2,
            'nudges_sent': 2
        },
        {
            'scenario': 'quote_acceptance',
            'description': 'Accept vendor quotes and create commitments',
            'quotes_to_accept': 3,
            'expected_commitments': 3
        },
        {
            'scenario': 'trip_cancellation',
            'description': 'Trip cancellation cancels vendor requests',
            'cancelled_requests': 3,
            'cancelled_commitments': 2
        }
    ]
