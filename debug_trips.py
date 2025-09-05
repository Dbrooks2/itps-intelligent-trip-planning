import requests
import json

try:
    r = requests.get('http://localhost:8000/api/v1/trips')
    data = r.json()
    
    print(f"Total trips: {len(data['trips'])}")
    print("\nFirst 10 trips:")
    for i, trip in enumerate(data['trips'][:10]):
        print(f"{i+1}. {trip['trip_id']} - Status: '{trip['status']}' - {trip.get('origin_airport', 'N/A')} → {trip.get('destination_airport', 'N/A')}")
    
    # Check status distribution
    statuses = {}
    for trip in data['trips']:
        status = trip['status']
        statuses[status] = statuses.get(status, 0) + 1
    
    print(f"\nStatus distribution:")
    for status, count in statuses.items():
        print(f"  {status}: {count}")
        
except Exception as e:
    print(f"Error: {e}")
