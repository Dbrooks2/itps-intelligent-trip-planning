#!/usr/bin/env python3
"""
Comprehensive Sample Data Creator for ITPS System
Creates realistic aviation data for trips, permits, vendor quotes, and ML scenarios
"""

import requests
import json
import time
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any

# Configuration
API_BASE = "http://localhost:8000"
SAMPLE_SIZE = 25  # Number of trips to create

# Sample data pools
AIRCRAFT_TYPES = [
    "Gulfstream G650", "Bombardier Global 7500", "Cessna Citation X+", 
    "Embraer Phenom 300E", "Hawker 900XP", "Falcon 7X", "King Air 350i",
    "Learjet 75", "Citation CJ4", "Phenom 100EV", "HondaJet Elite S"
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
    {"code": "EGLL", "name": "Heathrow Airport", "city": "London", "country": "GB"},
    {"code": "LFPG", "name": "Charles de Gaulle", "city": "Paris", "country": "FR"},
    {"code": "EDDF", "name": "Frankfurt Airport", "city": "Frankfurt", "country": "DE"},
    {"code": "LIRF", "name": "Leonardo da Vinci", "city": "Rome", "country": "IT"},
    {"code": "LEMD", "name": "Madrid-Barajas", "city": "Madrid", "country": "ES"},
    {"code": "RJTT", "name": "Tokyo Haneda", "city": "Tokyo", "country": "JP"},
    {"code": "VHHH", "name": "Hong Kong International", "city": "Hong Kong", "country": "HK"},
    {"code": "YSSY", "name": "Sydney Kingsford Smith", "city": "Sydney", "country": "AU"},
    {"code": "OMDB", "name": "Dubai International", "city": "Dubai", "country": "AE"},
    {"code": "ZBAA", "name": "Beijing Capital International", "city": "Beijing", "country": "CN"},
]

CLIENT_COMPANIES = [
    "Goldman Sachs", "JPMorgan Chase", "Apple Inc", "Microsoft Corp", 
    "Amazon.com", "Tesla Inc", "Meta Platforms", "Netflix Inc",
    "Berkshire Hathaway", "Johnson & Johnson", "Procter & Gamble",
    "Coca-Cola Company", "Disney Corporation", "Nike Inc", "McDonald's Corp"
]

CLIENT_NAMES = [
    "James Anderson", "Sarah Williams", "Michael Chen", "Emily Rodriguez",
    "David Thompson", "Jessica Kim", "Robert Martinez", "Amanda Johnson",
    "Christopher Lee", "Maria Garcia", "Daniel Brown", "Lisa Davis",
    "Matthew Wilson", "Jennifer Taylor", "Kevin Moore", "Rachel White"
]

TRIP_PURPOSES = [
    "Executive Meeting", "Board Meeting", "Client Presentation", 
    "Conference Attendance", "Site Inspection", "Merger Discussion",
    "Product Launch", "Training Session", "Leisure Travel", "Medical Transport"
]

def create_realistic_email(client_name: str, company: str, origin: Dict, destination: Dict, 
                          aircraft: str, passengers: int, purpose: str) -> str:
    """Generate a realistic email body for trip requests"""
    templates = [
        f"""Dear ITPS Team,

I hope this email finds you well. I'm writing to request charter flight arrangements for an upcoming {purpose.lower()}.

Flight Details:
- Departure: {origin['name']} ({origin['code']})
- Destination: {destination['name']} ({destination['code']})
- Passengers: {passengers} executives
- Preferred Aircraft: {aircraft}
- Company: {company}

We would appreciate quotes from your preferred vendors and assistance with all necessary permits and arrangements.

Please let me know if you need any additional information.

Best regards,
{client_name}
{company}""",

        f"""Hello,

We need to arrange urgent travel for our executive team.

Requirements:
• From: {origin['city']} ({origin['code']})
• To: {destination['city']} ({destination['code']})
• Purpose: {purpose}
• Pax: {passengers}
• Aircraft Type: {aircraft}

This is for {company} and we need this arranged ASAP. Please provide quotes and handle all logistics.

Thanks,
{client_name}""",

        f"""ITPS Aviation Services,

Request for charter flight quotation:

Routing: {origin['code']} → {destination['code']}
Date: Next week (flexible)
Passengers: {passengers}
Purpose: {purpose}
Client: {company}
Contact: {client_name}

Please coordinate with your vendor network and provide competitive quotes. We also need assistance with international permits if applicable.

Regards,
{client_name}"""
    ]
    
    return random.choice(templates)

def wait_for_api():
    """Wait for API to be ready"""
    print("🔄 Waiting for ITPS API to be ready...")
    max_attempts = 30
    for attempt in range(max_attempts):
        try:
            response = requests.get(f"{API_BASE}/health", timeout=5)
            if response.status_code == 200:
                print("✅ API is ready!")
                return True
        except requests.exceptions.RequestException:
            pass
        
        if attempt < max_attempts - 1:
            print(f"⏳ Attempt {attempt + 1}/{max_attempts} - API not ready, waiting...")
            time.sleep(2)
    
    print("❌ API failed to start after 60 seconds")
    return False

def create_trip_via_email(trip_data: Dict[str, Any]) -> str:
    """Create a trip by simulating an email"""
    print(f"📧 Creating trip via email: {trip_data['origin']['code']} → {trip_data['destination']['code']}")
    
    email_body = create_realistic_email(
        trip_data['client_name'],
        trip_data['company'],
        trip_data['origin'],
        trip_data['destination'],
        trip_data['aircraft_type'],
        trip_data['passenger_count'],
        trip_data['purpose']
    )
    
    email_data = {
        "subject": f"Charter Flight Request - {trip_data['origin']['code']} to {trip_data['destination']['code']}",
        "body": email_body,
        "sender": f"{trip_data['client_name'].lower().replace(' ', '.')}@{trip_data['company'].lower().replace(' ', '').replace('.', '').replace(',', '')}.com"
    }
    
    try:
        response = requests.post(f"{API_BASE}/api/v1/email/process", json=email_data, timeout=10)
        if response.status_code == 200:
            result = response.json()
            if result.get('auto_created_trip'):
                trip_id = result['auto_created_trip']['trip_id']
                print(f"✅ Trip created via email: {trip_id}")
                return trip_id
        print(f"⚠️  Email processing didn't create trip: {response.status_code}")
    except Exception as e:
        print(f"❌ Failed to process email: {e}")
    
    return None

def create_direct_trip(trip_data: Dict[str, Any]) -> str:
    """Create a trip directly via API"""
    print(f"🛩️  Creating direct trip: {trip_data['origin']['code']} → {trip_data['destination']['code']}")
    
    api_trip_data = {
        "client_email": f"{trip_data['client_name'].lower().replace(' ', '.')}@{trip_data['company'].lower().replace(' ', '').replace('.', '').replace(',', '')}.com",
        "trip_name": f"{trip_data['company']} - {trip_data['purpose']}",
        "aircraft_type": trip_data['aircraft_type'],
        "passenger_count": trip_data['passenger_count'],
        "origin_airport": trip_data['origin']['code'],
        "destination_airport": trip_data['destination']['code']
    }
    
    try:
        response = requests.post(f"{API_BASE}/api/v1/trips", json=api_trip_data, timeout=10)
        if response.status_code == 200:
            result = response.json()
            trip_id = result.get('trip_id')
            print(f"✅ Direct trip created: {trip_id}")
            return trip_id
        else:
            print(f"❌ Failed to create trip: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Failed to create direct trip: {e}")
    
    return None

def generate_sample_trips() -> List[Dict[str, Any]]:
    """Generate realistic sample trip data"""
    trips = []
    
    for i in range(SAMPLE_SIZE):
        origin = random.choice(AIRPORTS)
        destination = random.choice([a for a in AIRPORTS if a != origin])
        
        # Create more realistic passenger counts based on aircraft
        aircraft = random.choice(AIRCRAFT_TYPES)
        if "King Air" in aircraft or "HondaJet" in aircraft:
            passengers = random.randint(2, 6)
        elif "Citation" in aircraft or "Phenom" in aircraft:
            passengers = random.randint(4, 8)
        elif "Global" in aircraft or "G650" in aircraft:
            passengers = random.randint(8, 14)
        else:
            passengers = random.randint(3, 10)
        
        trip_data = {
            "origin": origin,
            "destination": destination,
            "aircraft_type": aircraft,
            "passenger_count": passengers,
            "client_name": random.choice(CLIENT_NAMES),
            "company": random.choice(CLIENT_COMPANIES),
            "purpose": random.choice(TRIP_PURPOSES)
        }
        trips.append(trip_data)
    
    return trips

def test_ml_endpoints():
    """Test ML endpoints with sample data"""
    print("\n🧠 Testing ML endpoints...")
    
    # Test demand forecast
    try:
        response = requests.get(f"{API_BASE}/api/v1/ml/demand/forecast?days_ahead=7", timeout=10)
        if response.status_code == 200:
            print("✅ Demand forecast endpoint working")
        else:
            print(f"⚠️  Demand forecast endpoint returned: {response.status_code}")
    except Exception as e:
        print(f"❌ Demand forecast endpoint failed: {e}")
    
    # Test pricing prediction
    try:
        params = {
            "vendor_type": "ground_transport",
            "airport": "KJFK",
            "passenger_count": 6,
            "aircraft_type": "Citation CJ4"
        }
        response = requests.get(f"{API_BASE}/api/v1/ml/pricing/predict", params=params, timeout=10)
        if response.status_code == 200:
            print("✅ Pricing prediction endpoint working")
        else:
            print(f"⚠️  Pricing prediction endpoint returned: {response.status_code}")
    except Exception as e:
        print(f"❌ Pricing prediction endpoint failed: {e}")
    
    # Test ML dashboard
    try:
        response = requests.get(f"{API_BASE}/api/v1/ml/dashboard", timeout=10)
        if response.status_code == 200:
            print("✅ ML dashboard endpoint working")
        else:
            print(f"⚠️  ML dashboard endpoint returned: {response.status_code}")
    except Exception as e:
        print(f"❌ ML dashboard endpoint failed: {e}")

def main():
    """Main execution function"""
    print("🚁 ITPS Comprehensive Sample Data Creator")
    print("=" * 50)
    
    if not wait_for_api():
        return
    
    print(f"\n📊 Generating {SAMPLE_SIZE} sample trips...")
    sample_trips = generate_sample_trips()
    
    created_trips = []
    email_trips = 0
    direct_trips = 0
    
    for i, trip_data in enumerate(sample_trips, 1):
        print(f"\n[{i}/{SAMPLE_SIZE}] Processing trip...")
        
        # Randomly choose between email and direct creation (60% email, 40% direct)
        if random.random() < 0.6:
            trip_id = create_trip_via_email(trip_data)
            if trip_id:
                email_trips += 1
                created_trips.append(trip_id)
        else:
            trip_id = create_direct_trip(trip_data)
            if trip_id:
                direct_trips += 1
                created_trips.append(trip_id)
        
        # Small delay to avoid overwhelming the API
        time.sleep(0.5)
    
    print(f"\n📈 Sample Data Creation Summary:")
    print(f"✅ Total trips created: {len(created_trips)}")
    print(f"📧 Created via email: {email_trips}")
    print(f"🛩️  Created directly: {direct_trips}")
    
    if created_trips:
        print(f"\n🎯 Sample trip IDs: {', '.join(created_trips[:5])}{'...' if len(created_trips) > 5 else ''}")
    
    # Test ML endpoints
    test_ml_endpoints()
    
    print(f"\n🎉 Sample data creation complete!")
    print(f"🌐 View your dashboard at: http://localhost:3001/dashboard")
    print(f"🔧 View API admin at: http://localhost:8000/admin")
    print(f"📚 View API docs at: http://localhost:8000/docs")

if __name__ == "__main__":
    main()
