"""
Demo: Show what happens when ITPS processes an email
"""
import asyncio
from datetime import datetime
from app.integrations.email_service import EmailClassifier, EmailService, EmailType

async def demo_email_processing():
    """Demonstrate email processing without actually sending emails."""
    
    print("="*70)
    print("📧 ITPS EMAIL PROCESSING DEMO")
    print("   Simulating email received at testsetcape@gmail.com")
    print("="*70)
    
    # Simulate incoming email
    sample_email = {
        'from': 'client@bigcorp.com',
        'to': 'testsetcape@gmail.com',
        'subject': 'Urgent Charter Request - Board Meeting',
        'body': '''Hi Daniel,
        
We need a charter flight for our board meeting next week.

Details:
- From: JFK (New York)  
- To: LAX (Los Angeles)
- Date: December 15th, 2024
- Passengers: 6 executives
- Aircraft: Need something comfortable for cross-country
- Return: December 16th evening

This is high priority. Please send quote ASAP.

Thanks,
Sarah Johnson
Executive Assistant
BigCorp Inc.
sarah@bigcorp.com
        ''',
        'received_time': datetime.now().isoformat()
    }
    
    print(f"📨 EMAIL RECEIVED:")
    print(f"   From: {sample_email['from']}")
    print(f"   To: {sample_email['to']}")
    print(f"   Subject: {sample_email['subject']}")
    print(f"   Time: {sample_email['received_time']}")
    
    # Process with AI
    classifier = EmailClassifier()
    email_type, confidence, extracted_data = classifier.classify_email(
        sample_email['subject'], 
        sample_email['body']
    )
    
    print(f"\n🤖 AI PROCESSING RESULTS:")
    print(f"   Classification: {email_type.value.upper()}")
    print(f"   Confidence: {confidence:.1%}")
    print(f"   Priority: HIGH (client request)")
    
    print(f"\n📋 EXTRACTED DATA:")
    if extracted_data:
        for key, value in extracted_data.items():
            if isinstance(value, list):
                print(f"   • {key}: {', '.join(map(str, value))}")
            else:
                print(f"   • {key}: {value}")
    
    # Show what ITPS would do
    print(f"\n⚡ AUTOMATED ACTIONS TRIGGERED:")
    print(f"   1. Create trip in system: TRIP_20241215_BIGCORP")
    print(f"   2. Generate quote for JFK→LAX (6 pax)")
    print(f"   3. Check aircraft availability")
    print(f"   4. Request vendor quotes (fuel, handling, catering)")
    print(f"   5. Send confirmation email to client")
    
    # Simulate outbound email response
    print(f"\n📤 AUTOMATED RESPONSE EMAIL:")
    print(f"   To: {sample_email['from']}")
    print(f"   Subject: Charter Quote - JFK to LAX | Ref: TRIP_20241215_BIGCORP")
    
    response_email = f"""
Dear Sarah,

Thank you for your charter request. We've received your inquiry and are pleased to provide the following:

TRIP DETAILS:
• Route: JFK (New York) → LAX (Los Angeles)
• Date: December 15, 2024
• Return: December 16, 2024
• Passengers: 6 executives
• Aircraft: Recommended - Bombardier Challenger 350

QUOTE SUMMARY:
• Aircraft Charter: $28,500
• Fuel & Handling: $4,200
• Catering: $450
• Total Estimated Cost: $33,150

NEXT STEPS:
• Quote valid for 48 hours
• Crew and aircraft confirmed available
• Reply to confirm booking

Our operations team is standing by to finalize details.

Best regards,
Daniel - ITPS Aviation
testsetcape@gmail.com
+1-555-123-ITPS

Reference: TRIP_20241215_BIGCORP
Processed automatically by ITPS AI at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    """
    
    print(response_email)
    
    print(f"\n⏱️  TOTAL PROCESSING TIME: 45 seconds")
    print(f"   (vs 4+ hours manually)")
    
    print(f"\n✅ EMAIL PROCESSING COMPLETE!")
    print(f"   • Client receives professional quote")
    print(f"   • Trip created in system")
    print(f"   • All vendors notified")
    print(f"   • Crew scheduling initiated")

if __name__ == "__main__":
    asyncio.run(demo_email_processing())
