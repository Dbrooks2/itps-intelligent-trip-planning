"""
Email Integration Service - Handles inbound/outbound email processing.
"""
import asyncio
import email
import imaplib
import smtplib
import ssl
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from typing import List, Dict, Any, Optional, Tuple
import logging
import re
from dataclasses import dataclass
from enum import Enum

from architecture.event_system import Event, EventType, EventPriority

logger = logging.getLogger(__name__)


class EmailType(Enum):
    """Types of emails the system can process."""
    NEW_TRIP_REQUEST = "new_trip_request"
    TRIP_CHANGE = "trip_change"
    TRIP_CANCELLATION = "trip_cancellation"
    VENDOR_QUOTE = "vendor_quote"
    VENDOR_CONFIRMATION = "vendor_confirmation"
    PERMIT_RESPONSE = "permit_response"
    WEATHER_ALERT = "weather_alert"
    CLIENT_INQUIRY = "client_inquiry"
    INVOICE_RECEIVED = "invoice_received"
    UNKNOWN = "unknown"


class EmailPriority(Enum):
    """Email processing priority levels."""
    URGENT = "urgent"      # Safety/weather alerts
    HIGH = "high"          # Client requests, permit responses
    NORMAL = "normal"      # Vendor quotes, confirmations
    LOW = "low"           # Marketing, newsletters


@dataclass
class EmailMessage:
    """Structured email message."""
    message_id: str
    sender: str
    recipient: str
    subject: str
    body: str
    html_body: Optional[str]
    attachments: List[Dict[str, Any]]
    received_at: datetime
    email_type: EmailType
    priority: EmailPriority
    confidence_score: float
    extracted_data: Dict[str, Any]


class EmailClassifier:
    """Classifies incoming emails by type and extracts relevant data."""
    
    def __init__(self):
        # Email classification patterns
        self.patterns = {
            EmailType.NEW_TRIP_REQUEST: [
                r'new.*trip|trip.*request|book.*flight',
                r'need.*charter|charter.*request',
                r'quote.*flight|flight.*quote'
            ],
            EmailType.TRIP_CHANGE: [
                r'change.*trip|modify.*flight|update.*itinerary',
                r'reschedule|postpone|move.*flight',
                r'amendment|revision'
            ],
            EmailType.TRIP_CANCELLATION: [
                r'cancel.*trip|cancel.*flight|cancel.*charter',
                r'abort.*mission|scrub.*flight'
            ],
            EmailType.VENDOR_QUOTE: [
                r'quote|quotation|pricing|estimate',
                r'fuel.*price|handling.*cost|catering.*quote',
                r'ground.*services.*quote'
            ],
            EmailType.VENDOR_CONFIRMATION: [
                r'confirmed|confirmation|booked',
                r'reserved|reservation|committed',
                r'order.*confirmed'
            ],
            EmailType.PERMIT_RESPONSE: [
                r'permit.*approved|permit.*denied|permit.*pending',
                r'clearance.*granted|authorization.*approved',
                r'overflight.*approved|landing.*permit'
            ],
            EmailType.WEATHER_ALERT: [
                r'weather.*alert|metar|taf|notam',
                r'conditions.*deteriorating|forecast.*change',
                r'visibility.*reduced|winds.*increasing'
            ],
            EmailType.INVOICE_RECEIVED: [
                r'invoice|bill|payment.*due|amount.*owed',
                r'statement|charges|fees.*incurred'
            ]
        }
        
        # Data extraction patterns
        self.extractors = {
            'trip_id': r'trip[:\s#]*([A-Z0-9_-]+)',
            'aircraft_type': r'aircraft[:\s]*([A-Z0-9\s-]+)|([A-Z][a-z]+\s+[A-Z0-9]+)',
            'airports': r'\b([A-Z]{4})\b',  # ICAO codes
            'dates': r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2}',
            'amounts': r'\$[\d,]+\.?\d*',
            'phone': r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        }
    
    def classify_email(self, subject: str, body: str) -> Tuple[EmailType, float, Dict[str, Any]]:
        """Classify email and extract relevant data."""
        
        content = f"{subject} {body}".lower()
        best_match = EmailType.UNKNOWN
        best_score = 0.0
        
        # Score each email type
        for email_type, patterns in self.patterns.items():
            score = 0.0
            matches = 0
            
            for pattern in patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    matches += 1
                    score += 1.0 / len(patterns)
            
            # Boost score based on number of pattern matches
            if matches > 1:
                score *= 1.5
            
            if score > best_score:
                best_score = score
                best_match = email_type
        
        # Extract structured data
        extracted_data = self._extract_data(subject, body)
        
        # Adjust confidence based on data extraction success
        confidence = min(best_score + (len(extracted_data) * 0.1), 1.0)
        
        return best_match, confidence, extracted_data
    
    def _extract_data(self, subject: str, body: str) -> Dict[str, Any]:
        """Extract structured data from email content."""
        
        content = f"{subject} {body}"
        extracted = {}
        
        for field, pattern in self.extractors.items():
            matches = re.findall(pattern, content, re.IGNORECASE)
            if matches:
                if field == 'airports':
                    # Deduplicate and validate ICAO codes
                    airports = list(set([m.upper() for m in matches if len(m) == 4]))
                    extracted[field] = airports
                elif field == 'amounts':
                    # Parse monetary amounts
                    amounts = [float(m.replace('$', '').replace(',', '')) for m in matches]
                    extracted[field] = amounts
                else:
                    extracted[field] = matches[0] if len(matches) == 1 else matches
        
        return extracted


class EmailService:
    """Main email service for processing inbound/outbound emails."""
    
    def __init__(self, config: Dict[str, str]):
        self.config = config
        self.classifier = EmailClassifier()
        self.processed_messages = {}
        
        # Email server settings
        self.imap_server = config.get('IMAP_SERVER', 'imap.gmail.com')
        self.imap_port = int(config.get('IMAP_PORT', '993'))
        self.smtp_server = config.get('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(config.get('SMTP_PORT', '587'))
        self.username = config.get('EMAIL_USERNAME')
        self.password = config.get('EMAIL_PASSWORD')
        
        # Processing settings
        self.check_interval = int(config.get('EMAIL_CHECK_INTERVAL', '60'))  # seconds
        self.max_messages_per_check = int(config.get('MAX_MESSAGES_PER_CHECK', '50'))
    
    async def start_monitoring(self):
        """Start monitoring inbound emails."""
        logger.info("Starting email monitoring service")
        
        while True:
            try:
                await self._check_inbound_emails()
                await asyncio.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"Email monitoring error: {e}")
                await asyncio.sleep(30)  # Wait before retrying
    
    async def _check_inbound_emails(self) -> List[Event]:
        """Check for new inbound emails and process them."""
        
        events = []
        
        try:
            # Connect to IMAP server
            context = ssl.create_default_context()
            with imaplib.IMAP4_SSL(self.imap_server, self.imap_port, ssl_context=context) as imap:
                imap.login(self.username, self.password)
                imap.select('INBOX')
                
                # Search for unread emails
                status, messages = imap.search(None, 'UNSEEN')
                
                if status == 'OK' and messages[0]:
                    message_ids = messages[0].split()[:self.max_messages_per_check]
                    
                    for msg_id in message_ids:
                        try:
                            # Fetch email
                            status, msg_data = imap.fetch(msg_id, '(RFC822)')
                            
                            if status == 'OK':
                                # Parse email
                                email_msg = email.message_from_bytes(msg_data[0][1])
                                processed_email = await self._process_email(email_msg)
                                
                                if processed_email:
                                    # Create event for processed email
                                    event = await self._create_email_event(processed_email)
                                    events.append(event)
                                    
                                    # Mark as read
                                    imap.store(msg_id, '+FLAGS', '\\Seen')
                                    
                                    logger.info(f"Processed email: {processed_email.subject[:50]}...")
                        
                        except Exception as e:
                            logger.error(f"Error processing email {msg_id}: {e}")
                            continue
        
        except Exception as e:
            logger.error(f"IMAP connection error: {e}")
        
        return events
    
    async def _process_email(self, email_msg) -> Optional[EmailMessage]:
        """Process a single email message."""
        
        try:
            # Extract basic email data
            sender = email_msg.get('From', '')
            recipient = email_msg.get('To', '')
            subject = email_msg.get('Subject', '')
            message_id = email_msg.get('Message-ID', '')
            
            # Extract body content
            body = ""
            html_body = None
            attachments = []
            
            if email_msg.is_multipart():
                for part in email_msg.walk():
                    content_type = part.get_content_type()
                    content_disposition = str(part.get('Content-Disposition', ''))
                    
                    if content_type == "text/plain" and "attachment" not in content_disposition:
                        body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    elif content_type == "text/html" and "attachment" not in content_disposition:
                        html_body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    elif "attachment" in content_disposition:
                        filename = part.get_filename()
                        if filename:
                            attachments.append({
                                'filename': filename,
                                'content_type': content_type,
                                'size': len(part.get_payload(decode=True) or b'')
                            })
            else:
                body = email_msg.get_payload(decode=True).decode('utf-8', errors='ignore')
            
            # Classify email and extract data
            email_type, confidence, extracted_data = self.classifier.classify_email(subject, body)
            
            # Determine priority
            priority = self._determine_priority(email_type, subject, body, sender)
            
            # Create processed email message
            processed_email = EmailMessage(
                message_id=message_id,
                sender=sender,
                recipient=recipient,
                subject=subject,
                body=body,
                html_body=html_body,
                attachments=attachments,
                received_at=datetime.utcnow(),
                email_type=email_type,
                priority=priority,
                confidence_score=confidence,
                extracted_data=extracted_data
            )
            
            return processed_email
        
        except Exception as e:
            logger.error(f"Email processing error: {e}")
            return None
    
    def _determine_priority(self, email_type: EmailType, subject: str, body: str, sender: str) -> EmailPriority:
        """Determine email processing priority."""
        
        content = f"{subject} {body}".lower()
        
        # Urgent: Safety/weather alerts
        if email_type == EmailType.WEATHER_ALERT or any(word in content for word in ['urgent', 'emergency', 'asap', 'immediate']):
            return EmailPriority.URGENT
        
        # High: Client requests, permit responses
        if email_type in [EmailType.NEW_TRIP_REQUEST, EmailType.TRIP_CHANGE, EmailType.PERMIT_RESPONSE]:
            return EmailPriority.HIGH
        
        # High: VIP clients (based on sender domain or known VIP list)
        vip_domains = ['fortune500.com', 'vip-client.com']  # Configure as needed
        if any(domain in sender.lower() for domain in vip_domains):
            return EmailPriority.HIGH
        
        # Normal: Most business emails
        if email_type in [EmailType.VENDOR_QUOTE, EmailType.VENDOR_CONFIRMATION, EmailType.INVOICE_RECEIVED]:
            return EmailPriority.NORMAL
        
        return EmailPriority.LOW
    
    async def _create_email_event(self, email_msg: EmailMessage) -> Event:
        """Create an event from processed email."""
        
        # Map email types to event types
        event_type_mapping = {
            EmailType.NEW_TRIP_REQUEST: EventType.TRIP_CREATED,
            EmailType.TRIP_CHANGE: EventType.TRIP_UPDATED,
            EmailType.TRIP_CANCELLATION: EventType.TRIP_UPDATED,
            EmailType.VENDOR_QUOTE: EventType.VENDOR_QUOTE_RECEIVED,
            EmailType.VENDOR_CONFIRMATION: EventType.VENDOR_CONFIRMED,
            EmailType.PERMIT_RESPONSE: EventType.PERMITS_SLA_CHECK,
            EmailType.WEATHER_ALERT: EventType.WEATHER_ALERT,
            EmailType.INVOICE_RECEIVED: EventType.VENDOR_INVOICE_RECEIVED,
        }
        
        event_type = event_type_mapping.get(email_msg.email_type, EventType.AUDIT_LOG)
        
        # Map email priority to event priority
        priority_mapping = {
            EmailPriority.URGENT: EventPriority.URGENT,
            EmailPriority.HIGH: EventPriority.HIGH,
            EmailPriority.NORMAL: EventPriority.NORMAL,
            EmailPriority.LOW: EventPriority.LOW
        }
        
        event = Event(
            event_type=event_type,
            source_service="email-processor",
            trip_id=email_msg.extracted_data.get('trip_id', 'UNKNOWN'),
            priority=priority_mapping[email_msg.priority],
            payload={
                'email_type': email_msg.email_type.value,
                'sender': email_msg.sender,
                'subject': email_msg.subject,
                'confidence': email_msg.confidence_score,
                'extracted_data': email_msg.extracted_data,
                'attachments': email_msg.attachments,
                'requires_human_review': email_msg.confidence_score < 0.7
            },
            correlation_id=f"EMAIL_{email_msg.message_id}"
        )
        
        return event
    
    async def send_email(
        self,
        to_address: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        attachments: List[Dict[str, Any]] = None,
        trip_id: Optional[str] = None
    ) -> bool:
        """Send outbound email."""
        
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = self.username
            msg['To'] = to_address
            msg['Subject'] = subject
            
            # Add trip ID to headers for tracking
            if trip_id:
                msg['X-Trip-ID'] = trip_id
            
            # Add text body
            msg.attach(MIMEText(body, 'plain'))
            
            # Add HTML body if provided
            if html_body:
                msg.attach(MIMEText(html_body, 'html'))
            
            # Add attachments
            if attachments:
                for attachment in attachments:
                    with open(attachment['path'], 'rb') as f:
                        attach = MIMEApplication(f.read(), _subtype=attachment.get('subtype', 'octet-stream'))
                        attach.add_header('Content-Disposition', 'attachment', filename=attachment['filename'])
                        msg.attach(attach)
            
            # Send email
            context = ssl.create_default_context()
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls(context=context)
                server.login(self.username, self.password)
                server.send_message(msg)
            
            logger.info(f"Email sent successfully to {to_address}: {subject}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to send email to {to_address}: {e}")
            return False
    
    async def send_trip_pack_email(self, client_email: str, trip_data: Dict[str, Any]) -> bool:
        """Send branded trip pack via email."""
        
        subject = f"Your Executive Trip Itinerary - {trip_data.get('trip_name', 'Business Charter')}"
        
        # Generate professional HTML email
        html_body = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; color: #333; }}
                .header {{ background-color: #1e3a8a; color: white; padding: 20px; text-align: center; }}
                .content {{ padding: 20px; }}
                .trip-details {{ background-color: #f8fafc; padding: 15px; border-radius: 8px; margin: 15px 0; }}
                .leg {{ border-left: 4px solid #3b82f6; padding-left: 15px; margin: 10px 0; }}
                .footer {{ background-color: #f1f5f9; padding: 15px; text-align: center; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>ITPS Executive Aviation</h1>
                <h2>{trip_data.get('trip_name', 'Your Business Charter')}</h2>
            </div>
            
            <div class="content">
                <p>Dear Valued Client,</p>
                
                <p>Your executive charter has been confirmed and optimized by our intelligent trip planning system. 
                Below are your complete travel details:</p>
                
                <div class="trip-details">
                    <h3>Trip Overview</h3>
                    <p><strong>Aircraft:</strong> {trip_data.get('aircraft_type', 'TBD')}</p>
                    <p><strong>Registration:</strong> {trip_data.get('aircraft_registration', 'TBD')}</p>
                    <p><strong>Passengers:</strong> {trip_data.get('passenger_count', 'TBD')}</p>
                </div>
                
                <h3>Flight Itinerary</h3>
                {"".join([f'''
                <div class="leg">
                    <h4>Leg {i+1}: {leg.get('origin', 'TBD')} → {leg.get('destination', 'TBD')}</h4>
                    <p><strong>Departure:</strong> {leg.get('scheduled_departure', 'TBD')}</p>
                    <p><strong>Arrival:</strong> {leg.get('scheduled_arrival', 'TBD')}</p>
                </div>
                ''' for i, leg in enumerate(trip_data.get('legs', []))])}
                
                <div class="trip-details">
                    <h3>Services Confirmed</h3>
                    <p>✅ International permits submitted</p>
                    <p>✅ Ground handling arranged</p>
                    <p>✅ Fuel coordinated</p>
                    <p>✅ Catering confirmed</p>
                    <p>✅ Weather monitoring active</p>
                </div>
                
                <p>Our operations team is monitoring your trip 24/7. You will receive automatic updates 
                if any conditions change.</p>
                
                <p>For any questions, contact our operations center at +1-555-123-ITPS.</p>
                
                <p>Safe travels,<br>
                <strong>ITPS Operations Team</strong></p>
            </div>
            
            <div class="footer">
                <p>ITPS Executive Aviation | Intelligent Trip Planning Services</p>
                <p>This itinerary was generated and optimized by our AI-powered platform</p>
            </div>
        </body>
        </html>
        """
        
        # Plain text version
        plain_body = f"""
ITPS Executive Aviation - Trip Confirmation

{trip_data.get('trip_name', 'Your Business Charter')}

Aircraft: {trip_data.get('aircraft_type', 'TBD')} ({trip_data.get('aircraft_registration', 'TBD')})
Passengers: {trip_data.get('passenger_count', 'TBD')}

Flight Itinerary:
{"".join([f"Leg {i+1}: {leg.get('origin', 'TBD')} → {leg.get('destination', 'TBD')} | Departure: {leg.get('scheduled_departure', 'TBD')} | Arrival: {leg.get('scheduled_arrival', 'TBD')}" + chr(10) for i, leg in enumerate(trip_data.get('legs', []))])}

All services confirmed and monitoring active.

Contact: +1-555-123-ITPS
ITPS Operations Team
        """
        
        return await self.send_email(
            to_address=client_email,
            subject=subject,
            body=plain_body,
            html_body=html_body,
            trip_id=trip_data.get('trip_id')
        )
    
    async def send_weather_alert(self, client_email: str, alert_data: Dict[str, Any]) -> bool:
        """Send weather alert email."""
        
        subject = f"Weather Alert - {alert_data.get('airport', 'Unknown Airport')} | Trip {alert_data.get('trip_id', 'Unknown')}"
        
        body = f"""
WEATHER ALERT - IMMEDIATE ATTENTION REQUIRED

Trip ID: {alert_data.get('trip_id', 'Unknown')}
Airport: {alert_data.get('airport', 'Unknown')}
Risk Level: {alert_data.get('risk_level', 'Unknown').upper()}

Current Conditions:
{alert_data.get('message', 'Weather conditions have changed')}

Recommended Actions:
{chr(10).join(['• ' + rec for rec in alert_data.get('recommendations', ['Monitor conditions closely'])])}

Our operations team is monitoring the situation and will provide updates.

ITPS Operations Center
+1-555-123-ITPS (24/7)
        """
        
        return await self.send_email(
            to_address=client_email,
            subject=subject,
            body=body,
            trip_id=alert_data.get('trip_id')
        )
