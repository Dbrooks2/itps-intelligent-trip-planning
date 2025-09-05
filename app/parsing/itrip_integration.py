"""
iTrip® integration layer for automated trip updates.
Converts parsed email/PDF data into structured trip updates.
"""
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import json
from app.parsing.classifiers import MessageType, ClassificationResult
from app.parsing.document_parser import DocumentParseResult, FlightSegment


class iTripAction(Enum):
    """Available iTrip® actions."""
    CREATE_TRIP = "create_trip"
    UPDATE_TRIP = "update_trip"
    CANCEL_TRIP = "cancel_trip"
    ADD_SEGMENT = "add_segment"
    MODIFY_SEGMENT = "modify_segment"
    UPDATE_PASSENGERS = "update_passengers"
    ADD_SPECIAL_REQUEST = "add_special_request"
    UPDATE_STATUS = "update_status"
    LINK_CONFIRMATION = "link_confirmation"
    UPDATE_COSTS = "update_costs"
    ASSIGN_CREW = "assign_crew"
    NOTIFY_STAKEHOLDERS = "notify_stakeholders"


class TripStatus(Enum):
    """Trip status in iTrip® system."""
    QUOTE_REQUESTED = "quote_requested"
    QUOTED = "quoted"
    BOOKED = "booked"
    CONFIRMED = "confirmed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ON_HOLD = "on_hold"


@dataclass
class iTripUpdate:
    """Structured update for iTrip® system."""
    action: iTripAction
    trip_id: Optional[str] = None
    data: Dict[str, Any] = None
    priority: str = "normal"
    requires_approval: bool = False
    confidence: float = 0.0
    source_message_id: str = ""
    processing_notes: List[str] = None


@dataclass
class TripData:
    """Structured trip data for iTrip®."""
    trip_id: Optional[str] = None
    client_name: Optional[str] = None
    trip_name: Optional[str] = None
    status: Optional[TripStatus] = None
    total_cost: Optional[float] = None
    currency: Optional[str] = None
    confirmation_number: Optional[str] = None
    special_requests: List[str] = None
    segments: List[Dict[str, Any]] = None
    passengers: Dict[str, Any] = None
    contacts: Dict[str, Any] = None
    created_at: datetime = None
    updated_at: datetime = None


class iTripIntegrator:
    """Integration system for iTrip® updates."""
    
    def __init__(self):
        self.trip_database = {}  # Simulated trip database
        self.update_log = []
        
    def process_classification(
        self,
        classification: ClassificationResult,
        document_result: Optional[DocumentParseResult] = None,
        message_id: str = ""
    ) -> List[iTripUpdate]:
        """
        Process classification result and generate iTrip® updates.
        
        Args:
            classification: Message classification result
            document_result: Optional document parsing result
            message_id: Source message identifier
            
        Returns:
            List of iTripUpdate objects
        """
        updates = []
        
        if classification.message_type == MessageType.NEW_TRIP:
            updates.extend(self._handle_new_trip(classification, document_result, message_id))
        
        elif classification.message_type == MessageType.TRIP_CHANGE:
            updates.extend(self._handle_trip_change(classification, document_result, message_id))
        
        elif classification.message_type == MessageType.TRIP_CANCEL:
            updates.extend(self._handle_trip_cancel(classification, document_result, message_id))
        
        elif classification.message_type == MessageType.CONFIRMATION:
            updates.extend(self._handle_confirmation(classification, document_result, message_id))
        
        elif classification.message_type == MessageType.VENDOR_ETA:
            updates.extend(self._handle_vendor_eta(classification, document_result, message_id))
        
        elif classification.message_type == MessageType.CLIENT_REQUEST:
            updates.extend(self._handle_client_request(classification, document_result, message_id))
        
        # Log updates
        for update in updates:
            self.update_log.append({
                'timestamp': datetime.utcnow(),
                'message_id': message_id,
                'action': update.action.value,
                'confidence': update.confidence
            })
        
        return updates
    
    def _handle_new_trip(
        self,
        classification: ClassificationResult,
        document_result: Optional[DocumentParseResult],
        message_id: str
    ) -> List[iTripUpdate]:
        """Handle new trip request."""
        updates = []
        
        # Extract trip data
        trip_data = self._extract_trip_data(classification, document_result)
        
        # Create main trip update
        create_update = iTripUpdate(
            action=iTripAction.CREATE_TRIP,
            data=trip_data.__dict__,
            priority="high" if classification.priority.value in ["urgent", "high"] else "normal",
            confidence=classification.confidence,
            source_message_id=message_id,
            processing_notes=["Auto-generated from email/document parsing"]
        )
        updates.append(create_update)
        
        # Add segments if available
        if document_result and document_result.flight_segments:
            for segment in document_result.flight_segments:
                segment_update = iTripUpdate(
                    action=iTripAction.ADD_SEGMENT,
                    data=self._convert_flight_segment(segment),
                    confidence=document_result.confidence,
                    source_message_id=message_id
                )
                updates.append(segment_update)
        
        # Add passenger information
        if document_result and document_result.passengers:
            passenger_update = iTripUpdate(
                action=iTripAction.UPDATE_PASSENGERS,
                data={
                    'passenger_count': document_result.passengers.count,
                    'primary_passenger': document_result.passengers.name,
                    'special_requests': document_result.passengers.special_requests or []
                },
                confidence=document_result.confidence,
                source_message_id=message_id
            )
            updates.append(passenger_update)
        
        return updates
    
    def _handle_trip_change(
        self,
        classification: ClassificationResult,
        document_result: Optional[DocumentParseResult],
        message_id: str
    ) -> List[iTripUpdate]:
        """Handle trip change request."""
        updates = []
        
        # Find existing trip
        trip_id = self._find_trip_id(classification.extracted_data)
        
        if not trip_id:
            # If no trip found, create note for manual review
            updates.append(iTripUpdate(
                action=iTripAction.UPDATE_STATUS,
                data={'status': 'requires_manual_review', 'reason': 'trip_id_not_found'},
                confidence=0.5,
                source_message_id=message_id,
                requires_approval=True
            ))
            return updates
        
        # Create update for existing trip
        change_data = {}
        
        # Extract schedule changes
        if classification.extracted_data:
            if 'dates' in classification.extracted_data:
                change_data['new_dates'] = classification.extracted_data['dates']
            if 'times' in classification.extracted_data:
                change_data['new_times'] = classification.extracted_data['times']
            if 'airports' in classification.extracted_data:
                change_data['new_airports'] = classification.extracted_data['airports']
        
        # Extract changes from document
        if document_result and document_result.flight_segments:
            change_data['new_segments'] = [
                self._convert_flight_segment(seg) for seg in document_result.flight_segments
            ]
        
        update = iTripUpdate(
            action=iTripAction.UPDATE_TRIP,
            trip_id=trip_id,
            data=change_data,
            priority="high",
            confidence=classification.confidence,
            source_message_id=message_id,
            requires_approval=True,  # Changes typically need approval
            processing_notes=["Schedule change detected"]
        )
        updates.append(update)
        
        return updates
    
    def _handle_trip_cancel(
        self,
        classification: ClassificationResult,
        document_result: Optional[DocumentParseResult],
        message_id: str
    ) -> List[iTripUpdate]:
        """Handle trip cancellation."""
        updates = []
        
        # Find existing trip
        trip_id = self._find_trip_id(classification.extracted_data)
        
        if not trip_id:
            updates.append(iTripUpdate(
                action=iTripAction.UPDATE_STATUS,
                data={'status': 'cancellation_needs_review', 'reason': 'trip_id_not_found'},
                confidence=0.5,
                source_message_id=message_id,
                requires_approval=True
            ))
            return updates
        
        # Create cancellation update
        cancel_update = iTripUpdate(
            action=iTripAction.CANCEL_TRIP,
            trip_id=trip_id,
            data={
                'cancellation_reason': 'client_request',
                'cancelled_at': datetime.utcnow().isoformat(),
                'process_fees': True
            },
            priority="high",
            confidence=classification.confidence,
            source_message_id=message_id,
            requires_approval=True,
            processing_notes=["Auto-detected cancellation request"]
        )
        updates.append(cancel_update)
        
        # Notify stakeholders
        notify_update = iTripUpdate(
            action=iTripAction.NOTIFY_STAKEHOLDERS,
            trip_id=trip_id,
            data={
                'notification_type': 'cancellation',
                'recipients': ['operations', 'crew_scheduling', 'accounting']
            },
            confidence=1.0,
            source_message_id=message_id
        )
        updates.append(notify_update)
        
        return updates
    
    def _handle_confirmation(
        self,
        classification: ClassificationResult,
        document_result: Optional[DocumentParseResult],
        message_id: str
    ) -> List[iTripUpdate]:
        """Handle confirmation message."""
        updates = []
        
        # Extract confirmation number
        conf_number = None
        if document_result and document_result.confirmation_number:
            conf_number = document_result.confirmation_number
        elif classification.extracted_data and 'confirmation_number' in classification.extracted_data:
            conf_number = classification.extracted_data['confirmation_number']
        
        if conf_number:
            # Find trip by confirmation number or create link
            trip_id = self._find_trip_by_confirmation(conf_number)
            
            update = iTripUpdate(
                action=iTripAction.LINK_CONFIRMATION,
                trip_id=trip_id,
                data={
                    'confirmation_number': conf_number,
                    'confirmed_at': datetime.utcnow().isoformat(),
                    'status': TripStatus.CONFIRMED.value
                },
                confidence=classification.confidence,
                source_message_id=message_id
            )
            updates.append(update)
        
        return updates
    
    def _handle_vendor_eta(
        self,
        classification: ClassificationResult,
        document_result: Optional[DocumentParseResult],
        message_id: str
    ) -> List[iTripUpdate]:
        """Handle vendor ETA update."""
        updates = []
        
        # Extract flight information
        eta_data = {}
        
        if classification.extracted_data:
            if 'times' in classification.extracted_data:
                eta_data['updated_times'] = classification.extracted_data['times']
            if 'tail_numbers' in classification.extracted_data:
                eta_data['aircraft_tail'] = classification.extracted_data['tail_numbers'][0]
        
        # Find trip by tail number or other identifier
        trip_id = self._find_trip_by_aircraft(eta_data.get('aircraft_tail'))
        
        if trip_id:
            update = iTripUpdate(
                action=iTripAction.UPDATE_STATUS,
                trip_id=trip_id,
                data={
                    'status_update': 'eta_changed',
                    'eta_data': eta_data,
                    'updated_at': datetime.utcnow().isoformat()
                },
                priority="high",
                confidence=classification.confidence,
                source_message_id=message_id
            )
            updates.append(update)
            
            # Notify passengers
            notify_update = iTripUpdate(
                action=iTripAction.NOTIFY_STAKEHOLDERS,
                trip_id=trip_id,
                data={
                    'notification_type': 'eta_update',
                    'recipients': ['passengers', 'ground_transport']
                },
                confidence=1.0,
                source_message_id=message_id
            )
            updates.append(notify_update)
        
        return updates
    
    def _handle_client_request(
        self,
        classification: ClassificationResult,
        document_result: Optional[DocumentParseResult],
        message_id: str
    ) -> List[iTripUpdate]:
        """Handle client special request."""
        updates = []
        
        # Extract special requests
        requests = []
        if document_result and document_result.special_instructions:
            requests.extend(document_result.special_instructions)
        if document_result and document_result.passengers and document_result.passengers.special_requests:
            requests.extend(document_result.passengers.special_requests)
        
        if requests:
            # Try to find associated trip
            trip_id = self._find_trip_id(classification.extracted_data)
            
            update = iTripUpdate(
                action=iTripAction.ADD_SPECIAL_REQUEST,
                trip_id=trip_id,
                data={
                    'requests': requests,
                    'request_type': 'client_special_request',
                    'added_at': datetime.utcnow().isoformat()
                },
                confidence=classification.confidence,
                source_message_id=message_id
            )
            updates.append(update)
        
        return updates
    
    def _extract_trip_data(
        self,
        classification: ClassificationResult,
        document_result: Optional[DocumentParseResult]
    ) -> TripData:
        """Extract structured trip data."""
        trip_data = TripData()
        
        # Basic trip information
        trip_data.status = TripStatus.QUOTE_REQUESTED
        trip_data.created_at = datetime.utcnow()
        
        # From classification
        if classification.extracted_data:
            if 'confirmation_number' in classification.extracted_data:
                trip_data.confirmation_number = classification.extracted_data['confirmation_number']
        
        # From document parsing
        if document_result:
            if document_result.confirmation_number:
                trip_data.confirmation_number = document_result.confirmation_number
            
            if document_result.total_cost:
                trip_data.total_cost = document_result.total_cost
                trip_data.currency = document_result.currency or 'USD'
            
            if document_result.special_instructions:
                trip_data.special_requests = document_result.special_instructions
            
            if document_result.contact_info:
                trip_data.contacts = document_result.contact_info
            
            if document_result.passengers:
                trip_data.passengers = {
                    'count': document_result.passengers.count,
                    'primary_name': document_result.passengers.name,
                    'special_requests': document_result.passengers.special_requests or []
                }
        
        return trip_data
    
    def _convert_flight_segment(self, segment: FlightSegment) -> Dict[str, Any]:
        """Convert FlightSegment to iTrip® format."""
        return {
            'departure_airport': segment.departure_airport,
            'arrival_airport': segment.arrival_airport,
            'departure_date': segment.departure_date,
            'departure_time': segment.departure_time,
            'arrival_date': segment.arrival_date,
            'arrival_time': segment.arrival_time,
            'aircraft_type': segment.aircraft_type,
            'tail_number': segment.tail_number,
            'flight_number': segment.flight_number
        }
    
    def _find_trip_id(self, extracted_data: Optional[Dict[str, Any]]) -> Optional[str]:
        """Find trip ID from extracted data."""
        if not extracted_data:
            return None
        
        # Look for confirmation number
        if 'confirmation_number' in extracted_data:
            return self._find_trip_by_confirmation(extracted_data['confirmation_number'])
        
        # Look for other identifiers
        # In production, this would query the actual iTrip® database
        return None
    
    def _find_trip_by_confirmation(self, confirmation_number: str) -> Optional[str]:
        """Find trip by confirmation number."""
        # Simulated database lookup
        # In production, this would query iTrip® database
        return f"TRIP_{confirmation_number}"
    
    def _find_trip_by_aircraft(self, tail_number: Optional[str]) -> Optional[str]:
        """Find trip by aircraft tail number."""
        if not tail_number:
            return None
        
        # Simulated lookup
        # In production, this would query active trips with this aircraft
        return f"TRIP_TAIL_{tail_number.replace('N', '')}"
    
    def get_integration_stats(self) -> Dict[str, Any]:
        """Get integration statistics."""
        total_updates = len(self.update_log)
        
        if total_updates == 0:
            return {'total_updates': 0, 'avg_confidence': 0.0, 'action_breakdown': {}}
        
        # Calculate statistics
        avg_confidence = sum(log['confidence'] for log in self.update_log) / total_updates
        
        action_breakdown = {}
        for log in self.update_log:
            action = log['action']
            action_breakdown[action] = action_breakdown.get(action, 0) + 1
        
        recent_updates = [
            log for log in self.update_log 
            if log['timestamp'] > datetime.utcnow() - timedelta(hours=24)
        ]
        
        return {
            'total_updates': total_updates,
            'avg_confidence': round(avg_confidence, 2),
            'action_breakdown': action_breakdown,
            'recent_24h': len(recent_updates),
            'last_update': max(log['timestamp'] for log in self.update_log) if self.update_log else None
        }
    
    def simulate_itrip_response(self, update: iTripUpdate) -> Dict[str, Any]:
        """Simulate iTrip® system response to an update."""
        # This simulates what a real iTrip® API response would look like
        response = {
            'success': True,
            'update_id': f"UPD_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            'action_performed': update.action.value,
            'trip_id': update.trip_id or f"TRIP_{datetime.utcnow().strftime('%Y%m%d')}001",
            'timestamp': datetime.utcnow().isoformat(),
            'confidence_score': update.confidence,
            'requires_approval': update.requires_approval
        }
        
        # Add action-specific responses
        if update.action == iTripAction.CREATE_TRIP:
            response['trip_created'] = True
            response['quote_generated'] = True
            
        elif update.action == iTripAction.UPDATE_TRIP:
            response['changes_applied'] = True
            response['notifications_sent'] = True
            
        elif update.action == iTripAction.CANCEL_TRIP:
            response['trip_cancelled'] = True
            response['crew_released'] = True
            response['vendors_notified'] = True
        
        return response


def create_sample_integration_scenarios() -> List[Dict[str, Any]]:
    """Create sample integration scenarios for testing."""
    return [
        {
            'scenario': 'new_trip_with_full_data',
            'message_type': MessageType.NEW_TRIP,
            'extracted_data': {
                'airports': ['KDFW', 'KLAX'],
                'dates': ['2024-03-15'],
                'times': ['2:00 PM', '4:30 PM'],
                'passenger_count': 4
            },
            'expected_actions': [
                iTripAction.CREATE_TRIP,
                iTripAction.ADD_SEGMENT,
                iTripAction.UPDATE_PASSENGERS
            ]
        },
        {
            'scenario': 'trip_change_with_confirmation',
            'message_type': MessageType.TRIP_CHANGE,
            'extracted_data': {
                'confirmation_number': 'ABC123456',
                'times': ['3:30 PM']
            },
            'expected_actions': [
                iTripAction.UPDATE_TRIP,
                iTripAction.NOTIFY_STAKEHOLDERS
            ]
        },
        {
            'scenario': 'vendor_eta_update',
            'message_type': MessageType.VENDOR_ETA,
            'extracted_data': {
                'tail_numbers': ['N123AB'],
                'times': ['5:15 PM']
            },
            'expected_actions': [
                iTripAction.UPDATE_STATUS,
                iTripAction.NOTIFY_STAKEHOLDERS
            ]
        }
    ]
