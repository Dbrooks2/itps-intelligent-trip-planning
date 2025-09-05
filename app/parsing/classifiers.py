"""
Email and document classification system for ITPS.
Automatically classifies incoming messages and documents into categories.
"""
import re
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import json


class MessageType(Enum):
    """Types of messages that can be classified."""
    NEW_TRIP = "new_trip"
    TRIP_CHANGE = "trip_change"
    TRIP_CANCEL = "trip_cancel"
    VENDOR_ETA = "vendor_eta"
    CLIENT_REQUEST = "client_request"
    CONFIRMATION = "confirmation"
    INVOICE = "invoice"
    WEATHER_UPDATE = "weather_update"
    NOTAM = "notam"
    UNKNOWN = "unknown"


class Priority(Enum):
    """Message priority levels."""
    URGENT = "urgent"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class SourceType(Enum):
    """Source types for messages."""
    EMAIL = "email"
    PDF = "pdf"
    SMS = "sms"
    FAX = "fax"
    WEB_FORM = "web_form"


@dataclass
class ClassificationResult:
    """Result of message classification."""
    message_type: MessageType
    priority: Priority
    confidence: float  # 0.0 to 1.0
    source_type: SourceType
    routing_queue: str
    owner: Optional[str] = None
    extracted_data: Dict[str, Any] = None
    keywords_found: List[str] = None
    reasoning: str = ""


class MessageClassifier:
    """Intelligent message classification system."""
    
    def __init__(self):
        # Classification patterns and keywords
        self.patterns = self._load_classification_patterns()
        self.vendor_domains = self._load_vendor_domains()
        self.client_domains = self._load_client_domains()
        
    def classify_message(
        self,
        subject: str,
        body: str,
        sender: str,
        attachments: List[str] = None,
        source_type: SourceType = SourceType.EMAIL
    ) -> ClassificationResult:
        """
        Classify a message based on content, sender, and context.
        
        Args:
            subject: Email subject line
            body: Message body content
            sender: Sender email address or identifier
            attachments: List of attachment filenames
            source_type: Type of source (email, PDF, etc.)
            
        Returns:
            ClassificationResult with type, priority, and routing info
        """
        # Combine subject and body for analysis
        full_text = f"{subject} {body}".lower()
        
        # Extract keywords and patterns
        keywords_found = []
        scores = {msg_type: 0.0 for msg_type in MessageType}
        
        # Score against each message type
        for msg_type, patterns in self.patterns.items():
            for pattern in patterns:
                if isinstance(pattern, dict):
                    keyword = pattern['keyword']
                    weight = pattern.get('weight', 1.0)
                    context = pattern.get('context', [])
                    
                    if re.search(keyword, full_text, re.IGNORECASE):
                        # Check context requirements
                        context_match = True
                        if context:
                            context_match = any(
                                re.search(ctx, full_text, re.IGNORECASE) 
                                for ctx in context
                            )
                        
                        if context_match:
                            scores[msg_type] += weight
                            keywords_found.append(keyword)
                else:
                    # Simple string pattern
                    if re.search(pattern, full_text, re.IGNORECASE):
                        scores[msg_type] += 1.0
                        keywords_found.append(pattern)
        
        # Sender-based classification
        sender_type = self._classify_sender(sender)
        if sender_type:
            if sender_type == 'vendor':
                scores[MessageType.VENDOR_ETA] += 2.0
                scores[MessageType.CONFIRMATION] += 1.5
            elif sender_type == 'client':
                scores[MessageType.CLIENT_REQUEST] += 2.0
                scores[MessageType.NEW_TRIP] += 1.5
        
        # Attachment-based scoring
        if attachments:
            for attachment in attachments:
                attachment_lower = attachment.lower()
                if any(ext in attachment_lower for ext in ['.pdf', '.doc', '.docx']):
                    if 'itinerary' in attachment_lower:
                        scores[MessageType.NEW_TRIP] += 1.5
                        scores[MessageType.TRIP_CHANGE] += 1.0
                    elif 'invoice' in attachment_lower:
                        scores[MessageType.INVOICE] += 2.0
                    elif 'confirmation' in attachment_lower:
                        scores[MessageType.CONFIRMATION] += 2.0
        
        # Determine best match
        best_type = max(scores.items(), key=lambda x: x[1])
        message_type = MessageType(best_type[0]) if best_type[1] > 0 else MessageType.UNKNOWN
        confidence = min(best_type[1] / 5.0, 1.0)  # Normalize to 0-1
        
        # Determine priority
        priority = self._determine_priority(message_type, full_text, sender)
        
        # Determine routing
        routing_queue, owner = self._determine_routing(message_type, sender)
        
        # Extract structured data
        extracted_data = self._extract_structured_data(message_type, subject, body)
        
        return ClassificationResult(
            message_type=message_type,
            priority=priority,
            confidence=confidence,
            source_type=source_type,
            routing_queue=routing_queue,
            owner=owner,
            extracted_data=extracted_data,
            keywords_found=keywords_found,
            reasoning=f"Matched {len(keywords_found)} keywords, score: {best_type[1]:.1f}"
        )
    
    def _load_classification_patterns(self) -> Dict[MessageType, List]:
        """Load classification patterns and keywords."""
        return {
            MessageType.NEW_TRIP: [
                {'keyword': r'new\s+trip', 'weight': 3.0},
                {'keyword': r'trip\s+request', 'weight': 3.0},
                {'keyword': r'quote\s+request', 'weight': 2.5},
                {'keyword': r'need\s+charter', 'weight': 2.0},
                {'keyword': r'book\s+flight', 'weight': 2.0},
                {'keyword': r'travel\s+request', 'weight': 1.5},
                'itinerary',
                'departure',
                'passengers'
            ],
            
            MessageType.TRIP_CHANGE: [
                {'keyword': r'change\s+trip', 'weight': 3.0},
                {'keyword': r'modify\s+booking', 'weight': 3.0},
                {'keyword': r'update\s+itinerary', 'weight': 2.5},
                {'keyword': r'reschedule', 'weight': 2.5},
                {'keyword': r'time\s+change', 'weight': 2.0},
                {'keyword': r'new\s+departure', 'weight': 2.0},
                'amended',
                'revised',
                'updated'
            ],
            
            MessageType.TRIP_CANCEL: [
                {'keyword': r'cancel\s+trip', 'weight': 3.0},
                {'keyword': r'cancel\s+flight', 'weight': 3.0},
                {'keyword': r'trip\s+cancelled', 'weight': 3.0},
                {'keyword': r'no\s+longer\s+needed', 'weight': 2.0},
                'cancellation',
                'cancelled',
                'abort'
            ],
            
            MessageType.VENDOR_ETA: [
                {'keyword': r'eta\s+update', 'weight': 3.0},
                {'keyword': r'arrival\s+time', 'weight': 2.5},
                {'keyword': r'delayed', 'weight': 2.0},
                {'keyword': r'on\s+time', 'weight': 1.5},
                {'keyword': r'wheels\s+down', 'weight': 2.0},
                'estimated arrival',
                'flight status',
                'departure delay'
            ],
            
            MessageType.CLIENT_REQUEST: [
                {'keyword': r'client\s+request', 'weight': 3.0},
                {'keyword': r'passenger\s+request', 'weight': 2.5},
                {'keyword': r'special\s+request', 'weight': 2.0},
                {'keyword': r'can\s+you', 'weight': 1.5},
                {'keyword': r'please\s+arrange', 'weight': 2.0},
                'catering',
                'ground transport',
                'hotel'
            ],
            
            MessageType.CONFIRMATION: [
                {'keyword': r'confirmation', 'weight': 3.0},
                {'keyword': r'confirmed', 'weight': 2.5},
                {'keyword': r'booking\s+confirmed', 'weight': 3.0},
                {'keyword': r'reservation\s+confirmed', 'weight': 3.0},
                'confirmation number',
                'reference number',
                'booking ref'
            ],
            
            MessageType.INVOICE: [
                {'keyword': r'invoice', 'weight': 3.0},
                {'keyword': r'bill', 'weight': 2.0},
                {'keyword': r'payment\s+due', 'weight': 2.5},
                {'keyword': r'amount\s+owed', 'weight': 2.0},
                'total amount',
                'payment terms',
                'due date'
            ],
            
            MessageType.WEATHER_UPDATE: [
                {'keyword': r'weather\s+update', 'weight': 3.0},
                {'keyword': r'weather\s+alert', 'weight': 3.0},
                {'keyword': r'storm\s+warning', 'weight': 2.5},
                'visibility',
                'ceiling',
                'winds'
            ],
            
            MessageType.NOTAM: [
                {'keyword': r'notam', 'weight': 3.0},
                {'keyword': r'notice\s+to\s+airmen', 'weight': 3.0},
                {'keyword': r'airport\s+closure', 'weight': 2.5},
                {'keyword': r'runway\s+closed', 'weight': 2.5},
                'temporary restriction',
                'airspace closure'
            ]
        }
    
    def _load_vendor_domains(self) -> List[str]:
        """Load known vendor email domains."""
        return [
            'flightaware.com',
            'foreflight.com',
            'jetbridge.com',
            'avfuel.com',
            'signature.aero',
            'atlantic-aviation.com',
            'tac-air.com',
            'millionair.com',
            'sheltair.com',
            'flyexclusive.com',
            'netjets.com',
            'flexjet.com'
        ]
    
    def _load_client_domains(self) -> List[str]:
        """Load known client email domains."""
        # In production, this would be loaded from database
        return [
            'client1.com',
            'client2.com',
            'vip-client.com'
        ]
    
    def _classify_sender(self, sender: str) -> Optional[str]:
        """Classify sender as vendor, client, or unknown."""
        sender_domain = sender.split('@')[-1].lower() if '@' in sender else sender.lower()
        
        if any(domain in sender_domain for domain in self.vendor_domains):
            return 'vendor'
        elif any(domain in sender_domain for domain in self.client_domains):
            return 'client'
        
        return None
    
    def _determine_priority(self, message_type: MessageType, text: str, sender: str) -> Priority:
        """Determine message priority based on type and content."""
        # Urgent keywords
        urgent_keywords = [
            'urgent', 'emergency', 'asap', 'immediate', 'critical',
            'cancelled', 'delay', 'problem', 'issue'
        ]
        
        if any(keyword in text for keyword in urgent_keywords):
            return Priority.URGENT
        
        # High priority message types
        if message_type in [MessageType.TRIP_CANCEL, MessageType.VENDOR_ETA]:
            return Priority.HIGH
        
        # Normal priority for most operational messages
        if message_type in [MessageType.NEW_TRIP, MessageType.TRIP_CHANGE, MessageType.CONFIRMATION]:
            return Priority.NORMAL
        
        # Low priority for informational messages
        return Priority.LOW
    
    def _determine_routing(self, message_type: MessageType, sender: str) -> Tuple[str, Optional[str]]:
        """Determine routing queue and owner based on message type."""
        routing_map = {
            MessageType.NEW_TRIP: ('sales_queue', 'sales_team'),
            MessageType.TRIP_CHANGE: ('operations_queue', 'trip_coordinator'),
            MessageType.TRIP_CANCEL: ('operations_queue', 'trip_coordinator'),
            MessageType.VENDOR_ETA: ('operations_queue', 'dispatcher'),
            MessageType.CLIENT_REQUEST: ('concierge_queue', 'concierge_team'),
            MessageType.CONFIRMATION: ('operations_queue', 'trip_coordinator'),
            MessageType.INVOICE: ('accounting_queue', 'accounting_team'),
            MessageType.WEATHER_UPDATE: ('operations_queue', 'dispatcher'),
            MessageType.NOTAM: ('operations_queue', 'dispatcher'),
            MessageType.UNKNOWN: ('review_queue', 'supervisor')
        }
        
        return routing_map.get(message_type, ('general_queue', None))
    
    def _extract_structured_data(
        self, 
        message_type: MessageType, 
        subject: str, 
        body: str
    ) -> Dict[str, Any]:
        """Extract structured data based on message type."""
        data = {}
        text = f"{subject} {body}"
        
        # Extract common patterns
        # Dates
        date_patterns = [
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(\d{4}-\d{2}-\d{2})',
            r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}[,\s]+\d{4}',
            r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{1,2}[,\s]+\d{4}'
        ]
        
        dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            dates.extend(matches)
        
        if dates:
            data['dates'] = list(set(dates))
        
        # Times
        time_pattern = r'(\d{1,2}:\d{2}(?:\s*[ap]m)?)'
        times = re.findall(time_pattern, text, re.IGNORECASE)
        if times:
            data['times'] = list(set(times))
        
        # Airport codes
        airport_pattern = r'\b([A-Z]{3,4})\b'
        airports = re.findall(airport_pattern, text)
        # Filter to likely airport codes (3-4 uppercase letters)
        likely_airports = [code for code in airports if len(code) in [3, 4] and code.isupper()]
        if likely_airports:
            data['airports'] = list(set(likely_airports))
        
        # Passenger count
        pax_patterns = [
            r'(\d+)\s*passengers?',
            r'(\d+)\s*pax',
            r'party\s*of\s*(\d+)'
        ]
        
        for pattern in pax_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                data['passenger_count'] = int(match.group(1))
                break
        
        # Confirmation numbers
        conf_patterns = [
            r'confirmation\s*#?\s*([A-Z0-9]{4,})',
            r'reference\s*#?\s*([A-Z0-9]{4,})',
            r'booking\s*#?\s*([A-Z0-9]{4,})'
        ]
        
        for pattern in conf_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                data['confirmation_number'] = match.group(1)
                break
        
        # Aircraft tail numbers
        tail_pattern = r'\b(N\d{1,5}[A-Z]{0,2})\b'
        tails = re.findall(tail_pattern, text)
        if tails:
            data['tail_numbers'] = list(set(tails))
        
        # Phone numbers
        phone_pattern = r'(\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4})'
        phones = re.findall(phone_pattern, text)
        if phones:
            data['phone_numbers'] = list(set(phones))
        
        return data


def create_sample_messages() -> List[Dict[str, Any]]:
    """Create sample messages for testing classification."""
    return [
        {
            'subject': 'New Trip Request - DFW to LAX on March 15th',
            'body': 'Hi, I need to book a charter flight for 6 passengers from Dallas to Los Angeles on March 15th, departing around 2:00 PM. Please send quote.',
            'sender': 'john.doe@client1.com',
            'attachments': ['itinerary_draft.pdf']
        },
        {
            'subject': 'URGENT: Trip Cancellation - Flight ITPS123',
            'body': 'Please cancel our flight scheduled for tomorrow morning. The meeting has been postponed indefinitely. Confirmation #ABC123.',
            'sender': 'assistant@vip-client.com',
            'attachments': []
        },
        {
            'subject': 'ETA Update - N123AB',
            'body': 'Aircraft N123AB is delayed 30 minutes due to weather. New ETA 4:45 PM. Passengers have been notified.',
            'sender': 'ops@signature.aero',
            'attachments': []
        },
        {
            'subject': 'Change Request - Move departure to 3:00 PM',
            'body': 'Can we push back the departure time to 3:00 PM instead of 2:00 PM? Client needs extra time for meeting.',
            'sender': 'coordinator@itps.com',
            'attachments': []
        },
        {
            'subject': 'Catering Request for March 20th Flight',
            'body': 'Please arrange kosher meals for 4 passengers on the March 20th flight to Miami. Departure at 10:00 AM from KTEB.',
            'sender': 'client.services@client2.com',
            'attachments': []
        },
        {
            'subject': 'Weather Alert - Severe Storms Expected',
            'body': 'Severe thunderstorms expected in the Dallas area between 2-6 PM today. Visibility may drop to 1/2 mile. Consider delays.',
            'sender': 'alerts@foreflight.com',
            'attachments': []
        },
        {
            'subject': 'Invoice #INV-2024-0315',
            'body': 'Please find attached invoice for charter services on March 10th. Total amount: $12,500. Payment due within 30 days.',
            'sender': 'billing@itps.com',
            'attachments': ['invoice_INV-2024-0315.pdf']
        }
    ]
