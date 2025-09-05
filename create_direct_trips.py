#!/usr/bin/env python3
"""
Create Direct Trips for ITPS Dashboard
Since ML is disabled, create trips directly via API instead of emails
"""

import requests
import json
import time
import random
from datetime import datetime, timedelta

API_BASE = "http://localhost:8000"

# Comprehensive flight data
ROUTES = [
    {"from": "KJFK", "to": "EGLL", "route": "New York → London"},
    {"from": "KLAX", "to": "RJTT", "route": "Los Angeles → Tokyo"},
    {"from": "KMIA", "to": "SBGR", "route": "Miami → São Paulo"},
    {"from": "KSFO", "to": "VHHH", "route": "San Francisco → Hong Kong"},
    {"from": "KORD", "to": "LFPG", "route": "Chicago → Paris"},
    {"from": "KBOS", "to": "LIRF", "route": "Boston → Rome"},
    {"from": "KIAH", "to": "OMDB", "route": "Houston → Dubai"},
    {"from": "KSEA", "to": "EDDF", "route": "Seattle → Frankfurt"},
    {"from": "KDEN", "to": "ZBAA", "route": "Denver → Beijing"},
    {"from": "KATL", "to": "WSSS", "route": "Atlanta → Singapore"},
    {"from": "KDFW", "to": "LEMD", "route": "Dallas → Madrid"},
    {"from": "KPHX", "to": "EHAM", "route": "Phoenix → Amsterdam"},
    {"from": "KLAS", "to": "LSZH", "route": "Las Vegas → Zurich"},
    {"from": "KMSP", "to": "LOWW", "route": "Minneapolis → Vienna"},
    {"from": "KBWI", "to": "RKSI", "route": "Baltimore → Seoul"},
    # Domestic US routes
    {"from": "KJFK", "to": "KLAX", "route": "New York → Los Angeles"},
    {"from": "KORD", "to": "KMIA", "route": "Chicago → Miami"},
    {"from": "KSFO", "to": "KBOS", "route": "San Francisco → Boston"},
    {"from": "KDEN", "to": "KSEA", "route": "Denver → Seattle"},
    {"from": "KATL", "to": "KLAS", "route": "Atlanta → Las Vegas"},
    # European routes
    {"from": "EGLL", "to": "LFPG", "route": "London → Paris"},
    {"from": "EDDF", "to": "LIRF", "route": "Frankfurt → Rome"},
    {"from": "LEMD", "to": "EHAM", "route": "Madrid → Amsterdam"},
    # Asian routes
    {"from": "RJTT", "to": "VHHH", "route": "Tokyo → Hong Kong"},
    {"from": "ZBAA", "to": "WSSS", "route": "Beijing → Singapore"},
]

AIRCRAFT_TYPES = [
    "Gulfstream G650", "Bombardier Global 7500", "Cessna Citation X+", 
    "Embraer Phenom 300E", "Hawker 900XP", "Falcon 7X", "King Air 350i",
    "Learjet 75", "Citation CJ4", "Phenom 100EV", "HondaJet Elite S",
    "Citation Sovereign", "Hawker 400XP", "Beechcraft Premier", "TBM 940",
    "Pilatus PC-12", "Citation Mustang", "Eclipse 550", "Cirrus Vision Jet",
    "Gulfstream G280", "Falcon 2000", "Citation Excel", "Learjet 60"
]

COMPANIES = [
    "Goldman Sachs", "JPMorgan Chase", "Apple Inc", "Microsoft Corp", 
    "Amazon.com", "Tesla Inc", "Meta Platforms", "Netflix Inc",
    "Berkshire Hathaway", "Johnson & Johnson", "Procter & Gamble",
    "Coca-Cola Company", "Disney Corporation", "Nike Inc", "McDonald's Corp",
    "Walmart Inc", "Exxon Mobil", "Bank of America", "Wells Fargo",
    "Chevron Corporation", "UnitedHealth Group", "Alphabet Inc", "Intel Corp",
    "IBM Corporation", "Oracle Corporation", "Salesforce Inc", "Adobe Inc"
]

TRIP_PURPOSES = [
    "Executive Meeting", "Board Meeting", "Client Presentation", "Conference Attendance",
    "Site Inspection", "Merger Discussion", "Product Launch", "Training Session",
    "Investor Relations", "Due Diligence", "Contract Negotiation", "Team Building",
    "Awards Ceremony", "Trade Show", "Research Visit", "Facility Tour",
    "Strategic Planning", "Partnership Meeting", "Acquisition Review", "Sales Presentation"
]

def create_direct_trip():
    """Create a trip directly via API"""
    route = random.choice(ROUTES)
    aircraft = random.choice(AIRCRAFT_TYPES)
    company = random.choice(COMPANIES)
    purpose = random.choice(TRIP_PURPOSES)
    
    # Realistic passenger counts based on aircraft type
    if any(x in aircraft for x in ["King Air", "HondaJet", "TBM", "PC-12", "Eclipse", "Cirrus"]):
        passengers = random.randint(2, 6)
    elif any(x in aircraft for x in ["Citation", "Phenom", "Learjet", "Hawker", "Premier"]):
        passengers = random.randint(4, 9)
    elif any(x in aircraft for x in ["Global", "G650", "G280", "Falcon"]):
        passengers = random.randint(8, 14)
    else:
        passengers = random.randint(3, 10)
    
    trip_data = {
        "client_email": f"executive@{company.lower().replace(' ', '').replace('.', '').replace(',', '')}.com",
        "trip_name": f"{company} - {purpose}",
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
            print(f"✈️  {trip_id}: {route['route']} ({aircraft}, {passengers} pax)")
            return True
        else:
            print(f"❌ Failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    """Create 50 direct trips"""
    print("🛩️  ITPS Direct Trip Creator")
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
    
    print(f"\n🚁 Creating 50 direct trips...")
    
    successful = 0
    
    for i in range(1, 51):
        print(f"\n[{i}/50] Creating trip...")
        
        success = create_direct_trip()
        if success:
            successful += 1
        
        time.sleep(0.1)  # Small delay
        
        # Progress update every 10 trips
        if i % 10 == 0:
            print(f"\n📊 Progress: {i}/50 trips ({successful} successful)")
    
    print(f"\n🎉 Direct trip creation complete!")
    print(f"✅ Successful: {successful}/50")
    print(f"\n🌐 Check your dashboard: http://localhost:3001/dashboard")
    print(f"📊 You should now have {successful + 9} total trips!")

if __name__ == "__main__":
    main()
