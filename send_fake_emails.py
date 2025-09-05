#!/usr/bin/env python3
"""
Send 100 Fake Emails to ITPS System
Creates realistic aviation trip request emails to populate the dashboard
"""

import requests
import json
import time
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any

# Configuration
API_BASE = "http://localhost:8000"
EMAIL_COUNT = 100

# Expanded sample data pools
AIRCRAFT_TYPES = [
    "Gulfstream G650", "Bombardier Global 7500", "Cessna Citation X+", 
    "Embraer Phenom 300E", "Hawker 900XP", "Falcon 7X", "King Air 350i",
    "Learjet 75", "Citation CJ4", "Phenom 100EV", "HondaJet Elite S",
    "Citation Sovereign", "Hawker 400XP", "Beechcraft Premier", "TBM 940",
    "Pilatus PC-12", "Citation Mustang", "Eclipse 550", "Cirrus Vision Jet",
    "Gulfstream G280", "Falcon 2000", "Citation Excel", "Learjet 60",
    "King Air 250", "Cessna Caravan", "Piper Meridian", "Daher Kodiak"
]

AIRPORTS = [
    {"code": "KJFK", "name": "John F. Kennedy International", "city": "New York", "country": "US"},
    {"code": "KLAX", "name": "Los Angeles International", "city": "Los Angeles", "country": "US"},
    {"code": "KORD", "name": "O'Hare International", "city": "Chicago", "country": "US"},
    {"code": "KIAH", "name": "George Bush Intercontinental", "city": "Houston", "country": "US"},
    {"code": "KPHX", "name": "Phoenix Sky Harbor", "city": "Phoenix", "country": "US"},
    {"code": "KMIA", "name": "Miami International", "city": "Miami", "country": "US"},
    {"code": "KLAS", "name": "McCarran International", "city": "Las Vegas", "country": "US"},
    {"code": "KSEA", "name": "Seattle-Tacoma International", "city": "Seattle", "country": "US"},
    {"code": "KBOS", "name": "Logan International", "city": "Boston", "country": "US"},
    {"code": "KATL", "name": "Hartsfield-Jackson Atlanta", "city": "Atlanta", "country": "US"},
    {"code": "KDEN", "name": "Denver International", "city": "Denver", "country": "US"},
    {"code": "KDFW", "name": "Dallas/Fort Worth International", "city": "Dallas", "country": "US"},
    {"code": "KSFO", "name": "San Francisco International", "city": "San Francisco", "country": "US"},
    {"code": "KMSP", "name": "Minneapolis-St. Paul International", "city": "Minneapolis", "country": "US"},
    {"code": "KBWI", "name": "Baltimore/Washington International", "city": "Baltimore", "country": "US"},
    {"code": "EGLL", "name": "Heathrow Airport", "city": "London", "country": "GB"},
    {"code": "LFPG", "name": "Charles de Gaulle", "city": "Paris", "country": "FR"},
    {"code": "EDDF", "name": "Frankfurt Airport", "city": "Frankfurt", "country": "DE"},
    {"code": "LIRF", "name": "Leonardo da Vinci", "city": "Rome", "country": "IT"},
    {"code": "LEMD", "name": "Madrid-Barajas", "city": "Madrid", "country": "ES"},
    {"code": "EHAM", "name": "Amsterdam Airport Schiphol", "city": "Amsterdam", "country": "NL"},
    {"code": "LSZH", "name": "Zurich Airport", "city": "Zurich", "country": "CH"},
    {"code": "LOWW", "name": "Vienna International Airport", "city": "Vienna", "country": "AT"},
    {"code": "RJTT", "name": "Tokyo Haneda", "city": "Tokyo", "country": "JP"},
    {"code": "VHHH", "name": "Hong Kong International", "city": "Hong Kong", "country": "HK"},
    {"code": "YSSY", "name": "Sydney Kingsford Smith", "city": "Sydney", "country": "AU"},
    {"code": "OMDB", "name": "Dubai International", "city": "Dubai", "country": "AE"},
    {"code": "ZBAA", "name": "Beijing Capital International", "city": "Beijing", "country": "CN"},
    {"code": "WSSS", "name": "Singapore Changi Airport", "city": "Singapore", "country": "SG"},
    {"code": "RKSI", "name": "Seoul Incheon International", "city": "Seoul", "country": "KR"},
]

CLIENT_COMPANIES = [
    "Goldman Sachs", "JPMorgan Chase", "Apple Inc", "Microsoft Corp", 
    "Amazon.com", "Tesla Inc", "Meta Platforms", "Netflix Inc",
    "Berkshire Hathaway", "Johnson & Johnson", "Procter & Gamble",
    "Coca-Cola Company", "Disney Corporation", "Nike Inc", "McDonald's Corp",
    "Walmart Inc", "Exxon Mobil", "Bank of America", "Wells Fargo",
    "Chevron Corporation", "UnitedHealth Group", "Alphabet Inc", "Intel Corp",
    "IBM Corporation", "Oracle Corporation", "Salesforce Inc", "Adobe Inc",
    "PayPal Holdings", "Mastercard Inc", "Visa Inc", "American Express",
    "Pfizer Inc", "Merck & Co", "AbbVie Inc", "Bristol Myers Squibb",
    "Eli Lilly", "Moderna Inc", "Novartis AG", "Roche Holding",
    "Boeing Company", "Lockheed Martin", "General Electric", "Caterpillar Inc",
    "3M Company", "Honeywell International", "Raytheon Technologies", "Northrop Grumman"
]

FIRST_NAMES = [
    "James", "Sarah", "Michael", "Emily", "David", "Jessica", "Robert", "Amanda",
    "Christopher", "Maria", "Daniel", "Lisa", "Matthew", "Jennifer", "Kevin", "Rachel",
    "Brian", "Michelle", "Andrew", "Laura", "John", "Ashley", "Mark", "Nicole",
    "Steven", "Elizabeth", "Paul", "Stephanie", "Joshua", "Rebecca", "Kenneth", "Amy",
    "Ryan", "Kimberly", "Thomas", "Angela", "Charles", "Melissa", "William", "Brenda"
]

LAST_NAMES = [
    "Anderson", "Williams", "Chen", "Rodriguez", "Thompson", "Kim", "Martinez", "Johnson",
    "Lee", "Garcia", "Brown", "Davis", "Wilson", "Taylor", "Moore", "White",
    "Harris", "Clark", "Lewis", "Robinson", "Walker", "Hall", "Allen", "Young",
    "King", "Wright", "Lopez", "Hill", "Scott", "Green", "Adams", "Baker",
    "Gonzalez", "Nelson", "Carter", "Mitchell", "Perez", "Roberts", "Turner", "Phillips"
]

TRIP_PURPOSES = [
    "Executive Meeting", "Board Meeting", "Client Presentation", "Conference Attendance",
    "Site Inspection", "Merger Discussion", "Product Launch", "Training Session",
    "Leisure Travel", "Medical Transport", "Emergency Meeting", "Investor Relations",
    "Due Diligence", "Contract Negotiation", "Team Building", "Awards Ceremony",
    "Trade Show", "Research Visit", "Facility Tour", "Strategic Planning",
    "Partnership Meeting", "Acquisition Review", "Compliance Audit", "Sales Presentation",
    "Technology Demo", "Cultural Event", "Charity Gala", "Speaking Engagement"
]

EMAIL_TEMPLATES = [
    """Dear ITPS Team,

I hope this email finds you well. I'm writing to request charter flight arrangements for an upcoming {purpose}.

Flight Details:
- Departure: {origin_name} ({origin_code})
- Destination: {destination_name} ({destination_code})
- Passengers: {passengers} executives
- Preferred Aircraft: {aircraft}
- Company: {company}
- Date: {date}

We would appreciate quotes from your preferred vendors and assistance with all necessary permits and arrangements.

Please let me know if you need any additional information.

Best regards,
{client_name}
{company}""",

    """Hello ITPS,

We need to arrange urgent travel for our executive team.

Requirements:
• From: {origin_city} ({origin_code})
• To: {destination_city} ({destination_code})
• Purpose: {purpose}
• Pax: {passengers}
• Aircraft Type: {aircraft}
• Departure: {date}

This is for {company} and we need this arranged ASAP. Please provide quotes and handle all logistics.

Thanks,
{client_name}""",

    """ITPS Aviation Services,

Request for charter flight quotation:

Routing: {origin_code} → {destination_code}
Date: {date}
Passengers: {passengers}
Purpose: {purpose}
Client: {company}
Contact: {client_name}

Please coordinate with your vendor network and provide competitive quotes. We also need assistance with international permits if applicable.

Regards,
{client_name}""",

    """Hi there,

Can you help us with a charter flight?

We're flying from {origin_city} to {destination_city} for a {purpose}. Need space for {passengers} people on a {aircraft}.

Company: {company}
Traveler: {client_name}
When: {date}

Let me know what you can do!

{client_name}""",

    """Good morning,

{company} requires immediate charter flight services.

DETAILS:
Origin: {origin_name}
Destination: {destination_name} 
Passengers: {passengers}
Aircraft: {aircraft}
Purpose: {purpose}
Date: {date}

Please expedite this request and provide comprehensive quotes including ground transportation and catering.

{client_name}
Executive Assistant
{company}""",

    """ITPS Team,

Urgent flight request for {company} executive travel.

FROM: {origin_code} - {origin_city}
TO: {destination_code} - {destination_city}
PAX: {passengers}
AIRCRAFT: {aircraft}
REASON: {purpose}
DATE: {date}

Need full service including permits, catering, and ground transport. Budget is flexible for quality service.

Contact: {client_name}

Thank you."""
]

def generate_fake_email_data() -> Dict[str, Any]:
    """Generate realistic fake email data"""
    origin = random.choice(AIRPORTS)
    destination = random.choice([a for a in AIRPORTS if a != origin])
    
    # Create realistic passenger counts based on aircraft
    aircraft = random.choice(AIRCRAFT_TYPES)
    if any(x in aircraft for x in ["King Air", "HondaJet", "TBM", "PC-12", "Caravan", "Meridian", "Kodiak"]):
        passengers = random.randint(2, 6)
    elif any(x in aircraft for x in ["Citation", "Phenom", "Learjet", "Hawker", "Premier", "Eclipse"]):
        passengers = random.randint(4, 9)
    elif any(x in aircraft for x in ["Global", "G650", "G280", "Falcon"]):
        passengers = random.randint(8, 16)
    else:
        passengers = random.randint(3, 12)
    
    client_name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
    company = random.choice(CLIENT_COMPANIES)
    purpose = random.choice(TRIP_PURPOSES)
    
    # Generate a date within the next 30 days
    future_date = datetime.now() + timedelta(days=random.randint(1, 30))
    date_str = future_date.strftime("%B %d, %Y")
    
    # Choose random email template
    template = random.choice(EMAIL_TEMPLATES)
    
    email_body = template.format(
        purpose=purpose.lower(),
        origin_name=origin['name'],
        origin_code=origin['code'],
        origin_city=origin['city'],
        destination_name=destination['name'],
        destination_code=destination['code'],
        destination_city=destination['city'],
        passengers=passengers,
        aircraft=aircraft,
        company=company,
        client_name=client_name,
        date=date_str
    )
    
    # Generate realistic email address
    first_part = client_name.lower().replace(' ', '.')
    company_domain = company.lower().replace(' ', '').replace('.', '').replace(',', '').replace('&', 'and')
    sender_email = f"{first_part}@{company_domain}.com"
    
    subject_templates = [
        f"Charter Flight Request - {origin['code']} to {destination['code']}",
        f"Urgent: Executive Travel {origin['city']} → {destination['city']}",
        f"{company} - Flight Arrangements Needed",
        f"Private Jet Charter - {purpose}",
        f"ASAP: {origin['code']}-{destination['code']} Charter",
        f"Executive Transport Request - {company}",
        f"Charter Quote Request: {passengers} passengers",
        f"Flight Booking: {origin['city']} to {destination['city']}"
    ]
    
    return {
        "subject": random.choice(subject_templates),
        "body": email_body,
        "sender": sender_email
    }

def send_fake_email(email_data: Dict[str, Any], email_num: int) -> bool:
    """Send a single fake email to the API"""
    try:
        response = requests.post(f"{API_BASE}/api/v1/email/process", json=email_data, timeout=10)
        if response.status_code == 200:
            result = response.json()
            if result.get('auto_created_trip'):
                trip_id = result['auto_created_trip']['trip_id']
                print(f"✅ Email {email_num}: Created trip {trip_id}")
                return True
            else:
                print(f"📧 Email {email_num}: Processed (no trip created)")
                return True
        else:
            print(f"❌ Email {email_num}: Failed ({response.status_code})")
            return False
    except Exception as e:
        print(f"❌ Email {email_num}: Error - {e}")
        return False

def main():
    """Send 100 fake emails"""
    print("📧 ITPS Fake Email Generator")
    print("=" * 50)
    print(f"Sending {EMAIL_COUNT} fake emails...")
    
    # Check API health
    try:
        response = requests.get(f"{API_BASE}/health", timeout=5)
        if response.status_code != 200:
            print("❌ API not healthy!")
            return
        print("✅ API is healthy, starting email flood...")
    except Exception as e:
        print(f"❌ Cannot connect to API: {e}")
        return
    
    successful_emails = 0
    created_trips = 0
    
    for i in range(1, EMAIL_COUNT + 1):
        print(f"\n[{i}/{EMAIL_COUNT}] Generating email...")
        
        email_data = generate_fake_email_data()
        
        # Show email preview for first few
        if i <= 3:
            print(f"📧 From: {email_data['sender']}")
            print(f"📧 Subject: {email_data['subject']}")
            print(f"📧 Preview: {email_data['body'][:100]}...")
        
        success = send_fake_email(email_data, i)
        if success:
            successful_emails += 1
        
        # Small delay to avoid overwhelming the API
        time.sleep(0.2)
        
        # Progress update every 10 emails
        if i % 10 == 0:
            print(f"\n📊 Progress: {i}/{EMAIL_COUNT} emails sent ({successful_emails} successful)")
    
    print(f"\n🎉 Email flood complete!")
    print(f"📧 Total emails sent: {EMAIL_COUNT}")
    print(f"✅ Successful: {successful_emails}")
    print(f"❌ Failed: {EMAIL_COUNT - successful_emails}")
    print(f"\n🌐 Check your dashboard: http://localhost:3001/dashboard")
    print(f"📊 View trips: http://localhost:8000/admin")

if __name__ == "__main__":
    main()
