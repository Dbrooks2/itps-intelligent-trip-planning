"""
Create various test scenarios to show different ITPS capabilities
"""
import asyncio
from datetime import datetime, timedelta
import json

# Import the API client
import httpx

async def create_test_scenarios():
    """Create various test trips to demonstrate different ITPS capabilities."""
    
    print("="*70)
    print("🚀 CREATING TEST SCENARIOS FOR ITPS DEMO")
    print("   Simulating different types of client requests")
    print("="*70)
    
    # Different types of trips that would come from various emails
    test_scenarios = [
        {
            "scenario": "VIP Executive Trip",
            "email_subject": "Urgent: CEO Trip to London - Board Meeting",
            "trip_data": {
                "trip_name": "CEO Executive Trip - London Board Meeting",
                "client_email": "executive.assistant@fortune500.com",
                "aircraft_type": "Gulfstream G650",
                "passenger_count": 8,
                "priority": "HIGH",
                "legs": [
                    {
                        "origin": "KJFK",
                        "destination": "EGLL",  # London Heathrow
                        "scheduled_departure": (datetime.now() + timedelta(days=7)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(days=7, hours=8)).isoformat()
                    },
                    {
                        "origin": "EGLL",
                        "destination": "KJFK",
                        "scheduled_departure": (datetime.now() + timedelta(days=10)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(days=10, hours=8)).isoformat()
                    }
                ],
                "notes": "VIP client - requires premium catering, ground transport, customs facilitation",
                "source": "email_automation"
            }
        },
        {
            "scenario": "Medical Emergency Flight",
            "email_subject": "URGENT: Medical Evacuation Flight Needed",
            "trip_data": {
                "trip_name": "Medical Evacuation - Miami to Houston",
                "client_email": "dispatch@medicalevac.com",
                "aircraft_type": "King Air 350 (Medical Config)",
                "passenger_count": 2,
                "priority": "URGENT",
                "legs": [
                    {
                        "origin": "KMIA",
                        "destination": "KIAH",  # Miami to Houston
                        "scheduled_departure": (datetime.now() + timedelta(hours=4)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(hours=6, minutes=30)).isoformat()
                    }
                ],
                "notes": "Medical emergency - patient transport, medical equipment onboard, priority handling required",
                "source": "email_automation"
            }
        },
        {
            "scenario": "Multi-City Business Tour",
            "email_subject": "Sales Team Multi-City Tour - 5 Cities in 3 Days",
            "trip_data": {
                "trip_name": "Sales Team Multi-City Roadshow",
                "client_email": "sales.ops@techcorp.com", 
                "aircraft_type": "Citation Longitude",
                "passenger_count": 6,
                "priority": "NORMAL",
                "legs": [
                    {
                        "origin": "KORD",  # Chicago
                        "destination": "KDFW",  # Dallas
                        "scheduled_departure": (datetime.now() + timedelta(days=5)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(days=5, hours=2)).isoformat()
                    },
                    {
                        "origin": "KDFW",
                        "destination": "KPHX",  # Phoenix
                        "scheduled_departure": (datetime.now() + timedelta(days=5, hours=8)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(days=5, hours=10)).isoformat()
                    },
                    {
                        "origin": "KPHX",
                        "destination": "KLAX",  # Los Angeles
                        "scheduled_departure": (datetime.now() + timedelta(days=6, hours=6)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(days=6, hours=8)).isoformat()
                    },
                    {
                        "origin": "KLAX",
                        "destination": "KSFO",  # San Francisco
                        "scheduled_departure": (datetime.now() + timedelta(days=6, hours=14)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(days=6, hours=15, minutes=30)).isoformat()
                    },
                    {
                        "origin": "KSFO",
                        "destination": "KORD",  # Back to Chicago
                        "scheduled_departure": (datetime.now() + timedelta(days=7, hours=18)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(days=8, hours=2)).isoformat()
                    }
                ],
                "notes": "Multi-city sales tour - tight schedule, ground transport needed at each stop",
                "source": "email_automation"
            }
        },
        {
            "scenario": "International Cargo Flight",
            "email_subject": "Time-Sensitive Cargo: Auto Parts to Mexico",
            "trip_data": {
                "trip_name": "Cargo Charter - Auto Parts to Mexico",
                "client_email": "logistics@autoparts.com",
                "aircraft_type": "ATR 72-600F (Freighter)",
                "passenger_count": 2,  # Crew only
                "priority": "NORMAL",
                "legs": [
                    {
                        "origin": "KDET",  # Detroit
                        "destination": "MMTO",  # Toluca, Mexico
                        "scheduled_departure": (datetime.now() + timedelta(days=3)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(days=3, hours=5)).isoformat()
                    }
                ],
                "notes": "Cargo flight - auto parts shipment, customs documentation required, no passengers",
                "source": "email_automation"
            }
        },
        {
            "scenario": "Wedding Charter",
            "email_subject": "Wedding Party Charter - Napa Valley",
            "trip_data": {
                "trip_name": "Wedding Charter - Napa Valley Celebration",
                "client_email": "wedding.planner@luxuryevents.com",
                "aircraft_type": "Embraer Phenom 300",
                "passenger_count": 9,
                "priority": "NORMAL",
                "legs": [
                    {
                        "origin": "KLAX",
                        "destination": "KAPC",  # Napa County Airport
                        "scheduled_departure": (datetime.now() + timedelta(days=14)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(days=14, hours=1, minutes=30)).isoformat()
                    },
                    {
                        "origin": "KAPC",
                        "destination": "KLAX",
                        "scheduled_departure": (datetime.now() + timedelta(days=16)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(days=16, hours=1, minutes=30)).isoformat()
                    }
                ],
                "notes": "Wedding party charter - premium catering, champagne service, ground transport to vineyard",
                "source": "email_automation"
            }
        },
        {
            "scenario": "Sports Team Charter",
            "email_subject": "Basketball Team Charter - Away Games",
            "trip_data": {
                "trip_name": "Basketball Team Charter - Road Trip",
                "client_email": "team.manager@collegebasketball.edu",
                "aircraft_type": "Boeing 737-700 (Charter Config)",
                "passenger_count": 35,
                "priority": "NORMAL",
                "legs": [
                    {
                        "origin": "KORD",
                        "destination": "KMSP",  # Chicago to Minneapolis
                        "scheduled_departure": (datetime.now() + timedelta(days=12)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(days=12, hours=1, minutes=15)).isoformat()
                    },
                    {
                        "origin": "KMSP",
                        "destination": "KORD",
                        "scheduled_departure": (datetime.now() + timedelta(days=13)).isoformat(),
                        "scheduled_arrival": (datetime.now() + timedelta(days=13, hours=1, minutes=15)).isoformat()
                    }
                ],
                "notes": "College basketball team - large group, equipment transport, team meals",
                "source": "email_automation"
            }
        }
    ]
    
    print(f"\n📧 CREATING {len(test_scenarios)} DIFFERENT TRIP SCENARIOS...")
    
    async with httpx.AsyncClient() as client:
        created_trips = []
        
        for i, scenario in enumerate(test_scenarios, 1):
            print(f"\n{i}. Creating: {scenario['scenario']}")
            print(f"   Email Subject: {scenario['email_subject']}")
            print(f"   Aircraft: {scenario['trip_data']['aircraft_type']}")
            print(f"   Passengers: {scenario['trip_data']['passenger_count']}")
            print(f"   Legs: {len(scenario['trip_data']['legs'])}")
            
            try:
                response = await client.post(
                    "http://localhost:8000/api/v1/trips",
                    json=scenario['trip_data'],
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    result = response.json()
                    created_trips.append(result)
                    print(f"   ✅ Created: {result['trip_id']}")
                    print(f"      Events Generated: {result['events_generated']}")
                    print(f"      Permits: {result['permits_identified']}")
                    print(f"      Vendor Quotes: {result['vendor_quotes_requested']}")
                else:
                    print(f"   ❌ Failed: {response.status_code}")
                    
            except Exception as e:
                print(f"   ❌ Error: {e}")
    
    print(f"\n✅ CREATED {len(created_trips)} TEST SCENARIOS!")
    print(f"\n🌐 VIEW IN ADMIN PANEL:")
    print(f"   http://localhost:8000/admin")
    print(f"\n📊 SYSTEM METRICS:")
    print(f"   http://localhost:8000/metrics")
    print(f"\n🎯 WHAT YOU'LL SEE:")
    print(f"   • {len(created_trips)} active trips with different priorities")
    print(f"   • Multiple aircraft types (jets, turboprops, airliners)")
    print(f"   • Various passenger counts (2 to 35 people)")
    print(f"   • Different route complexities (simple to multi-city)")
    print(f"   • International permits automatically identified")
    print(f"   • Vendor quotes for all services")
    print(f"   • Color-coded status badges")
    print(f"   • Real-time automation in action!")
    
    print(f"\n🔄 REFRESH YOUR ADMIN PANEL TO SEE ALL THE NEW DATA!")
    print(f"   The page auto-refreshes every 30 seconds")

if __name__ == "__main__":
    asyncio.run(create_test_scenarios())
