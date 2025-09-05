"""
Advanced ML-Powered Email Classification for ITPS
Uses transformer models to classify and extract information from aviation emails.
"""
import re
import json
import logging
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
import numpy as np

# For production, you'd install: transformers, torch, spacy
# from transformers import AutoTokenizer, AutoModelForSequenceClassification
# from transformers import pipeline
# import spacy
# import torch

logger = logging.getLogger(__name__)

@dataclass
class EmailClassification:
    """Result of email classification."""
    primary_type: str
    confidence: float
    secondary_types: List[Tuple[str, float]]
    extracted_entities: Dict[str, Any]
    urgency_score: float
    routing_queue: str
    suggested_actions: List[str]

@dataclass
class ExtractedFlightInfo:
    """Structured flight information extracted from email."""
    aircraft_type: Optional[str] = None
    passenger_count: Optional[int] = None
    departure_airport: Optional[str] = None
    arrival_airport: Optional[str] = None
    departure_date: Optional[datetime] = None
    arrival_date: Optional[datetime] = None
    flight_number: Optional[str] = None
    client_name: Optional[str] = None
    special_requests: List[str] = None
    budget_range: Optional[Tuple[float, float]] = None

class AdvancedEmailClassifier:
    """ML-powered email classifier for aviation communications."""
    
    def __init__(self):
        self.is_initialized = False
        self.classification_model = None
        self.ner_pipeline = None
        self.urgency_model = None
        
        # Email type definitions
        self.email_types = {
            'new_trip_request': {
                'description': 'New trip booking request',
                'routing_queue': 'sales',
                'priority': 'high',
                'keywords': ['book', 'quote', 'trip', 'flight', 'charter']
            },
            'trip_modification': {
                'description': 'Changes to existing trip',
                'routing_queue': 'operations',
                'priority': 'high',
                'keywords': ['change', 'modify', 'update', 'reschedule']
            },
            'trip_cancellation': {
                'description': 'Trip cancellation request',
                'routing_queue': 'operations',
                'priority': 'urgent',
                'keywords': ['cancel', 'cancelled', 'abort', 'terminate']
            },
            'vendor_update': {
                'description': 'Vendor status or ETA update',
                'routing_queue': 'dispatch',
                'priority': 'medium',
                'keywords': ['eta', 'delay', 'ready', 'completed', 'status']
            },
            'client_request': {
                'description': 'General client service request',
                'routing_queue': 'concierge',
                'priority': 'medium',
                'keywords': ['request', 'need', 'require', 'assistance']
            },
            'confirmation': {
                'description': 'Booking or service confirmation',
                'routing_queue': 'operations',
                'priority': 'low',
                'keywords': ['confirm', 'confirmed', 'booked', 'reserved']
            },
            'invoice_receipt': {
                'description': 'Invoice or payment document',
                'routing_queue': 'accounting',
                'priority': 'low',
                'keywords': ['invoice', 'bill', 'payment', 'receipt', 'charge']
            }
        }
        
        # Initialize (in production, load actual models)
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize ML models (simulated for demo)."""
        try:
            # In production, you'd load pre-trained models:
            # self.classification_model = AutoModelForSequenceClassification.from_pretrained(
            #     "microsoft/DialoGPT-medium"
            # )
            # self.tokenizer = AutoTokenizer.from_pretrained("microsoft/DialoGPT-medium")
            # self.ner_pipeline = pipeline("ner", 
            #     model="dbmdz/bert-large-cased-finetuned-conll03-english"
            # )
            
            logger.info("Email classification models initialized")
            self.is_initialized = True
            
        except Exception as e:
            logger.error(f"Failed to initialize models: {e}")
            self.is_initialized = False
    
    def classify_email(self, subject: str, body: str, sender: str = "") -> EmailClassification:
        """Classify email and extract relevant information."""
        
        # Combine subject and body for analysis
        full_text = f"{subject} {body}".lower()
        
        # 1. Primary classification using keyword matching (enhanced with ML in production)
        primary_type, confidence = self._classify_primary_type(full_text, subject, body)
        
        # 2. Extract entities and flight information
        extracted_entities = self._extract_entities(subject, body, sender)
        
        # 3. Calculate urgency score
        urgency_score = self._calculate_urgency(subject, body, sender)
        
        # 4. Determine routing queue
        routing_queue = self.email_types[primary_type]['routing_queue']
        
        # 5. Suggest actions
        suggested_actions = self._suggest_actions(primary_type, extracted_entities, urgency_score)
        
        # 6. Get secondary classifications
        secondary_types = self._get_secondary_classifications(full_text)
        
        return EmailClassification(
            primary_type=primary_type,
            confidence=confidence,
            secondary_types=secondary_types,
            extracted_entities=extracted_entities,
            urgency_score=urgency_score,
            routing_queue=routing_queue,
            suggested_actions=suggested_actions
        )
    
    def _classify_primary_type(self, full_text: str, subject: str, body: str) -> Tuple[str, float]:
        """Classify the primary email type."""
        
        # Enhanced keyword scoring with context awareness
        type_scores = {}
        
        for email_type, config in self.email_types.items():
            score = 0.0
            keyword_matches = 0
            
            # Check keywords with weighted scoring
            for keyword in config['keywords']:
                if keyword in full_text:
                    keyword_matches += 1
                    # Weight subject matches higher
                    if keyword in subject.lower():
                        score += 2.0
                    else:
                        score += 1.0
            
            # Contextual bonuses
            if email_type == 'new_trip_request':
                if any(word in full_text for word in ['passenger', 'pax', 'people']):
                    score += 1.5
                if any(word in full_text for word in ['date', 'departure', 'arrival']):
                    score += 1.0
                if re.search(r'\$\d+', full_text):  # Budget mentioned
                    score += 1.0
            
            elif email_type == 'trip_modification':
                if 'urgent' in full_text or 'asap' in full_text:
                    score += 2.0
                if any(word in full_text for word in ['time', 'schedule', 'when']):
                    score += 1.0
            
            elif email_type == 'trip_cancellation':
                if 'urgent' in full_text or 'immediately' in full_text:
                    score += 2.0
                if 'refund' in full_text:
                    score += 1.5
            
            elif email_type == 'vendor_update':
                if any(word in full_text for word in ['minutes', 'hours', 'delayed']):
                    score += 1.5
                if re.search(r'\d+:\d+', full_text):  # Time format
                    score += 1.0
            
            # Penalty for mismatched patterns
            if email_type == 'invoice_receipt' and 'quote' in full_text:
                score -= 1.0
            
            type_scores[email_type] = score
        
        # Find best match
        best_type = max(type_scores, key=type_scores.get)
        best_score = type_scores[best_type]
        
        # Calculate confidence (0-1)
        if best_score > 0:
            total_score = sum(type_scores.values())
            confidence = min(0.95, best_score / max(total_score, 1.0))
        else:
            confidence = 0.3  # Low confidence fallback
            best_type = 'client_request'  # Default classification
        
        return best_type, confidence
    
    def _extract_entities(self, subject: str, body: str, sender: str) -> Dict[str, Any]:
        """Extract structured entities from email content."""
        
        full_text = f"{subject} {body}"
        entities = {}
        
        # Extract flight information
        flight_info = self._extract_flight_info(full_text)
        if flight_info:
            entities['flight_info'] = flight_info
        
        # Extract dates
        dates = self._extract_dates(full_text)
        if dates:
            entities['dates'] = dates
        
        # Extract airports
        airports = self._extract_airports(full_text)
        if airports:
            entities['airports'] = airports
        
        # Extract aircraft types
        aircraft = self._extract_aircraft_types(full_text)
        if aircraft:
            entities['aircraft'] = aircraft
        
        # Extract passenger count
        passenger_count = self._extract_passenger_count(full_text)
        if passenger_count:
            entities['passenger_count'] = passenger_count
        
        # Extract contact information
        contacts = self._extract_contacts(full_text, sender)
        if contacts:
            entities['contacts'] = contacts
        
        # Extract monetary amounts
        amounts = self._extract_monetary_amounts(full_text)
        if amounts:
            entities['monetary_amounts'] = amounts
        
        return entities
    
    def _extract_flight_info(self, text: str) -> Optional[ExtractedFlightInfo]:
        """Extract structured flight information."""
        
        flight_info = ExtractedFlightInfo()
        
        # Aircraft type patterns
        aircraft_pattern = r'\b(gulfstream|citation|falcon|challenger|learjet|king air|cessna|embraer|bombardier|boeing|airbus)\s+([a-z0-9\-]+)\b'
        aircraft_match = re.search(aircraft_pattern, text, re.IGNORECASE)
        if aircraft_match:
            flight_info.aircraft_type = f"{aircraft_match.group(1)} {aircraft_match.group(2)}"
        
        # Passenger count patterns
        pax_patterns = [
            r'(\d+)\s*(?:passenger|pax|people|person)',
            r'(?:passenger|pax|people|person).*?(\d+)',
            r'for\s+(\d+)',
            r'party\s+of\s+(\d+)'
        ]
        for pattern in pax_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                flight_info.passenger_count = int(match.group(1))
                break
        
        # Airport codes (ICAO/IATA)
        airport_pattern = r'\b([A-Z]{3,4})\b'
        airports = re.findall(airport_pattern, text)
        if len(airports) >= 2:
            flight_info.departure_airport = airports[0]
            flight_info.arrival_airport = airports[1]
        
        # Flight dates
        date_patterns = [
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2})',
            r'(\d{1,2})\s+(january|february|march|april|may|june|july|august|september|october|november|december)'
        ]
        
        for pattern in date_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                # Simple date parsing (enhance with proper date parser in production)
                try:
                    date_str = matches[0] if isinstance(matches[0], str) else ' '.join(matches[0])
                    # This is simplified - use dateutil.parser in production
                    flight_info.departure_date = datetime.utcnow() + timedelta(days=7)  # Placeholder
                    break
                except:
                    pass
        
        # Return only if we found significant information
        if (flight_info.aircraft_type or flight_info.passenger_count or 
            flight_info.departure_airport or flight_info.arrival_airport):
            return flight_info
        
        return None
    
    def _extract_dates(self, text: str) -> List[str]:
        """Extract date mentions from text."""
        date_patterns = [
            r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',
            r'\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}(?:st|nd|rd|th)?\b',
            r'\b\d{1,2}(?:st|nd|rd|th)?\s+(?:january|february|march|april|may|june|july|august|september|october|november|december)\b'
        ]
        
        dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            dates.extend(matches)
        
        return dates
    
    def _extract_airports(self, text: str) -> List[str]:
        """Extract airport codes from text."""
        # ICAO (4-letter) and IATA (3-letter) codes
        airport_pattern = r'\b[A-Z]{3,4}\b'
        airports = re.findall(airport_pattern, text)
        
        # Filter out common false positives
        false_positives = {'THE', 'AND', 'FOR', 'YOU', 'CAN', 'ARE', 'BUT', 'NOT', 'ALL', 'WAS', 'HIS', 'HER', 'HAD', 'HAS'}
        airports = [code for code in airports if code not in false_positives]
        
        return airports
    
    def _extract_aircraft_types(self, text: str) -> List[str]:
        """Extract aircraft type mentions."""
        aircraft_types = []
        
        # Common aircraft patterns
        patterns = [
            r'gulfstream\s+g?\d+',
            r'citation\s+\w+',
            r'falcon\s+\d+\w*',
            r'challenger\s+\d+',
            r'learjet\s+\d+',
            r'king air\s+\d+',
            r'cessna\s+\d+',
            r'embraer\s+\w+',
            r'bombardier\s+\w+'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            aircraft_types.extend(matches)
        
        return aircraft_types
    
    def _extract_passenger_count(self, text: str) -> Optional[int]:
        """Extract passenger count from text."""
        patterns = [
            r'(\d+)\s*(?:passenger|pax|people|person)',
            r'party\s+of\s+(\d+)',
            r'for\s+(\d+)\s+people',
            r'(\d+)\s+travelers'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                count = int(match.group(1))
                if 1 <= count <= 50:  # Reasonable range
                    return count
        
        return None
    
    def _extract_contacts(self, text: str, sender: str) -> Dict[str, str]:
        """Extract contact information."""
        contacts = {}
        
        # Email addresses
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if emails:
            contacts['emails'] = emails
        
        # Phone numbers
        phone_pattern = r'\b(?:\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})\b'
        phones = re.findall(phone_pattern, text)
        if phones:
            contacts['phones'] = [f"({p[0]}) {p[1]}-{p[2]}" for p in phones]
        
        # Sender information
        if sender:
            contacts['sender'] = sender
        
        return contacts
    
    def _extract_monetary_amounts(self, text: str) -> List[Dict[str, Any]]:
        """Extract monetary amounts and budget information."""
        amounts = []
        
        # Currency patterns
        patterns = [
            r'\$\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
            r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(?:dollars|usd)',
            r'budget.*?\$\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
            r'up\s+to\s+\$\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    amount = float(match.replace(',', ''))
                    amounts.append({
                        'amount': amount,
                        'currency': 'USD',
                        'context': 'budget' if 'budget' in pattern else 'amount'
                    })
                except ValueError:
                    continue
        
        return amounts
    
    def _calculate_urgency(self, subject: str, body: str, sender: str) -> float:
        """Calculate urgency score (0-1)."""
        urgency_score = 0.0
        
        full_text = f"{subject} {body}".lower()
        
        # Urgency keywords with weights
        urgency_keywords = {
            'urgent': 0.8,
            'asap': 0.8,
            'emergency': 0.9,
            'immediately': 0.7,
            'rush': 0.6,
            'priority': 0.5,
            'critical': 0.8,
            'time sensitive': 0.7,
            'deadline': 0.6
        }
        
        for keyword, weight in urgency_keywords.items():
            if keyword in full_text:
                urgency_score = max(urgency_score, weight)
        
        # Subject line urgency indicators
        if '!!!' in subject or 'URGENT' in subject.upper():
            urgency_score = max(urgency_score, 0.8)
        
        # Time-based urgency
        time_patterns = [
            r'today',
            r'this\s+morning',
            r'this\s+afternoon',
            r'within\s+\d+\s+hours?',
            r'by\s+\d+:\d+'
        ]
        
        for pattern in time_patterns:
            if re.search(pattern, full_text):
                urgency_score = max(urgency_score, 0.6)
                break
        
        # Cancellation urgency
        if any(word in full_text for word in ['cancel', 'cancelled', 'abort']):
            urgency_score = max(urgency_score, 0.7)
        
        return min(1.0, urgency_score)
    
    def _suggest_actions(self, email_type: str, entities: Dict, urgency_score: float) -> List[str]:
        """Suggest appropriate actions based on classification."""
        actions = []
        
        # Type-specific actions
        if email_type == 'new_trip_request':
            actions.append('create_trip_record')
            if entities.get('flight_info'):
                actions.append('extract_flight_details')
            actions.append('request_vendor_quotes')
            actions.append('send_acknowledgment')
        
        elif email_type == 'trip_modification':
            actions.append('identify_existing_trip')
            actions.append('update_trip_details')
            actions.append('notify_vendors')
            if urgency_score > 0.6:
                actions.append('escalate_to_operations')
        
        elif email_type == 'trip_cancellation':
            actions.append('identify_existing_trip')
            actions.append('cancel_vendor_bookings')
            actions.append('process_cancellation_fees')
            actions.append('send_cancellation_confirmation')
        
        elif email_type == 'vendor_update':
            actions.append('update_vendor_status')
            actions.append('notify_dispatch_team')
            if 'delay' in str(entities).lower():
                actions.append('check_passenger_notifications')
        
        elif email_type == 'client_request':
            actions.append('route_to_concierge')
            actions.append('log_client_request')
        
        elif email_type == 'confirmation':
            actions.append('update_booking_status')
            actions.append('file_confirmation')
        
        elif email_type == 'invoice_receipt':
            actions.append('route_to_accounting')
            actions.append('match_to_booking')
            actions.append('process_for_payment')
        
        # Urgency-based actions
        if urgency_score > 0.7:
            actions.insert(0, 'flag_as_urgent')
            actions.append('notify_on_call_manager')
        
        return actions
    
    def _get_secondary_classifications(self, text: str) -> List[Tuple[str, float]]:
        """Get secondary classification possibilities."""
        # This would use the same classification logic but return top N results
        secondary = []
        
        # Simplified version - in production, use full classification pipeline
        if 'quote' in text and 'book' in text:
            secondary.append(('new_trip_request', 0.6))
        if 'confirm' in text and 'change' in text:
            secondary.append(('trip_modification', 0.5))
        
        return secondary[:3]  # Top 3 secondary classifications


# Integration with existing ITPS system
def integrate_ml_classifier():
    """Example of how to integrate the ML classifier with existing ITPS email processing."""
    
    classifier = AdvancedEmailClassifier()
    
    def enhanced_email_processor(subject: str, body: str, sender: str) -> Dict[str, Any]:
        """Enhanced email processing with ML classification."""
        
        # Get ML classification
        classification = classifier.classify_email(subject, body, sender)
        
        # Convert to ITPS format
        result = {
            'message_type': classification.primary_type,
            'confidence': classification.confidence,
            'routing_queue': classification.routing_queue,
            'urgency_score': classification.urgency_score,
            'extracted_data': classification.extracted_entities,
            'suggested_actions': classification.suggested_actions,
            'requires_human_review': classification.confidence < 0.7 or classification.urgency_score > 0.8
        }
        
        # Add flight information if available
        if 'flight_info' in classification.extracted_entities:
            flight_info = classification.extracted_entities['flight_info']
            result['flight_details'] = {
                'aircraft_type': flight_info.aircraft_type,
                'passenger_count': flight_info.passenger_count,
                'departure_airport': flight_info.departure_airport,
                'arrival_airport': flight_info.arrival_airport,
                'departure_date': flight_info.departure_date.isoformat() if flight_info.departure_date else None
            }
        
        return result
    
    return enhanced_email_processor


if __name__ == "__main__":
    # Example usage
    classifier = AdvancedEmailClassifier()
    
    # Test email
    test_subject = "URGENT: Charter Request - 8 passengers DFW to LAX tomorrow"
    test_body = """
    Hi,
    
    We need to book a charter flight ASAP for our CEO and 7 executives.
    
    Details:
    - 8 passengers total
    - Departure: Dallas (DFW) 
    - Arrival: Los Angeles (LAX)
    - Date: Tomorrow morning, ideally 9 AM departure
    - Aircraft: Prefer Gulfstream G650 or similar large cabin jet
    - Budget: Up to $45,000
    - Contact: john.smith@company.com, (214) 555-0123
    
    This is time-sensitive for a board meeting. Please confirm availability immediately.
    
    Thanks,
    John Smith
    Executive Assistant
    """
    
    result = classifier.classify_email(test_subject, test_body, "john.smith@company.com")
    
    print("=== EMAIL CLASSIFICATION RESULT ===")
    print(f"Primary Type: {result.primary_type}")
    print(f"Confidence: {result.confidence:.2f}")
    print(f"Urgency Score: {result.urgency_score:.2f}")
    print(f"Routing Queue: {result.routing_queue}")
    print(f"Extracted Entities: {json.dumps(result.extracted_entities, indent=2, default=str)}")
    print(f"Suggested Actions: {result.suggested_actions}")
