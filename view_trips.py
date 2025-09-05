"""
Pretty Trip Viewer - Display ITPS trips in a readable format
"""
import asyncio
import httpx
from datetime import datetime
import json

async def view_trips_formatted():
    """Display trips in a nice, readable format."""
    
    print("="*80)
    print("✈️  ITPS TRIP MANAGEMENT DASHBOARD")
    print("   Current Active Trips")
    print("="*80)
    
    try:
        async with httpx.AsyncClient() as client:
            # Get trips data
            response = await client.get("http://localhost:8000/api/v1/trips")
            
            if response.status_code == 200:
                data = response.json()
                trips = data.get('trips', [])
                
                if not trips:
                    print("\n📭 No active trips found.")
                    print("   Create trips by sending emails to testsetcape@gmail.com")
                    print("   Or visit: http://localhost:8000/admin")
                    return
                
                print(f"\n📊 SUMMARY: {len(trips)} Active Trips")
                print("-" * 50)
                
                # Group trips by priority/type
                vip_trips = []
                urgent_trips = []
                normal_trips = []
                
                for trip in trips:
                    priority = trip.get('priority', 'NORMAL')
                    if priority == 'HIGH' or 'VIP' in trip.get('trip_name', '').upper() or 'CEO' in trip.get('trip_name', '').upper():
                        vip_trips.append(trip)
                    elif priority == 'URGENT' or 'URGENT' in trip.get('trip_name', '').upper() or 'MEDICAL' in trip.get('trip_name', '').upper():
                        urgent_trips.append(trip)
                    else:
                        normal_trips.append(trip)
                
                # Display by priority
                if urgent_trips:
                    print(f"\n🚨 URGENT TRIPS ({len(urgent_trips)})")
                    for trip in urgent_trips:
                        display_trip(trip, "🚨")
                
                if vip_trips:
                    print(f"\n⭐ VIP/HIGH PRIORITY TRIPS ({len(vip_trips)})")
                    for trip in vip_trips:
                        display_trip(trip, "⭐")
                
                if normal_trips:
                    print(f"\n✈️  REGULAR TRIPS ({len(normal_trips)})")
                    for trip in normal_trips:
                        display_trip(trip, "✈️")
                
                # Get system metrics
                metrics_response = await client.get("http://localhost:8000/metrics")
                if metrics_response.status_code == 200:
                    metrics = metrics_response.json()
                    
                    print(f"\n📈 SYSTEM METRICS")
                    print("-" * 30)
                    print(f"Active Trips: {metrics['trips']['active']}")
                    print(f"Permits Processed: {metrics['permits']['applications']}")
                    print(f"Permits Approved: {metrics['permits']['approved']}")
                    print(f"Vendor Quotes: {metrics['vendors']['quote_requests']}")
                    print(f"Quotes Received: {metrics['vendors']['quotes_received']}")
                    print(f"Total Financial: ${metrics['financial']['total_processed']:,.2f}")
                
                print(f"\n🌐 ADMIN PANEL: http://localhost:8000/admin")
                print(f"📊 FULL METRICS: http://localhost:8000/metrics")
                
            else:
                print(f"❌ Error accessing trips: {response.status_code}")
                
    except Exception as e:
        print(f"❌ Error: {e}")
        print("Make sure your ITPS system is running on http://localhost:8000")

def display_trip(trip, icon):
    """Display a single trip in a nice format."""
    
    trip_id = trip.get('trip_id', 'Unknown')
    trip_name = trip.get('trip_name', 'Unknown Trip')
    aircraft = trip.get('aircraft_type', 'Unknown Aircraft')
    passengers = trip.get('passenger_count', 0)
    status = trip.get('status', 'unknown').upper()
    client_email = trip.get('client_email', 'No email')
    legs = trip.get('legs', [])
    created = trip.get('created_at', '')
    
    # Format creation time
    if created:
        try:
            created_dt = datetime.fromisoformat(created.replace('Z', '+00:00'))
            created_str = created_dt.strftime('%Y-%m-%d %H:%M')
        except:
            created_str = created[:19] if len(created) > 19 else created
    else:
        created_str = 'Unknown'
    
    print(f"\n{icon} {trip_name}")
    print(f"    ID: {trip_id}")
    print(f"    Aircraft: {aircraft}")
    print(f"    Passengers: {passengers}")
    print(f"    Status: {status}")
    print(f"    Client: {client_email}")
    print(f"    Created: {created_str}")
    
    if legs:
        print(f"    Route:")
        for i, leg in enumerate(legs, 1):
            origin = leg.get('origin', 'Unknown')
            destination = leg.get('destination', 'Unknown')
            departure = leg.get('scheduled_departure', '')
            
            # Format departure time
            if departure:
                try:
                    dep_dt = datetime.fromisoformat(departure.replace('Z', '+00:00'))
                    dep_str = dep_dt.strftime('%m/%d %H:%M')
                except:
                    dep_str = departure[:16] if len(departure) > 16 else departure
            else:
                dep_str = 'TBD'
            
            print(f"      Leg {i}: {origin} → {destination} ({dep_str})")
    
    # Add notes if available
    notes = trip.get('notes', '')
    if notes:
        print(f"    Notes: {notes[:80]}{'...' if len(notes) > 80 else ''}")

if __name__ == "__main__":
    asyncio.run(view_trips_formatted())
