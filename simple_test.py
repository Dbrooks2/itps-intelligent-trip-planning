#!/usr/bin/env python3
"""Simple test to check API connectivity"""

import requests
import sys

print("=" * 50)
print("🧪 SIMPLE API TEST")
print("=" * 50)

try:
    print("1. Testing API connection...")
    response = requests.get("http://localhost:8000/health")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
    
    print("\n2. Testing trips endpoint...")
    response = requests.get("http://localhost:8000/api/v1/trips")
    print(f"   Status: {response.status_code}")
    trips = response.json()
    print(f"   Number of trips: {len(trips)}")
    
    if len(trips) > 0:
        print(f"   First trip ID: {trips[0].get('trip_id', 'Unknown')}")
    
    print("\n✅ API is working!")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    sys.exit(1)

print("\n🌐 Visit: http://localhost:8000/admin")
