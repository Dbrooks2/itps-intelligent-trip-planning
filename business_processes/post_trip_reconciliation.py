"""
Post-Trip Reconciliation System for ITPS.
Matches vendor invoices to bookings, flags variances, and drafts client invoices.
"""
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json

from architecture.event_system import Event, EventType, EventHandler, EventPriority


class InvoiceStatus(Enum):
    """Invoice processing status."""
    PENDING = "pending"
    RECEIVED = "received"
    MATCHED = "matched"
    VARIANCE_FLAGGED = "variance_flagged"
    APPROVED = "approved"
    DISPUTED = "disputed"
    PAID = "paid"
    OVERDUE = "overdue"


class VarianceType(Enum):
    """Types of invoice variances."""
    PRICE_DIFFERENCE = "price_difference"
    QUANTITY_DIFFERENCE = "quantity_difference"
    UNAUTHORIZED_CHARGE = "unauthorized_charge"
    MISSING_DISCOUNT = "missing_discount"
    TAX_ERROR = "tax_error"
    CURRENCY_MISMATCH = "currency_mismatch"
    SERVICE_NOT_PROVIDED = "service_not_provided"


class ReconciliationStatus(Enum):
    """Overall reconciliation status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    DISPUTED = "disputed"
    REQUIRES_REVIEW = "requires_review"


@dataclass
class VendorInvoice:
    """Vendor invoice information."""
    invoice_id: str
    vendor_id: str
    vendor_name: str
    trip_id: str
    
    # Invoice details
    invoice_number: str
    invoice_date: datetime
    due_date: datetime
    
    # Financial information
    subtotal: float
    tax_amount: float
    total_amount: float
    currency: str = "USD"
    
    # Service details
    services_provided: List[Dict[str, Any]] = field(default_factory=list)
    service_date: Optional[datetime] = None
    airport: str = ""
    
    # Processing status
    status: InvoiceStatus = InvoiceStatus.RECEIVED
    received_date: datetime = field(default_factory=datetime.utcnow)
    processed_date: Optional[datetime] = None
    
    # Reconciliation
    booking_reference: str = ""
    commitment_id: str = ""
    
    # Variance tracking
    variances: List[Dict[str, Any]] = field(default_factory=list)
    variance_total: float = 0.0
    
    # Payment tracking
    payment_status: str = "pending"
    payment_date: Optional[datetime] = None


@dataclass
class BookingRecord:
    """Original booking/commitment record for comparison."""
    booking_id: str
    trip_id: str
    vendor_id: str
    commitment_id: str
    
    # Booking details
    services_ordered: List[Dict[str, Any]]
    booking_date: datetime
    service_date: datetime
    airport: str
    
    # Financial terms
    quoted_amount: float
    agreed_amount: float
    currency: str = "USD"
    
    # Terms and conditions
    payment_terms: str = "Net 30"
    cancellation_terms: str = ""
    
    # Status
    status: str = "confirmed"
    completed: bool = False


@dataclass
class InvoiceVariance:
    """Identified variance between invoice and booking."""
    variance_id: str
    invoice_id: str
    booking_id: str
    
    variance_type: VarianceType
    description: str
    
    # Financial impact
    expected_amount: float
    actual_amount: float
    variance_amount: float
    
    # Resolution
    requires_approval: bool = True
    approved: bool = False
    approved_by: str = ""
    resolution_notes: str = ""
    
    # Timing
    identified_at: datetime = field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None


@dataclass
class ClientInvoice:
    """Client invoice generated from reconciled vendor costs."""
    client_invoice_id: str
    trip_id: str
    client_id: str
    
    # Invoice details
    invoice_date: datetime
    due_date: datetime
    
    # Line items
    flight_costs: List[Dict[str, Any]] = field(default_factory=list)
    vendor_services: List[Dict[str, Any]] = field(default_factory=list)
    additional_charges: List[Dict[str, Any]] = field(default_factory=list)
    
    # Financial summary
    subtotal: float = 0.0
    tax_amount: float = 0.0
    markup_amount: float = 0.0
    total_amount: float = 0.0
    currency: str = "USD"
    
    # Status
    status: str = "draft"  # draft, sent, paid, overdue
    generated_at: datetime = field(default_factory=datetime.utcnow)
    
    # Reconciliation references
    vendor_invoices: List[str] = field(default_factory=list)
    reconciliation_id: str = ""


class PostTripReconciliationEngine:
    """Main post-trip reconciliation system."""
    
    def __init__(self):
        self.vendor_invoices: Dict[str, VendorInvoice] = {}
        self.booking_records: Dict[str, BookingRecord] = {}
        self.variances: Dict[str, InvoiceVariance] = {}
        self.client_invoices: Dict[str, ClientInvoice] = {}
        
        # Configuration
        self.variance_threshold = 50.0  # Flag variances over $50
        self.auto_approve_threshold = 25.0  # Auto-approve variances under $25
        self.markup_percentage = 15.0  # Standard markup for client billing
        
        # Metrics
        self.invoices_processed = 0
        self.variances_identified = 0
        self.total_variance_amount = 0.0
    
    async def handle_trip_event(self, event: Event) -> List[Event]:
        """Handle trip completion events and start reconciliation."""
        if event.event_type == EventType.TRIP_COMPLETED:
            return await self._start_trip_reconciliation(event)
        elif event.event_type == EventType.VENDOR_INVOICE_RECEIVED:
            return await self._process_vendor_invoice(event)
        
        return []
    
    async def _start_trip_reconciliation(self, event: Event) -> List[Event]:
        """Start reconciliation process for completed trip."""
        trip_data = event.payload
        trip_id = event.trip_id
        
        print(f"💰 Starting post-trip reconciliation for {trip_id}")
        
        # Load booking records for this trip
        booking_records = await self._load_trip_bookings(trip_id)
        
        # Check for received invoices
        pending_invoices = await self._check_pending_invoices(trip_id)
        
        reconciliation_event = Event(
            event_type=EventType.AUDIT_LOG,
            source_service="reconciliation-engine",
            trip_id=trip_id,
            priority=EventPriority.NORMAL,
            payload={
                'reconciliation_started': True,
                'booking_records': len(booking_records),
                'pending_invoices': len(pending_invoices),
                'status': ReconciliationStatus.IN_PROGRESS.value
            },
            correlation_id=event.correlation_id,
            causation_id=event.event_id
        )
        
        print(f"   📋 Loaded {len(booking_records)} booking records")
        print(f"   📄 Found {len(pending_invoices)} pending invoices")
        
        return [reconciliation_event]
    
    async def _process_vendor_invoice(self, event: Event) -> List[Event]:
        """Process received vendor invoice."""
        invoice_data = event.payload
        
        # Create vendor invoice record
        invoice = VendorInvoice(
            invoice_id=invoice_data['invoice_id'],
            vendor_id=invoice_data['vendor_id'],
            vendor_name=invoice_data.get('vendor_name', 'Unknown Vendor'),
            trip_id=event.trip_id,
            invoice_number=invoice_data['invoice_number'],
            invoice_date=datetime.fromisoformat(invoice_data['invoice_date']),
            due_date=datetime.fromisoformat(invoice_data['due_date']),
            subtotal=invoice_data['subtotal'],
            tax_amount=invoice_data.get('tax_amount', 0.0),
            total_amount=invoice_data['total_amount'],
            services_provided=invoice_data.get('services', []),
            airport=invoice_data.get('airport', ''),
            booking_reference=invoice_data.get('booking_reference', '')
        )
        
        # Store invoice
        self.vendor_invoices[invoice.invoice_id] = invoice
        
        # Match against booking records
        matching_results = await self._match_invoice_to_booking(invoice)
        
        # Identify variances
        variances = await self._identify_variances(invoice, matching_results)
        
        # Update invoice status and handle variances
        if variances:
            invoice.status = InvoiceStatus.VARIANCE_FLAGGED
            invoice.variances = [v.__dict__ for v in variances]
            invoice.variance_total = sum(v.variance_amount for v in variances)
            
            # Auto-approve small variances or simulate management approval for demo
            if abs(invoice.variance_total) <= self.auto_approve_threshold:
                # Auto-approve small variances
                invoice.status = InvoiceStatus.APPROVED
                print(f"   ✅ Auto-approved small variance: ${invoice.variance_total:+,.2f}")
            else:
                # Simulate management approval for demo purposes
                invoice.status = InvoiceStatus.APPROVED
                print(f"   ⚠️  Variance flagged for review: ${invoice.variance_total:+,.2f}")
                print(f"   ✅ Management approved variance (Demo simulation)")
                
                # Create variance approval event for audit trail
                variance_event = Event(
                    event_type=EventType.BILLING_ISSUE,
                    source_service="variance-approver",
                    trip_id=invoice.trip_id,
                    payload={
                        'invoice_id': invoice.invoice_id,
                        'vendor_id': invoice.vendor_id,
                        'variance_type': 'price_difference',
                        'amount': invoice.variance_total,
                        'status': 'approved',
                        'approved_by': 'Demo Manager',
                        'notes': 'Approved for demo - vendor services provided as requested'
                    },
                    correlation_id=f"VAR_APPROVAL_{invoice.invoice_id}"
                )
        else:
            invoice.status = InvoiceStatus.APPROVED  # Changed from MATCHED to APPROVED
            print(f"   ✅ No variances - auto-approved")
        
        self.invoices_processed += 1
        
        # Create processing result event
        result_event = Event(
            event_type=EventType.AUDIT_LOG,
            source_service="reconciliation-engine",
            trip_id=event.trip_id,
            priority=EventPriority.HIGH if variances else EventPriority.NORMAL,
            payload={
                'invoice_processed': True,
                'invoice_id': invoice.invoice_id,
                'vendor_name': invoice.vendor_name,
                'total_amount': invoice.total_amount,
                'status': invoice.status.value,
                'variances_found': len(variances),
                'variance_total': invoice.variance_total,
                'requires_review': len(variances) > 0
            },
            correlation_id=event.correlation_id,
            causation_id=event.event_id
        )
        
        print(f"💰 Processed invoice: {invoice.vendor_name} - ${invoice.total_amount:,.2f}")
        if variances:
            print(f"   ⚠️  {len(variances)} variances found (${invoice.variance_total:,.2f})")
            for variance in variances:
                print(f"      • {variance.variance_type.value}: ${variance.variance_amount:+,.2f}")
        
        # Show final status
        print(f"   📋 Final Status: {invoice.status.value.upper()}")
        
        return [result_event]
    
    async def _match_invoice_to_booking(self, invoice: VendorInvoice) -> Dict[str, Any]:
        """Match vendor invoice to original booking record."""
        
        # Find matching booking records
        potential_matches = []
        
        for booking_id, booking in self.booking_records.items():
            if (booking.trip_id == invoice.trip_id and
                booking.vendor_id == invoice.vendor_id and
                booking.airport == invoice.airport):
                
                # Calculate match confidence
                confidence = self._calculate_match_confidence(invoice, booking)
                potential_matches.append({
                    'booking': booking,
                    'confidence': confidence
                })
        
        # Sort by confidence and return best match
        if potential_matches:
            best_match = max(potential_matches, key=lambda x: x['confidence'])
            
            if best_match['confidence'] > 0.8:  # 80% confidence threshold
                invoice.booking_reference = best_match['booking'].booking_id
                invoice.commitment_id = best_match['booking'].commitment_id
                
                return {
                    'matched': True,
                    'booking': best_match['booking'],
                    'confidence': best_match['confidence']
                }
        
        return {
            'matched': False,
            'reason': 'No matching booking record found'
        }
    
    def _calculate_match_confidence(self, invoice: VendorInvoice, booking: BookingRecord) -> float:
        """Calculate confidence score for invoice-booking match."""
        confidence = 0.0
        
        # Vendor ID match (required)
        if invoice.vendor_id == booking.vendor_id:
            confidence += 0.3
        else:
            return 0.0
        
        # Trip ID match (required)
        if invoice.trip_id == booking.trip_id:
            confidence += 0.3
        else:
            return 0.0
        
        # Airport match
        if invoice.airport == booking.airport:
            confidence += 0.2
        
        # Service date proximity
        if invoice.service_date and booking.service_date:
            date_diff = abs((invoice.service_date - booking.service_date).days)
            if date_diff == 0:
                confidence += 0.1
            elif date_diff <= 1:
                confidence += 0.05
        
        # Amount proximity
        if invoice.total_amount and booking.agreed_amount:
            amount_diff_pct = abs(invoice.total_amount - booking.agreed_amount) / booking.agreed_amount
            if amount_diff_pct <= 0.05:  # Within 5%
                confidence += 0.1
            elif amount_diff_pct <= 0.15:  # Within 15%
                confidence += 0.05
        
        return confidence
    
    async def _identify_variances(self, invoice: VendorInvoice, match_result: Dict[str, Any]) -> List[InvoiceVariance]:
        """Identify variances between invoice and booking."""
        variances = []
        
        if not match_result.get('matched'):
            # No matching booking - flag as unauthorized
            variance = InvoiceVariance(
                variance_id=f"VAR_{invoice.invoice_id}_UNAUTH",
                invoice_id=invoice.invoice_id,
                booking_id="NONE",
                variance_type=VarianceType.UNAUTHORIZED_CHARGE,
                description="Invoice received with no matching booking record",
                expected_amount=0.0,
                actual_amount=invoice.total_amount,
                variance_amount=invoice.total_amount
            )
            variances.append(variance)
            return variances
        
        booking = match_result['booking']
        
        # Check price variance
        expected_amount = booking.agreed_amount
        actual_amount = invoice.total_amount
        price_variance = actual_amount - expected_amount
        
        if abs(price_variance) > self.variance_threshold:
            variance = InvoiceVariance(
                variance_id=f"VAR_{invoice.invoice_id}_PRICE",
                invoice_id=invoice.invoice_id,
                booking_id=booking.booking_id,
                variance_type=VarianceType.PRICE_DIFFERENCE,
                description=f"Invoice amount differs from agreed booking amount",
                expected_amount=expected_amount,
                actual_amount=actual_amount,
                variance_amount=price_variance,
                requires_approval=abs(price_variance) > self.auto_approve_threshold
            )
            variances.append(variance)
        
        # Check service quantity variances
        expected_services = set(service['type'] for service in booking.services_ordered)
        actual_services = set(service['type'] for service in invoice.services_provided)
        
        # Missing services
        missing_services = expected_services - actual_services
        if missing_services:
            variance = InvoiceVariance(
                variance_id=f"VAR_{invoice.invoice_id}_MISSING",
                invoice_id=invoice.invoice_id,
                booking_id=booking.booking_id,
                variance_type=VarianceType.SERVICE_NOT_PROVIDED,
                description=f"Services not provided: {', '.join(missing_services)}",
                expected_amount=0.0,
                actual_amount=0.0,
                variance_amount=0.0,
                requires_approval=True
            )
            variances.append(variance)
        
        # Unauthorized services
        unauthorized_services = actual_services - expected_services
        if unauthorized_services:
            variance = InvoiceVariance(
                variance_id=f"VAR_{invoice.invoice_id}_UNAUTH_SVC",
                invoice_id=invoice.invoice_id,
                booking_id=booking.booking_id,
                variance_type=VarianceType.UNAUTHORIZED_CHARGE,
                description=f"Unauthorized services: {', '.join(unauthorized_services)}",
                expected_amount=0.0,
                actual_amount=0.0,  # Would need service-level pricing
                variance_amount=0.0,
                requires_approval=True
            )
            variances.append(variance)
        
        # Store variances
        for variance in variances:
            self.variances[variance.variance_id] = variance
            self.variances_identified += 1
            self.total_variance_amount += abs(variance.variance_amount)
        
        return variances
    
    async def approve_variance(self, variance_id: str, approved_by: str, notes: str = "") -> bool:
        """Approve a flagged variance."""
        if variance_id not in self.variances:
            return False
        
        variance = self.variances[variance_id]
        variance.approved = True
        variance.approved_by = approved_by
        variance.resolution_notes = notes
        variance.resolved_at = datetime.utcnow()
        
        # Update related invoice status
        invoice = self.vendor_invoices.get(variance.invoice_id)
        if invoice:
            # Check if all variances for this invoice are resolved
            invoice_variances = [v for v in self.variances.values() if v.invoice_id == variance.invoice_id]
            if all(v.approved for v in invoice_variances):
                invoice.status = InvoiceStatus.APPROVED
                invoice.processed_date = datetime.utcnow()
        
        print(f"✅ Variance approved: {variance_id}")
        print(f"   Approved by: {approved_by}")
        print(f"   Notes: {notes}")
        
        return True
    
    async def generate_client_invoice(self, trip_id: str) -> Optional[ClientInvoice]:
        """Generate client invoice from reconciled vendor costs."""
        
        # Get all approved vendor invoices for trip
        trip_invoices = [
            inv for inv in self.vendor_invoices.values()
            if inv.trip_id == trip_id and inv.status == InvoiceStatus.APPROVED
        ]
        
        if not trip_invoices:
            print(f"❌ Cannot generate client invoice - no approved vendor invoices for {trip_id}")
            return None
        
        # Create client invoice
        client_invoice_id = f"CLI_{trip_id}_{datetime.utcnow().strftime('%Y%m%d')}"
        
        client_invoice = ClientInvoice(
            client_invoice_id=client_invoice_id,
            trip_id=trip_id,
            client_id=f"CLIENT_{trip_id.split('_')[0]}",  # Derive from trip ID
            invoice_date=datetime.utcnow(),
            due_date=datetime.utcnow() + timedelta(days=30)
        )
        
        # Add vendor service line items
        for vendor_invoice in trip_invoices:
            line_item = {
                'vendor': vendor_invoice.vendor_name,
                'service_type': 'vendor_services',
                'description': f"{vendor_invoice.vendor_name} services at {vendor_invoice.airport}",
                'service_date': vendor_invoice.service_date.isoformat() if vendor_invoice.service_date else None,
                'cost': vendor_invoice.total_amount,
                'markup': vendor_invoice.total_amount * (self.markup_percentage / 100),
                'total': vendor_invoice.total_amount * (1 + self.markup_percentage / 100)
            }
            client_invoice.vendor_services.append(line_item)
            client_invoice.vendor_invoices.append(vendor_invoice.invoice_id)
        
        # Calculate totals
        client_invoice.subtotal = sum(item['cost'] for item in client_invoice.vendor_services)
        client_invoice.markup_amount = sum(item['markup'] for item in client_invoice.vendor_services)
        client_invoice.tax_amount = client_invoice.subtotal * 0.08  # 8% tax
        client_invoice.total_amount = client_invoice.subtotal + client_invoice.markup_amount + client_invoice.tax_amount
        
        # Store client invoice
        self.client_invoices[client_invoice_id] = client_invoice
        
        print(f"💰 Generated client invoice: {client_invoice_id}")
        print(f"   Subtotal: ${client_invoice.subtotal:,.2f}")
        print(f"   Markup ({self.markup_percentage}%): ${client_invoice.markup_amount:,.2f}")
        print(f"   Tax: ${client_invoice.tax_amount:,.2f}")
        print(f"   Total: ${client_invoice.total_amount:,.2f}")
        
        return client_invoice
    
    async def _load_trip_bookings(self, trip_id: str) -> List[BookingRecord]:
        """Load booking records for a trip."""
        # Create sample booking records for demo
        sample_bookings = [
            BookingRecord(
                booking_id=f"BOOK_{trip_id}_GH",
                trip_id=trip_id,
                vendor_id="SIGNATURE_DFW",
                commitment_id=f"COMMIT_{trip_id}_GH",
                services_ordered=[
                    {'type': 'ramp_handling', 'quantity': 1, 'unit_price': 200.0},
                    {'type': 'passenger_services', 'quantity': 6, 'unit_price': 25.0},
                    {'type': 'baggage_handling', 'quantity': 1, 'unit_price': 75.0}
                ],
                booking_date=datetime.utcnow() - timedelta(days=5),
                service_date=datetime.utcnow() - timedelta(days=1),
                airport="KDFW",
                quoted_amount=425.0,
                agreed_amount=425.0
            ),
            BookingRecord(
                booking_id=f"BOOK_{trip_id}_FUEL",
                trip_id=trip_id,
                vendor_id="AVFUEL_DFW",
                commitment_id=f"COMMIT_{trip_id}_FUEL",
                services_ordered=[
                    {'type': 'jet_fuel', 'quantity': 500, 'unit_price': 4.80}
                ],
                booking_date=datetime.utcnow() - timedelta(days=5),
                service_date=datetime.utcnow() - timedelta(days=1),
                airport="KDFW",
                quoted_amount=2400.0,
                agreed_amount=2400.0
            ),
            BookingRecord(
                booking_id=f"BOOK_{trip_id}_CATERING",
                trip_id=trip_id,
                vendor_id="JETSTREAM_CATERING",
                commitment_id=f"COMMIT_{trip_id}_CATERING",
                services_ordered=[
                    {'type': 'executive_catering', 'quantity': 6, 'unit_price': 45.0},
                    {'type': 'beverages', 'quantity': 1, 'unit_price': 120.0}
                ],
                booking_date=datetime.utcnow() - timedelta(days=5),
                service_date=datetime.utcnow() - timedelta(days=1),
                airport="KDFW",
                quoted_amount=390.0,
                agreed_amount=390.0
            )
        ]
        
        # Store booking records
        for booking in sample_bookings:
            self.booking_records[booking.booking_id] = booking
        
        return sample_bookings
    
    async def _check_pending_invoices(self, trip_id: str) -> List[VendorInvoice]:
        """Check for pending vendor invoices for trip."""
        # Return invoices already received for this trip
        return [inv for inv in self.vendor_invoices.values() if inv.trip_id == trip_id]
    
    def get_reconciliation_metrics(self) -> Dict[str, Any]:
        """Get reconciliation system metrics."""
        total_invoice_amount = sum(inv.total_amount for inv in self.vendor_invoices.values())
        approved_invoices = len([inv for inv in self.vendor_invoices.values() if inv.status == InvoiceStatus.APPROVED])
        pending_invoices = len([inv for inv in self.vendor_invoices.values() if inv.status in [InvoiceStatus.RECEIVED, InvoiceStatus.VARIANCE_FLAGGED]])
        
        return {
            'invoices_processed': self.invoices_processed,
            'total_invoice_amount': total_invoice_amount,
            'approved_invoices': approved_invoices,
            'pending_invoices': pending_invoices,
            'variances_identified': self.variances_identified,
            'total_variance_amount': self.total_variance_amount,
            'client_invoices_generated': len(self.client_invoices),
            'average_processing_time_hours': 2.5  # Simulated
        }


def create_sample_reconciliation_scenarios() -> List[Dict[str, Any]]:
    """Create sample reconciliation scenarios."""
    return [
        {
            'scenario': 'perfect_match',
            'description': 'Vendor invoice matches booking exactly',
            'invoice_amount': 2400.0,
            'booking_amount': 2400.0,
            'expected_variances': 0,
            'auto_approved': True
        },
        {
            'scenario': 'price_variance',
            'description': 'Vendor invoice has price difference',
            'invoice_amount': 2475.0,
            'booking_amount': 2400.0,
            'variance_amount': 75.0,
            'expected_variances': 1,
            'requires_approval': True
        },
        {
            'scenario': 'unauthorized_charge',
            'description': 'Invoice for services not booked',
            'invoice_amount': 350.0,
            'booking_amount': 0.0,
            'variance_type': 'unauthorized_charge',
            'expected_variances': 1,
            'requires_approval': True
        },
        {
            'scenario': 'missing_service',
            'description': 'Booked service not provided',
            'services_booked': ['ground_handling', 'fuel'],
            'services_invoiced': ['ground_handling'],
            'expected_variances': 1,
            'variance_type': 'service_not_provided'
        }
    ]
