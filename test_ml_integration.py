#!/usr/bin/env python3
"""
Test script to demonstrate ML integration in ITPS system.
"""
import asyncio
import json
import requests
from datetime import datetime

def test_ml_email_classification():
    """Test ML email classification endpoint."""
    print("=" * 60)
    print("🧪 TESTING ML EMAIL CLASSIFICATION")
    print("=" * 60)
    
    # Test email data
    test_emails = [
        {
            "subject": "Charter Request - 8 passengers DFW to LAX tomorrow",
            "body": """
            Hi,
            
            We need to book a charter flight ASAP for our CEO and 7 executives.
            
            Details:
            - 8 passengers total
            - Departure: Dallas (DFW) 
            - Arrival: Los Angeles (LAX)
            - Date: Tomorrow morning, ideally 9 AM departure
            - Aircraft: Prefer Gulfstream G650 or similar large cabin jet
            - Budget: Up to $45,000
            
            This is time-sensitive for a board meeting.
            
            Thanks,
            John Smith
            """,
            "sender": "john.smith@company.com"
        },
        {
            "subject": "URGENT: Change flight time for Trip #12345",
            "body": "Need to move departure from 2 PM to 4 PM due to meeting delay.",
            "sender": "operations@client.com"
        },
        {
            "subject": "Invoice #INV-2024-001 - Ground Handling Services",
            "body": "Please find attached invoice for ground handling services at LAX.",
            "sender": "billing@atlanticaviation.com"
        }
    ]
    
    for i, email in enumerate(test_emails, 1):
        print(f"\n📧 Test Email {i}:")
        print(f"Subject: {email['subject']}")
        
        try:
            response = requests.post(
                "http://localhost:8000/api/v1/email/process",
                json=email,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Classification: {result['classification']['primary_type']}")
                print(f"   Confidence: {result['classification']['confidence']:.2f}")
                print(f"   Routing: {result['classification']['routing_queue']}")
                
                if result.get('auto_created_trip'):
                    print(f"   🤖 Auto-created trip: {result['auto_created_trip']['trip_id']}")
            else:
                print(f"❌ Error: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Request failed: {e}")

def test_ml_pricing_prediction():
    """Test ML pricing prediction endpoint."""
    print("\n" + "=" * 60)
    print("💰 TESTING ML PRICING PREDICTION")
    print("=" * 60)
    
    # Test pricing scenarios
    test_scenarios = [
        {
            "vendor_type": "ground_handling",
            "airport": "KDFW",
            "passenger_count": 8,
            "aircraft_type": "Gulfstream G650"
        },
        {
            "vendor_type": "fuel",
            "airport": "KLAX",
            "passenger_count": 6,
            "aircraft_type": "Citation Longitude"
        },
        {
            "vendor_type": "catering",
            "airport": "KJFK",
            "passenger_count": 12,
            "aircraft_type": "Embraer Phenom 300"
        }
    ]
    
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n💡 Pricing Scenario {i}:")
        print(f"Service: {scenario['vendor_type']}")
        print(f"Airport: {scenario['airport']}")
        print(f"Passengers: {scenario['passenger_count']}")
        print(f"Aircraft: {scenario['aircraft_type']}")
        
        try:
            response = requests.get(
                "http://localhost:8000/api/v1/ml/pricing/predict",
                params=scenario,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                prediction = result['prediction']
                print(f"✅ Predicted Price: ${prediction['predicted_price']:,.2f}")
                print(f"   Confidence: {prediction['confidence_score']:.2f}")
                print(f"   Range: ${prediction['confidence_lower']:,.2f} - ${prediction['confidence_upper']:,.2f}")
            else:
                print(f"❌ Error: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Request failed: {e}")

def test_ml_demand_forecast():
    """Test ML demand forecasting endpoint."""
    print("\n" + "=" * 60)
    print("📈 TESTING ML DEMAND FORECASTING")
    print("=" * 60)
    
    try:
        response = requests.get(
            "http://localhost:8000/api/v1/ml/demand/forecast",
            params={"days_ahead": 7, "route": "KDFW-KLAX"},
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            forecasts = result['forecasts']
            
            print(f"📊 7-Day Demand Forecast for {result.get('route', 'All Routes')}:")
            print("-" * 50)
            
            for forecast in forecasts[:5]:  # Show first 5 days
                date = datetime.fromisoformat(forecast['date']).strftime('%Y-%m-%d')
                print(f"{date}: {forecast['predicted_bookings']:.1f} bookings "
                      f"({forecast['demand_category']}) - "
                      f"Pricing: {forecast['pricing_multiplier']}x")
            
            total_demand = sum(f['predicted_bookings'] for f in forecasts)
            print(f"\n✅ Total 7-day demand: {total_demand:.1f} bookings")
            
        else:
            print(f"❌ Error: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Request failed: {e}")

def test_ml_dashboard():
    """Test ML dashboard endpoint."""
    print("\n" + "=" * 60)
    print("📊 TESTING ML DASHBOARD")
    print("=" * 60)
    
    try:
        response = requests.get(
            "http://localhost:8000/api/v1/ml/dashboard",
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get('ml_enabled'):
                print("✅ ML Dashboard Data:")
                
                # Demand insights
                demand = result['demand_insights']
                print(f"\n📈 Demand Insights:")
                print(f"   Next 7 days total: {demand['next_7_days_total']} bookings")
                print(f"   Daily average: {demand['daily_average']} bookings")
                print(f"   Peak demand days: {demand['peak_demand_days']}")
                
                # ML performance
                perf = result['ml_performance']
                print(f"\n🎯 ML Performance:")
                print(f"   Email classification: {perf['email_classification_accuracy']:.0%}")
                print(f"   Pricing prediction: {perf['pricing_prediction_confidence']:.0%}")
                print(f"   Demand forecast: {perf['demand_forecast_accuracy']:.0%}")
                
                # Cost optimization
                cost = result['cost_optimization']
                print(f"\n💰 Cost Optimization:")
                print(f"   Potential monthly savings: ${cost['potential_monthly_savings']:,}")
                print(f"   Pricing optimization: {'✅' if cost['pricing_optimization_active'] else '❌'}")
                
                # Recent activity
                activity = result['recent_activity']
                print(f"\n📊 Recent Activity:")
                print(f"   Emails processed today: {activity['emails_processed_today']}")
                print(f"   Predictions made today: {activity['predictions_made_today']}")
                print(f"   Auto-created trips: {activity['auto_created_trips']}")
                
            else:
                print("❌ ML components not enabled")
                
        else:
            print(f"❌ Error: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Request failed: {e}")

def test_api_health():
    """Test that the API is running."""
    print("=" * 60)
    print("🏥 TESTING API HEALTH")
    print("=" * 60)
    
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ API Status: {result['status']}")
            print(f"   Timestamp: {result['timestamp']}")
            
            services = result.get('services', {})
            print(f"   Services:")
            for service, status in services.items():
                status_icon = "✅" if status else "❌"
                print(f"     {status_icon} {service}: {'OK' if status else 'ERROR'}")
            
            return True
        else:
            print(f"❌ API not healthy: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ API not reachable: {e}")
        return False

def main():
    """Run all ML integration tests."""
    print("🤖 ITPS ML INTEGRATION TEST SUITE")
    print("=" * 60)
    print(f"Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Check API health first
    if not test_api_health():
        print("\n❌ API is not running. Please start the ITPS system first:")
        print("   docker-compose up -d")
        print("   or")
        print("   python app/main.py")
        return
    
    # Run ML tests
    test_ml_email_classification()
    test_ml_pricing_prediction()
    test_ml_demand_forecast()
    test_ml_dashboard()
    
    print("\n" + "=" * 60)
    print("🎉 ML INTEGRATION TEST COMPLETE")
    print("=" * 60)
    print("\n✨ Key Benefits Demonstrated:")
    print("   📧 Smart email classification with auto-trip creation")
    print("   💰 Intelligent pricing predictions with confidence scores")
    print("   📈 Demand forecasting for resource optimization")
    print("   📊 Comprehensive ML dashboard with insights")
    print("\n🌐 View the enhanced admin panel: http://localhost:8000/admin")
    print("📖 Explore ML APIs: http://localhost:8000/docs")

if __name__ == "__main__":
    main()
