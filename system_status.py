"""
ITPS System Status - Quick overview of your system
"""
import asyncio
import httpx
from datetime import datetime

async def show_system_status():
    """Show complete system status in an easy-to-read format."""
    
    print("="*70)
    print("🚀 ITPS SYSTEM STATUS DASHBOARD")
    print(f"   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            
            # Check system health
            print("\n🔍 SYSTEM HEALTH CHECK")
            print("-" * 30)
            try:
                health_response = await client.get("http://localhost:8000/health")
                if health_response.status_code == 200:
                    health = health_response.json()
                    print("✅ API Server: HEALTHY")
                    print(f"   Uptime: {health.get('timestamp', 'Unknown')}")
                    
                    services = health.get('services', {})
                    for service, status in services.items():
                        status_icon = "✅" if status else "❌"
                        service_name = service.replace('_', ' ').title()
                        print(f"   {status_icon} {service_name}: {'ENABLED' if status else 'DISABLED'}")
                        
                    config = health.get('configuration', {})
                    print(f"\n📧 Email: {config.get('email_username', 'Not configured')}")
                    print(f"🏢 Company: {config.get('company_name', 'Not configured')}")
                    print(f"🗄️ Database: {config.get('database_type', 'Unknown')}")
                    
                else:
                    print(f"❌ API Server: ERROR ({health_response.status_code})")
            except Exception as e:
                print(f"❌ API Server: UNREACHABLE ({e})")
                return
            
            # Get metrics
            print("\n📊 SYSTEM METRICS")
            print("-" * 30)
            try:
                metrics_response = await client.get("http://localhost:8000/metrics")
                if metrics_response.status_code == 200:
                    metrics = metrics_response.json()
                    
                    trips = metrics.get('trips', {})
                    permits = metrics.get('permits', {})
                    vendors = metrics.get('vendors', {})
                    financial = metrics.get('financial', {})
                    comms = metrics.get('communications', {})
                    
                    print(f"🛩️  Active Trips: {trips.get('active', 0)}")
                    print(f"📋 Permits: {permits.get('applications', 0)} applied, {permits.get('approved', 0)} approved")
                    print(f"💰 Vendor Quotes: {vendors.get('quote_requests', 0)} requested, {vendors.get('quotes_received', 0)} received")
                    print(f"💳 Financial: ${financial.get('total_processed', 0):,.2f} processed")
                    print(f"📧 Communications: {comms.get('trip_packs', 0)} trip packs, {comms.get('change_memos', 0)} change memos")
                    
            except Exception as e:
                print(f"❌ Metrics unavailable: {e}")
            
            # Get recent trips
            print("\n🛩️  RECENT TRIPS")
            print("-" * 30)
            try:
                trips_response = await client.get("http://localhost:8000/api/v1/trips")
                if trips_response.status_code == 200:
                    trips_data = trips_response.json()
                    trips = trips_data.get('trips', [])
                    
                    if trips:
                        # Sort by creation time (most recent first)
                        trips.sort(key=lambda x: x.get('created_at', ''), reverse=True)
                        
                        for trip in trips[:5]:  # Show last 5 trips
                            trip_name = trip.get('trip_name', 'Unknown')[:40]
                            trip_id = trip.get('trip_id', 'Unknown')
                            aircraft = trip.get('aircraft_type', 'Unknown')[:20]
                            passengers = trip.get('passenger_count', 0)
                            status = trip.get('status', 'unknown').upper()
                            
                            status_icon = "✅" if status == "CREATED" else "⚠️"
                            
                            print(f"{status_icon} {trip_name}")
                            print(f"   ID: {trip_id} | {aircraft} | {passengers} pax | {status}")
                    else:
                        print("📭 No trips found")
                        print("   Send an email to testsetcape@gmail.com to create trips!")
                        
            except Exception as e:
                print(f"❌ Trips data unavailable: {e}")
            
            # Show quick actions
            print(f"\n🔗 QUICK LINKS")
            print("-" * 30)
            print(f"🌐 Admin Panel: http://localhost:8000/admin")
            print(f"📊 System Metrics: http://localhost:8000/metrics")
            print(f"📖 API Documentation: http://localhost:8000/docs")
            print(f"🔍 Health Check: http://localhost:8000/health")
            
            print(f"\n📧 EMAIL INTEGRATION")
            print("-" * 30)
            print(f"📨 Send emails to: testsetcape@gmail.com")
            print(f"📝 Example subject: 'Charter Request - Miami to Atlanta'")
            print(f"📄 Example body: 'Need charter for 6 passengers on Dec 20'")
            print(f"⚡ Processing: Automatic (30-second intervals)")
            
            print(f"\n🎯 SYSTEM COMMANDS")
            print("-" * 30)
            print(f"📊 View trips: python view_trips.py")
            print(f"🔍 System status: python system_status.py")
            print(f"📧 Check email: python check_email.py")
            print(f"🎭 Create test data: python create_test_scenarios.py")
            
    except Exception as e:
        print(f"❌ System check failed: {e}")

if __name__ == "__main__":
    asyncio.run(show_system_status())
