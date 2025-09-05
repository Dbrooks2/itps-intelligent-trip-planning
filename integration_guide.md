# Email Integration with iTrip® - Setup Guide

## Overview
This guide shows how to connect the ITPS email automation system with your existing iTrip® platform for seamless two-way integration.

## Architecture Overview

```
[Email Server] ←→ [ITPS Email Service] ←→ [Event System] ←→ [iTrip® API]
     ↓                    ↓                    ↓              ↓
[IMAP/SMTP]        [Classification]      [Events]      [Webhooks]
```

## Step 1: Email Server Configuration

### 1.1 Configure Email Credentials
Create `.env` file in your project root:

```bash
# Email Server Settings
IMAP_SERVER=imap.your-domain.com
IMAP_PORT=993
SMTP_SERVER=smtp.your-domain.com  
SMTP_PORT=587
EMAIL_USERNAME=operations@your-company.com
EMAIL_PASSWORD=your-app-password
EMAIL_CHECK_INTERVAL=30

# iTrip® Integration
ITRIP_API_URL=https://your-itrip-instance.com/api
ITRIP_API_KEY=your-itrip-api-key
ITRIP_WEBHOOK_SECRET=your-webhook-secret
ITRIP_WEBHOOK_URL=https://your-itps-instance.com/webhooks/itrip

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/itps_db
REDIS_URL=redis://localhost:6379
```

### 1.2 Email Account Setup
For Gmail/Google Workspace:
1. Enable 2-factor authentication
2. Generate app-specific password
3. Use `imap.gmail.com` and `smtp.gmail.com`

For Microsoft 365:
1. Enable modern authentication
2. Use `outlook.office365.com` for both IMAP/SMTP
3. Configure OAuth2 (recommended)

## Step 2: iTrip® API Integration

### 2.1 Create iTrip® Connector
```python
# app/integrations/itrip_connector.py
import httpx
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime

class iTripConnector:
    def __init__(self, api_url: str, api_key: str):
        self.api_url = api_url.rstrip('/')
        self.api_key = api_key
        self.headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }
    
    async def create_trip(self, trip_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new trip in iTrip®"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.api_url}/trips",
                json=trip_data,
                headers=self.headers
            )
            return response.json()
    
    async def update_trip(self, trip_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update existing trip"""
        async with httpx.AsyncClient() as client:
            response = await client.patch(
                f"{self.api_url}/trips/{trip_id}",
                json=updates,
                headers=self.headers
            )
            return response.json()
    
    async def get_trip(self, trip_id: str) -> Optional[Dict[str, Any]]:
        """Get trip details"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.api_url}/trips/{trip_id}",
                headers=self.headers
            )
            if response.status_code == 200:
                return response.json()
            return None
    
    async def notify_status_change(self, trip_id: str, status: str, details: Dict[str, Any]):
        """Notify iTrip® of status changes"""
        payload = {
            'trip_id': trip_id,
            'status': status,
            'updated_at': datetime.utcnow().isoformat(),
            'details': details,
            'source': 'itps-automation'
        }
        
        async with httpx.AsyncClient() as client:
            await client.post(
                f"{self.api_url}/trips/{trip_id}/status",
                json=payload,
                headers=self.headers
            )
```

### 2.2 Configure Webhooks in iTrip®
In your iTrip® admin panel, configure these webhooks:

```json
{
  "webhooks": [
    {
      "event": "trip.created",
      "url": "https://your-itps-instance.com/webhooks/itrip/trip-created",
      "secret": "your-webhook-secret"
    },
    {
      "event": "trip.updated", 
      "url": "https://your-itps-instance.com/webhooks/itrip/trip-updated",
      "secret": "your-webhook-secret"
    },
    {
      "event": "trip.cancelled",
      "url": "https://your-itps-instance.com/webhooks/itrip/trip-cancelled", 
      "secret": "your-webhook-secret"
    }
  ]
}
```

## Step 3: Email-to-iTrip® Bridge

### 3.1 Create Integration Bridge
```python
# app/integrations/email_itrip_bridge.py
from app.integrations.email_service import EmailService, EmailType
from app.integrations.itrip_connector import iTripConnector
from architecture.event_system import Event, EventType

class EmailiTripBridge:
    def __init__(self, email_service: EmailService, itrip_connector: iTripConnector):
        self.email_service = email_service
        self.itrip_connector = itrip_connector
    
    async def process_email_event(self, event: Event):
        """Process email events and sync with iTrip®"""
        
        email_data = event.payload
        email_type = email_data.get('email_type')
        
        if email_type == 'new_trip_request':
            await self._handle_new_trip_request(event)
        elif email_type == 'trip_change':
            await self._handle_trip_change(event)
        elif email_type == 'trip_cancellation':
            await self._handle_trip_cancellation(event)
    
    async def _handle_new_trip_request(self, event: Event):
        """Handle new trip request from email"""
        extracted_data = event.payload.get('extracted_data', {})
        
        # Create trip in iTrip®
        trip_data = {
            'client_email': event.payload.get('sender'),
            'trip_name': f"Charter Request - {datetime.now().strftime('%Y%m%d')}",
            'source': 'email_automation',
            'status': 'quote_requested',
            'extracted_data': extracted_data,
            'original_email': {
                'subject': event.payload.get('subject'),
                'sender': event.payload.get('sender'),
                'received_at': event.timestamp.isoformat()
            }
        }
        
        itrip_response = await self.itrip_connector.create_trip(trip_data)
        
        # Send confirmation email
        await self.email_service.send_email(
            to_address=event.payload.get('sender'),
            subject="Trip Request Received - We're Processing Your Quote",
            body=f"""
Thank you for your charter request.

Trip Reference: {itrip_response.get('trip_id')}

We've automatically:
✅ Created your trip in our system
✅ Started processing permits and quotes
✅ Assigned our best crew and aircraft

You'll receive a detailed quote within 2 hours.

ITPS Operations Team
+1-555-123-ITPS
            """,
            trip_id=itrip_response.get('trip_id')
        )
```

## Step 4: Deployment Configuration

### 4.1 Docker Compose Setup
```yaml
# docker-compose.yml
version: '3.8'
services:
  itps-api:
    build: .
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
      - ITRIP_API_URL=${ITRIP_API_URL}
      - ITRIP_API_KEY=${ITRIP_API_KEY}
      - EMAIL_USERNAME=${EMAIL_USERNAME}
      - EMAIL_PASSWORD=${EMAIL_PASSWORD}
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - redis
  
  email-processor:
    build: .
    command: python -m app.workers.email_worker
    environment:
      - IMAP_SERVER=${IMAP_SERVER}
      - SMTP_SERVER=${SMTP_SERVER}
      - EMAIL_USERNAME=${EMAIL_USERNAME}
      - EMAIL_PASSWORD=${EMAIL_PASSWORD}
    depends_on:
      - redis
      - postgres
  
  postgres:
    image: postgres:15
    environment:
      - POSTGRES_DB=itps_db
      - POSTGRES_USER=itps_user
      - POSTGRES_PASSWORD=secure_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
  
  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

### 4.2 Celery Worker for Email Processing
```python
# app/workers/email_worker.py
from celery import Celery
from app.integrations.email_service import EmailService
from app.integrations.email_itrip_bridge import EmailiTripBridge
from app.integrations.itrip_connector import iTripConnector
import os

# Initialize Celery
celery_app = Celery('email_worker')
celery_app.conf.broker_url = os.getenv('REDIS_URL', 'redis://localhost:6379')
celery_app.conf.result_backend = os.getenv('REDIS_URL', 'redis://localhost:6379')

# Initialize services
email_config = {
    'IMAP_SERVER': os.getenv('IMAP_SERVER'),
    'SMTP_SERVER': os.getenv('SMTP_SERVER'),
    'EMAIL_USERNAME': os.getenv('EMAIL_USERNAME'),
    'EMAIL_PASSWORD': os.getenv('EMAIL_PASSWORD')
}

email_service = EmailService(email_config)
itrip_connector = iTripConnector(
    os.getenv('ITRIP_API_URL'),
    os.getenv('ITRIP_API_KEY')
)
bridge = EmailiTripBridge(email_service, itrip_connector)

@celery_app.task
async def process_emails():
    """Periodic task to check and process emails"""
    events = await email_service._check_inbound_emails()
    for event in events:
        await bridge.process_email_event(event)

# Schedule email checking every 30 seconds
celery_app.conf.beat_schedule = {
    'check-emails': {
        'task': 'app.workers.email_worker.process_emails',
        'schedule': 30.0,  # seconds
    },
}
```

## Step 5: Testing the Integration

### 5.1 Test Email Processing
```python
# test_integration.py
import asyncio
from app.integrations.email_service import EmailService, EmailClassifier

async def test_email_classification():
    classifier = EmailClassifier()
    
    test_email = {
        'subject': 'Charter Request - KJFK to ZBAA',
        'body': 'Need charter for 8 passengers from JFK to Beijing on Dec 15. Trip ID: TEST_001'
    }
    
    email_type, confidence, extracted = classifier.classify_email(
        test_email['subject'], 
        test_email['body']
    )
    
    print(f"Type: {email_type.value}")
    print(f"Confidence: {confidence:.1%}")
    print(f"Extracted: {extracted}")

if __name__ == "__main__":
    asyncio.run(test_email_classification())
```

### 5.2 Test iTrip® Connection
```bash
# Test API connectivity
curl -X GET \
  "https://your-itrip-instance.com/api/health" \
  -H "Authorization: Bearer your-api-key"

# Test webhook endpoint
curl -X POST \
  "https://your-itps-instance.com/webhooks/itrip/trip-created" \
  -H "Content-Type: application/json" \
  -d '{"trip_id": "TEST_001", "status": "created"}'
```

## Step 6: Go Live Checklist

### 6.1 Pre-Deployment
- [ ] Email credentials configured and tested
- [ ] iTrip® API access confirmed
- [ ] Webhook endpoints configured
- [ ] Database migrations completed
- [ ] SSL certificates installed
- [ ] Monitoring and alerts configured

### 6.2 Deployment Steps
1. Deploy ITPS services to production
2. Configure email monitoring service
3. Test email-to-iTrip® flow with sample emails
4. Configure iTrip® webhooks to point to production
5. Monitor logs for successful processing
6. Gradually increase email processing frequency

### 6.3 Monitoring
```python
# Add to your monitoring dashboard
{
  "metrics": [
    "emails_processed_per_hour",
    "classification_accuracy_rate", 
    "itrip_api_response_time",
    "webhook_delivery_success_rate",
    "email_to_trip_creation_time"
  ],
  "alerts": [
    "email_processing_failures > 5%",
    "itrip_api_errors > 1%", 
    "classification_confidence < 80%"
  ]
}
```

## Support and Troubleshooting

### Common Issues:
1. **Email not processing**: Check IMAP credentials and firewall
2. **iTrip® API errors**: Verify API key and endpoint URLs
3. **Classification errors**: Review and retrain email patterns
4. **Webhook failures**: Check endpoint availability and secrets

### Getting Help:
- Check logs: `docker-compose logs email-processor`
- Monitor metrics: Access Prometheus dashboard
- Test connectivity: Use provided test scripts
- Contact support: support@itps.com

---

**You're now ready to connect your email system to iTrip® for full automation!** 🚀
