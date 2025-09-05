#!/usr/bin/env python3
"""
Send Test Flight Data to ITPS System
Creates additional realistic aviation trip scenarios
"""

import requests
import json
import time
import random
from datetime import datetime, timedelta

API_BASE = "http://localhost:8000"

# Premium aircraft for VIP flights
PREMIUM_AIRCRAFT = [
    "Gulfstream G650ER", "Bombardier Global 7500", "Dassault Falcon 8X",
    "Cessna Citation Longitude", "Embraer Legacy 650", "Hawker 4000",
    "Gulfstream G550", "Bombardier Challenger 350", "Dassault Falcon 7X"
]

# High-profile routes
VIP_ROUTES = [
    {"from": "KJFK", "to": "EGLL", "route": "New York → London"},
    {"from": "KLAX", "to": "RJTT", "route": "Los Angeles → Tokyo"},
    {"from": "KMIA", "to": "SBGR", "route": "Miami → São Paulo"},
    {"from": "KSFO", "to": "VHHH", "route": "San Francisco → Hong Kong"},
    {"from": "KORD", "to": "LFPG", "route": "Chicago → Paris"},
    {"from": "KBOS", "to": "LIRF", "route": "Boston → Rome"},
    {"from": "KIAH", "to": "OMDB", "route": "Houston → Dubai"},
    {"from": "KSEA", "to": "EDDF", "route": "Seattle → Frankfurt"},
    {"from": "KDEN", "to": "ZBAA", "route": "Denver → Beijing"},
    {"from": "KATL", "to": "WSSS", "route": "Atlanta → Singapore"}
]

# Executive companies
EXECUTIVE_CLIENTS = [
    "Fortune 500 CEO", "Tech Startup Founder", "Investment Bank Executive",
    "Pharmaceutical VP", "Aerospace Director", "Energy Company President",
    "Media Mogul", "Real Estate Tycoon", "Venture Capital Partner",
    "Entertainment Executive", "Automotive CEO", "Fashion House Director"
]

# Trip purposes for executives
EXECUTIVE_PURPOSES = [
    "Board Meeting", "Investor Presentation", "Merger Negotiation",
    "Product Launch Event", "Strategic Partnership", "Acquisition Due Diligence",
    "IPO Roadshow", "International Expansion", "Crisis Management",
    "Awards Ceremony", "Industry Conference", "Shareholder Meeting"
]

def create_vip_flight_email(route, aircraft, passengers, client, purpose):
    """Create a VIP flight request email"""
    templates = [
        f"""URGENT - Executive Travel Request

Dear ITPS Aviation,

We require immediate charter arrangements for our executive team.

FLIGHT DETAILS:
• Route: {route['route']}
• Departure: {route['from']} 
• Arrival: {route['to']}
• Aircraft: {aircraft} (or equivalent)
• Passengers: {passengers} executives + security
• Purpose: {purpose}
• Client: {client}
• Priority: HIGHEST

Please provide your best aircraft and crew. Cost is secondary to quality and reliability.

Confidential handling required.

Executive Assistant
Private Aviation Services""",

        f"""Charter Flight - Executive Level

Hello ITPS Team,

Requesting premium charter service:

FROM: {route['from']} 
TO: {route['to']}
AIRCRAFT: {aircraft}
PAX: {passengers}
CLIENT: {client}
PURPOSE: {purpose}

This is a high-visibility flight requiring:
- Experienced crew
- Catering service
- Ground transportation
- Customs handling

Please expedite.

Best regards,
Corporate Travel""",

        f"""CONFIDENTIAL - Executive Transport

ITPS Aviation Services,

Urgent charter request for {client}.

• Routing: {route['route']}
• Aircraft Type: {aircraft}
• Passenger Count: {passengers}
• Mission: {purpose}
• Security Level: High
• Catering: Premium required

Full discretion expected. Please confirm availability immediately.

Private Aviation Coordinator"""
    ]
    
    return random.choice(templates)

def send_vip_flight_request():
    """Send a VIP flight request"""
    route = random.choice(VIP_ROUTES)
    aircraft = random.choice(PREMIUM_AIRCRAFT)
    passengers = random.randint(3, 8)  # Executive groups
    client = random.choice(EXECUTIVE_CLIENTS)
    purpose = random.choice(EXECUTIVE_PURPOSES)
    
    email_body = create_vip_flight_email(route, aircraft, passengers, client, purpose)
    
    # Create professional email address
    client_parts = client.lower().replace(' ', '.').replace(',', '')
    domain = random.choice(['executive.com', 'corporate.net', 'vip-aviation.com', 'private-jet.org'])
    sender_email = f"{client_parts}@{domain}"
    
    subject = f"URGENT: Executive Charter {route['from']}-{route['to']} - {client}"
    
    email_data = {
        "subject": subject,
        "body": email_body,
        "sender": sender_email
    }
    
    try:
        response = requests.post(f"{API_BASE}/api/v1/email/process", json=email_data, timeout=10)
        if response.status_code == 200:
            result = response.json()
            if result.get('auto_created_trip'):
                trip_id = result['auto_created_trip']['trip_id']
                print(f"✈️  VIP Flight: {trip_id} - {route['route']} ({aircraft})")
                return True
            else:
                print(f"📧 Email processed: {route['route']}")
                return True
        else:
            print(f"❌ Failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def create_direct_flight(route, aircraft, passengers, client, purpose):
    """Create a flight directly via API"""
    trip_data = {
        "client_email": f"{client.lower().replace(' ', '.')}@executive.com",
        "trip_name": f"{client} - {purpose}",
        "aircraft_type": aircraft,
        "passenger_count": passengers,
        "origin_airport": route['from'],
        "destination_airport": route['to']
    }
    
    try:
        response = requests.post(f"{API_BASE}/api/v1/trips", json=trip_data, timeout=10)
        if response.status_code == 200:
            result = response.json()
            trip_id = result.get('trip_id')
            print(f"🛩️  Direct Trip: {trip_id} - {route['route']} ({aircraft})")
            return True
        else:
            print(f"❌ Failed direct trip: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Direct trip error: {e}")
        return False

def main():
    """Send test flight data"""
    print("✈️  ITPS Test Flight Data Generator")
    print("=" * 50)
    
    # Check API
    try:
        response = requests.get(f"{API_BASE}/health", timeout=5)
        if response.status_code != 200:
            print("❌ API not healthy!")
            return
        print("✅ API is healthy")
    except Exception as e:
        print(f"❌ Cannot connect to API: {e}")
        return
    
    print("\n🚁 Sending 15 VIP flight requests...")
    
    successful = 0
    
    for i in range(1, 16):
        print(f"\n[{i}/15] Creating VIP flight...")
        
        route = random.choice(VIP_ROUTES)
        aircraft = random.choice(PREMIUM_AIRCRAFT)
        passengers = random.randint(3, 8)
        client = random.choice(EXECUTIVE_CLIENTS)
        purpose = random.choice(EXECUTIVE_PURPOSES)
        
        # 70% email, 30% direct
        if random.random() < 0.7:
            success = send_vip_flight_request()
        else:
            success = create_direct_flight(route, aircraft, passengers, client, purpose)
        
        if success:
            successful += 1
        
        time.sleep(0.3)  # Small delay
    
    print(f"\n🎉 Test flight data complete!")
    print(f"✅ Successful: {successful}/15")
    print(f"\n🌐 Check your dashboard: http://localhost:3001/dashboard")
    print(f"📊 Total trips should now be much higher!")

if __name__ == "__main__":
    main()
