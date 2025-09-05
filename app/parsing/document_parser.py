"""
Document parsing system for extracting structured data from PDFs and documents.
Handles itineraries, confirmations, invoices, and other aviation documents.
"""
import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import json


class DocumentType(Enum):
    """Types of documents that can be parsed."""
    ITINERARY = "itinerary"
    CONFIRMATION = "confirmation"
    INVOICE = "invoice"
    QUOTE = "quote"
    WEATHER_REPORT = "weather_report"
    NOTAM = "notam"
    CREW_SCHEDULE = "crew_schedule"
    UNKNOWN = "unknown"


@dataclass
class FlightSegment:
    """Parsed flight segment information."""
    departure_airport: Optional[str] = None
    arrival_airport: Optional[str] = None
    departure_date: Optional[str] = None
    departure_time: Optional[str] = None
    arrival_date: Optional[str] = None
    arrival_time: Optional[str] = None
    aircraft_type: Optional[str] = None
    tail_number: Optional[str] = None
    flight_number: Optional[str] = None


@dataclass
class PassengerInfo:
    """Parsed passenger information."""
    name: Optional[str] = None
    count: Optional[int] = None
    special_requests: List[str] = None


@dataclass
class DocumentParseResult:
    """Result of document parsing."""
    document_type: DocumentType
    confidence: float
    flight_segments: List[FlightSegment]
    passengers: Optional[PassengerInfo] = None
    confirmation_number: Optional[str] = None
    total_cost: Optional[float] = None
    currency: Optional[str] = None
    contact_info: Dict[str, str] = None
    special_instructions: List[str] = None
    raw_data: Dict[str, Any] = None
    parsing_notes: List[str] = None


class DocumentParser:
    """Advanced document parsing system."""
    
    def __init__(self):
        self.airport_codes = self._load_airport_codes()
        self.aircraft_types = self._load_aircraft_types()
        
    def parse_document(self, text: str, filename: str = "") -> DocumentParseResult:
        """
        Parse a document and extract structured aviation data.
        
        Args:
            text: Raw text content from document
            filename: Original filename for context
            
        Returns:
            DocumentParseResult with extracted information
        """
        # Determine document type
        doc_type = self._classify_document_type(text, filename)
        
        # Extract flight segments
        flight_segments = self._extract_flight_segments(text)
        
        # Extract passenger information
        passengers = self._extract_passenger_info(text)
        
        # Extract confirmation/reference numbers
        confirmation_number = self._extract_confirmation_number(text)
        
        # Extract cost information
        total_cost, currency = self._extract_cost_info(text)
        
        # Extract contact information
        contact_info = self._extract_contact_info(text)
        
        # Extract special instructions
        special_instructions = self._extract_special_instructions(text)
        
        # Calculate confidence based on extracted data
        confidence = self._calculate_confidence(
            doc_type, flight_segments, passengers, confirmation_number
        )
        
        return DocumentParseResult(
            document_type=doc_type,
            confidence=confidence,
            flight_segments=flight_segments,
            passengers=passengers,
            confirmation_number=confirmation_number,
            total_cost=total_cost,
            currency=currency,
            contact_info=contact_info,
            special_instructions=special_instructions,
            raw_data={'text': text, 'filename': filename},
            parsing_notes=[]
        )
    
    def _classify_document_type(self, text: str, filename: str) -> DocumentType:
        """Classify the document type based on content and filename."""
        text_lower = text.lower()
        filename_lower = filename.lower()
        
        # Check filename first
        if any(word in filename_lower for word in ['itinerary', 'schedule']):
            return DocumentType.ITINERARY
        elif any(word in filename_lower for word in ['confirmation', 'confirm']):
            return DocumentType.CONFIRMATION
        elif any(word in filename_lower for word in ['invoice', 'bill']):
            return DocumentType.INVOICE
        elif any(word in filename_lower for word in ['quote', 'proposal']):
            return DocumentType.QUOTE
        
        # Check content
        if any(phrase in text_lower for phrase in [
            'flight itinerary', 'trip itinerary', 'travel schedule'
        ]):
            return DocumentType.ITINERARY
        elif any(phrase in text_lower for phrase in [
            'booking confirmed', 'reservation confirmed', 'confirmation number'
        ]):
            return DocumentType.CONFIRMATION
        elif any(phrase in text_lower for phrase in [
            'invoice', 'amount due', 'payment terms', 'total amount'
        ]):
            return DocumentType.INVOICE
        elif any(phrase in text_lower for phrase in [
            'quote', 'estimate', 'proposal', 'pricing'
        ]):
            return DocumentType.QUOTE
        elif any(phrase in text_lower for phrase in [
            'weather report', 'metar', 'taf', 'forecast'
        ]):
            return DocumentType.WEATHER_REPORT
        elif any(phrase in text_lower for phrase in [
            'notam', 'notice to airmen', 'airport closure'
        ]):
            return DocumentType.NOTAM
        
        return DocumentType.UNKNOWN
    
    def _extract_flight_segments(self, text: str) -> List[FlightSegment]:
        """Extract flight segment information from text."""
        segments = []
        
        # Look for common flight patterns
        patterns = [
            # Pattern: DFW -> LAX on 03/15/2024 at 2:00 PM
            r'([A-Z]{3,4})\s*[-→>]\s*([A-Z]{3,4})\s+on\s+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\s+at\s+(\d{1,2}:\d{2}\s*[ap]m)',
            
            # Pattern: Depart: DFW 2:00 PM / Arrive: LAX 4:30 PM
            r'depart:?\s*([A-Z]{3,4})\s+(\d{1,2}:\d{2}\s*[ap]m).*?arrive:?\s*([A-Z]{3,4})\s+(\d{1,2}:\d{2}\s*[ap]m)',
            
            # Pattern: Flight from KDFW to KLAX
            r'flight\s+from\s+([A-Z]{3,4})\s+to\s+([A-Z]{3,4})',
            
            # Pattern: KDFW - KLAX (with optional times)
            r'([A-Z]{3,4})\s*[-–]\s*([A-Z]{3,4})(?:\s+(\d{1,2}:\d{2}\s*[ap]m))?'
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                segment = FlightSegment()
                groups = match.groups()
                
                if len(groups) >= 2:
                    segment.departure_airport = groups[0].upper()
                    segment.arrival_airport = groups[1].upper()
                
                if len(groups) >= 3 and groups[2]:
                    if '/' in groups[2] or '-' in groups[2]:
                        segment.departure_date = groups[2]
                    else:
                        segment.departure_time = groups[2]
                
                if len(groups) >= 4 and groups[3]:
                    segment.departure_time = groups[3]
                
                segments.append(segment)
        
        # Extract dates separately if not found in patterns
        if segments:
            dates = self._extract_dates(text)
            times = self._extract_times(text)
            
            for i, segment in enumerate(segments):
                if not segment.departure_date and i < len(dates):
                    segment.departure_date = dates[i]
                if not segment.departure_time and i < len(times):
                    segment.departure_time = times[i]
        
        # Extract aircraft information
        aircraft_info = self._extract_aircraft_info(text)
        for segment in segments:
            if aircraft_info.get('type'):
                segment.aircraft_type = aircraft_info['type']
            if aircraft_info.get('tail'):
                segment.tail_number = aircraft_info['tail']
        
        # Remove duplicates
        unique_segments = []
        for segment in segments:
            if not any(
                s.departure_airport == segment.departure_airport and 
                s.arrival_airport == segment.arrival_airport 
                for s in unique_segments
            ):
                unique_segments.append(segment)
        
        return unique_segments
    
    def _extract_passenger_info(self, text: str) -> Optional[PassengerInfo]:
        """Extract passenger information from text."""
        passenger_info = PassengerInfo()
        
        # Extract passenger count
        pax_patterns = [
            r'(\d+)\s*passengers?',
            r'(\d+)\s*pax',
            r'party\s*of\s*(\d+)',
            r'(\d+)\s*people',
            r'total\s*passengers?:?\s*(\d+)'
        ]
        
        for pattern in pax_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                passenger_info.count = int(match.group(1))
                break
        
        # Extract passenger names (simplified)
        name_patterns = [
            r'passenger:?\s*([A-Z][a-z]+\s+[A-Z][a-z]+)',
            r'traveler:?\s*([A-Z][a-z]+\s+[A-Z][a-z]+)',
            r'mr\.?\s*([A-Z][a-z]+\s+[A-Z][a-z]+)',
            r'ms\.?\s*([A-Z][a-z]+\s+[A-Z][a-z]+)'
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                passenger_info.name = match.group(1)
                break
        
        # Extract special requests
        special_requests = []
        request_patterns = [
            r'special\s+request:?\s*([^\n\r.]+)',
            r'dietary\s+requirements?:?\s*([^\n\r.]+)',
            r'catering:?\s*([^\n\r.]+)',
            r'wheelchair\s+assistance',
            r'kosher\s+meal',
            r'vegetarian\s+meal',
            r'ground\s+transport'
        ]
        
        for pattern in request_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            special_requests.extend(matches)
        
        if special_requests:
            passenger_info.special_requests = special_requests
        
        # Return None if no passenger info found
        if not any([passenger_info.count, passenger_info.name, passenger_info.special_requests]):
            return None
        
        return passenger_info
    
    def _extract_confirmation_number(self, text: str) -> Optional[str]:
        """Extract confirmation or reference numbers."""
        patterns = [
            r'confirmation\s*#?:?\s*([A-Z0-9]{4,})',
            r'reference\s*#?:?\s*([A-Z0-9]{4,})',
            r'booking\s*#?:?\s*([A-Z0-9]{4,})',
            r'reservation\s*#?:?\s*([A-Z0-9]{4,})',
            r'trip\s*#?:?\s*([A-Z0-9]{4,})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None
    
    def _extract_cost_info(self, text: str) -> Tuple[Optional[float], Optional[str]]:
        """Extract cost and currency information."""
        # Currency patterns
        currency_patterns = [
            r'\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',  # $12,500.00
            r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*USD',  # 12500 USD
            r'total:?\s*\$?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',  # Total: $12500
            r'amount:?\s*\$?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)'  # Amount: 12500
        ]
        
        for pattern in currency_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amount_str = match.group(1).replace(',', '')
                try:
                    amount = float(amount_str)
                    currency = 'USD'  # Default to USD
                    return amount, currency
                except ValueError:
                    continue
        
        return None, None
    
    def _extract_contact_info(self, text: str) -> Dict[str, str]:
        """Extract contact information."""
        contact_info = {}
        
        # Email addresses
        email_pattern = r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
        emails = re.findall(email_pattern, text)
        if emails:
            contact_info['email'] = emails[0]  # Take first email
        
        # Phone numbers
        phone_pattern = r'(\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})'
        phones = re.findall(phone_pattern, text)
        if phones:
            contact_info['phone'] = phones[0]  # Take first phone
        
        # Contact person
        contact_patterns = [
            r'contact:?\s*([A-Z][a-z]+\s+[A-Z][a-z]+)',
            r'coordinator:?\s*([A-Z][a-z]+\s+[A-Z][a-z]+)',
            r'agent:?\s*([A-Z][a-z]+\s+[A-Z][a-z]+)'
        ]
        
        for pattern in contact_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                contact_info['contact_person'] = match.group(1)
                break
        
        return contact_info
    
    def _extract_special_instructions(self, text: str) -> List[str]:
        """Extract special instructions and notes."""
        instructions = []
        
        instruction_patterns = [
            r'special\s+instructions?:?\s*([^\n\r.]+)',
            r'notes?:?\s*([^\n\r.]+)',
            r'important:?\s*([^\n\r.]+)',
            r'please\s+note:?\s*([^\n\r.]+)'
        ]
        
        for pattern in instruction_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            instructions.extend(matches)
        
        return instructions
    
    def _extract_dates(self, text: str) -> List[str]:
        """Extract dates from text."""
        date_patterns = [
            r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',
            r'\d{4}-\d{2}-\d{2}',
            r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}[,\s]+\d{4}',
            r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{1,2}[,\s]+\d{4}'
        ]
        
        dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            dates.extend(matches)
        
        return list(set(dates))
    
    def _extract_times(self, text: str) -> List[str]:
        """Extract times from text."""
        time_pattern = r'\d{1,2}:\d{2}(?:\s*[ap]m)?'
        times = re.findall(time_pattern, text, re.IGNORECASE)
        return list(set(times))
    
    def _extract_aircraft_info(self, text: str) -> Dict[str, str]:
        """Extract aircraft type and tail number."""
        info = {}
        
        # Aircraft types
        aircraft_pattern = r'\b(C\d{2,3}[A-Z]*|G\d{3,4}|F\d{2,3}[A-Z]*|LR\d{2}|CL\d{2,3}|BE\d{2}|TBM\d{3}|PC\d{2})\b'
        aircraft_match = re.search(aircraft_pattern, text, re.IGNORECASE)
        if aircraft_match:
            info['type'] = aircraft_match.group(1).upper()
        
        # Tail numbers
        tail_pattern = r'\b(N\d{1,5}[A-Z]{0,2})\b'
        tail_match = re.search(tail_pattern, text)
        if tail_match:
            info['tail'] = tail_match.group(1)
        
        return info
    
    def _calculate_confidence(
        self,
        doc_type: DocumentType,
        flight_segments: List[FlightSegment],
        passengers: Optional[PassengerInfo],
        confirmation_number: Optional[str]
    ) -> float:
        """Calculate confidence score for parsing results."""
        score = 0.0
        
        # Base score for document type classification
        if doc_type != DocumentType.UNKNOWN:
            score += 0.2
        
        # Score for flight segments
        if flight_segments:
            score += 0.4
            for segment in flight_segments:
                if segment.departure_airport and segment.arrival_airport:
                    score += 0.1
                if segment.departure_date or segment.departure_time:
                    score += 0.1
        
        # Score for passenger info
        if passengers:
            score += 0.1
            if passengers.count:
                score += 0.1
        
        # Score for confirmation number
        if confirmation_number:
            score += 0.1
        
        return min(score, 1.0)
    
    def _load_airport_codes(self) -> List[str]:
        """Load common airport codes."""
        return [
            'KDFW', 'KLAX', 'KJFK', 'KORD', 'KATL', 'KBOS', 'KIAH', 'KDEN',
            'KPHX', 'KLAS', 'KMIA', 'KSEA', 'KMSN', 'KBWI', 'KDCA', 'KIAD',
            'KTEB', 'KPDK', 'KASE', 'KSMX', 'EGLL', 'LFPG', 'EDDF'
        ]
    
    def _load_aircraft_types(self) -> List[str]:
        """Load common aircraft types."""
        return [
            'C560', 'C680', 'G550', 'G650', 'F7X', 'F900', 'LR60', 'LR75',
            'C25B', 'C56X', 'PC12', 'TBM9', 'King350', 'BE20'
        ]


def create_sample_documents() -> List[Dict[str, str]]:
    """Create sample documents for testing parsing."""
    return [
        {
            'filename': 'itinerary_march15.pdf',
            'content': '''
            FLIGHT ITINERARY
            
            Trip: Business Travel to Los Angeles
            Confirmation Number: ABC123456
            
            Flight Details:
            Departure: KDFW (Dallas/Fort Worth) - March 15, 2024 at 2:00 PM
            Arrival: KLAX (Los Angeles) - March 15, 2024 at 4:30 PM (local time)
            
            Aircraft: Citation Excel (C560)
            Tail Number: N123AB
            
            Passengers: 4
            Primary Passenger: John Smith
            
            Special Requests:
            - Kosher catering for 2 passengers
            - Ground transportation to Beverly Hills Hotel
            
            Contact: Sarah Johnson, Trip Coordinator
            Phone: (214) 555-0123
            Email: sarah.johnson@itps.com
            
            Total Cost: $12,500.00 USD
            '''
        },
        {
            'filename': 'confirmation_email.txt',
            'content': '''
            Subject: Booking Confirmed - Flight ITPS789
            
            Your charter flight has been confirmed!
            
            Confirmation Number: XYZ789012
            
            Flight: KJFK to KBOS
            Date: March 20, 2024
            Departure: 10:00 AM
            Arrival: 11:15 AM
            
            Aircraft: Gulfstream G550
            Passengers: 8
            
            Please arrive at Signature Flight Support 30 minutes before departure.
            
            Contact for any changes: ops@itps.com or (555) 123-4567
            '''
        },
        {
            'filename': 'trip_change_request.txt',
            'content': '''
            URGENT: Trip Change Request
            
            Reference: ABC123456
            
            Please change our departure time from 2:00 PM to 3:30 PM on March 15th.
            Client meeting is running late.
            
            New Schedule:
            KDFW -> KLAX
            Departure: March 15, 2024 at 3:30 PM
            
            All other details remain the same.
            4 passengers, Citation Excel.
            
            Please confirm ASAP.
            
            Thanks,
            Client Services Team
            '''
        },
        {
            'filename': 'cancellation_notice.txt',
            'content': '''
            Trip Cancellation Notice
            
            Booking Reference: XYZ789012
            Flight: KJFK to KBOS on March 20, 2024
            
            Due to unforeseen circumstances, we need to cancel this trip.
            The client meeting has been postponed indefinitely.
            
            Please process the cancellation and advise on any fees.
            
            Aircraft: Gulfstream G550
            Original departure: 10:00 AM
            
            Contact: operations@client-company.com
            '''
        },
        {
            'filename': 'vendor_eta_update.txt',
            'content': '''
            ETA Update - Flight N456CD
            
            Aircraft N456CD is experiencing a 45-minute delay due to weather at departure airport.
            
            Original ETD: 1:00 PM
            Revised ETD: 1:45 PM
            
            Original ETA: 4:30 PM
            Revised ETA: 5:15 PM
            
            Passengers have been notified.
            Ground transportation has been adjusted.
            
            Please advise if you need any assistance.
            
            Best regards,
            Signature Flight Support
            ops@signature.aero
            '''
        }
    ]
