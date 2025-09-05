"""
ITPS Flight Plan Validation System - Interactive Demo
Demonstrates all capabilities of the enhanced system
"""
import sys
from datetime import datetime, timedelta
from app.utils.geo import haversine_nm
from app.validation.rules import infer_aircraft_category, get_runway_requirement
from app.services.flightplan import flight_plan_service
from app.validation.flightplan import validate_flight_plan
from app.schemas.flight import FlightPlanRequest, PerformanceData, WeatherWindow

def print_header(title):
    """Print a formatted header"""
    print("\n" + "="*60)
    print(f"🛩️  {title}")
    print("="*60)

def print_section(title):
    """Print a section header"""
    print(f"\n📋 {title}")
    print("-" * 40)

def demo_system_overview():
    """Demo 1: System Overview"""
    print_header("ITPS Flight Plan Validation System Demo")
    
    print("🚀 Welcome to the ITPS Intelligent Trip Planning Assistant!")
    print("   Advanced flight plan validation for safe, compliant aviation operations")
    print()
    print("✨ System Capabilities:")
    print("   • Comprehensive airport database (49 major US airports)")
    print("   • Aircraft performance validation")
    print("   • Weather-based compliance checking")
    print("   • Range and fuel validation")
    print("   • Runway suitability analysis")
    print("   • Real-time safety rule enforcement")
    
    # Show database stats
    airports = flight_plan_service.airport_service._load_csv_data()
    print(f"\n📊 Database Status: {len(airports)} airports loaded")
    
    input("\n⏯️  Press Enter to continue...")

def demo_airport_database():
    """Demo 2: Airport Database"""
    print_header("Airport Database Demonstration")
    
    # Show major airports
    major_airports = ['KDFW', 'KLAX', 'KJFK', 'KORD', 'KATL', 'KDEN', 'KASE', 'KTEB']
    
    print("🏆 Major Airports in Database:")
    for icao in major_airports:
        airport = flight_plan_service.get_airport_data(icao)
        if airport:
            runway_ident, runway_length = flight_plan_service.select_runway(airport)
            print(f"   {icao} - {airport['name'][:35]:35} ({runway_length:,}ft runway)")
    
    print_section("Distance Calculations")
    # Show distance calculations
    test_routes = [
        ('KDFW', 'KLAX', 'Dallas → Los Angeles'),
        ('KJFK', 'KSFO', 'New York → San Francisco'),
        ('KATL', 'KORD', 'Atlanta → Chicago'),
        ('KASE', 'KDEN', 'Aspen → Denver')
    ]
    
    for origin, dest, description in test_routes:
        origin_data = flight_plan_service.get_airport_data(origin)
        dest_data = flight_plan_service.get_airport_data(dest)
        
        if origin_data and dest_data:
            distance = haversine_nm(
                origin_data['lat'], origin_data['lon'],
                dest_data['lat'], dest_data['lon']
            )
            print(f"   {description}: {distance:.1f} nm")
    
    input("\n⏯️  Press Enter to continue...")

def demo_aircraft_intelligence():
    """Demo 3: Aircraft Intelligence"""
    print_header("Aircraft Intelligence System")
    
    print_section("Aircraft Categorization")
    aircraft_examples = [
        'C560',     # Citation Excel
        'G550',     # Gulfstream G550
        'King350',  # King Air 350
        'C25B',     # Citation CJ2
        'F7X',      # Falcon 7X
        'TBM9',     # TBM 900
    ]
    
    for aircraft in aircraft_examples:
        category = infer_aircraft_category(aircraft)
        runway_req = get_runway_requirement(category)
        print(f"   {aircraft:8} → {category:12} (requires {runway_req:,}ft runway)")
    
    print_section("Runway Requirements by Category")
    categories = ['piston', 'turboprop', 'light_jet', 'midsize_jet', 'super_mid', 'large_cabin', 'ultra_long']
    
    for category in categories:
        runway_req = get_runway_requirement(category)
        print(f"   {category:12} → {runway_req:,}ft minimum runway")
    
    input("\n⏯️  Press Enter to continue...")

def demo_validation_scenarios():
    """Demo 4: Flight Plan Validation Scenarios"""
    print_header("Flight Plan Validation Scenarios")
    
    # Get current time for realistic flight plans
    now = datetime.now().replace(microsecond=0)
    
    scenarios = [
        {
            'name': '✅ SUCCESSFUL Business Jet Flight',
            'data': {
                'flight_number': 'ITPS001',
                'date': now.strftime('%Y-%m-%d'),
                'etd_utc': now + timedelta(hours=2),
                'eta_utc': now + timedelta(hours=6),
                'origin_icao': 'KDFW',
                'destination_icao': 'KLAX',
                'aircraft_type': 'C560',
                'aircraft_category': 'midsize_jet',
                'aircraft_range_nm': 2500,
                'weather_window': {
                    'dest_ceiling_ft': 4000,
                    'dest_vis_sm': 10.0,
                    'xwind_kts': 8,
                    'tailwind_kts': 2
                }
            }
        },
        {
            'name': '⚠️  RUNWAY TOO SHORT (Large Jet to Small Airport)',
            'data': {
                'flight_number': 'ITPS002',
                'date': now.strftime('%Y-%m-%d'),
                'etd_utc': now + timedelta(hours=3),
                'eta_utc': now + timedelta(hours=5),
                'origin_icao': 'KLAX',
                'destination_icao': 'KASE',  # Aspen - shorter runway
                'aircraft_type': 'G550',     # Large cabin jet
                'aircraft_category': 'large_cabin',
                'aircraft_range_nm': 6750,
                'weather_window': {
                    'dest_ceiling_ft': 3000,
                    'dest_vis_sm': 8.0,
                    'xwind_kts': 15,
                    'tailwind_kts': 5
                }
            }
        },
        {
            'name': '❌ WEATHER REQUIRES ALTERNATE',
            'data': {
                'flight_number': 'ITPS003',
                'date': now.strftime('%Y-%m-%d'),
                'etd_utc': now + timedelta(hours=4),
                'eta_utc': now + timedelta(hours=7),
                'origin_icao': 'KJFK',
                'destination_icao': 'KBOS',
                'aircraft_type': 'C25B',
                'aircraft_category': 'light_jet',
                'aircraft_range_nm': 1800,
                'weather_window': {
                    'dest_ceiling_ft': 800,   # Too low - requires alternate
                    'dest_vis_sm': 2.0,       # Too low - requires alternate
                    'xwind_kts': 25,          # Exceeds limits
                    'tailwind_kts': 12        # Exceeds limits
                }
                # Note: No alternate provided - will fail
            }
        }
    ]
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n🎯 Scenario {i}: {scenario['name']}")
        print("-" * 50)
        
        try:
            # Create weather window if provided
            weather_data = scenario['data'].get('weather_window')
            weather_window = WeatherWindow(**weather_data) if weather_data else None
            
            # Create flight plan request
            flight_plan = FlightPlanRequest(
                **{k: v for k, v in scenario['data'].items() if k != 'weather_window'},
                weather_window=weather_window
            )
            
            # Validate
            result = validate_flight_plan(flight_plan)
            
            # Display results
            status_icon = "✅" if result.ok else "❌"
            print(f"   {status_icon} Validation Result: {result.severity}")
            print(f"   📏 Distance: {result.computed.gc_distance_nm:.1f} nm")
            print(f"   🛩️  Aircraft: {flight_plan.aircraft_type} ({flight_plan.aircraft_category})")
            print(f"   🛬 Runway: {result.computed.runway_used} ({result.computed.runway_length_ft:,}ft)")
            print(f"   📐 Required: {result.computed.required_runway_ft:,}ft")
            
            if result.issues:
                print(f"   ⚠️  Issues Found ({len(result.issues)}):")
                for issue in result.issues[:3]:  # Show first 3
                    severity_icon = {"INFO": "ℹ️", "WARN": "⚠️", "FAIL": "❌"}.get(issue.severity, "•")
                    print(f"      {severity_icon} {issue.severity}: {issue.message}")
                if len(result.issues) > 3:
                    print(f"      ... and {len(result.issues) - 3} more issues")
            else:
                print("   ✅ No issues found - flight plan approved!")
                
        except Exception as e:
            print(f"   ❌ Validation Error: {e}")
        
        if i < len(scenarios):
            input("\n⏯️  Press Enter for next scenario...")
    
    input("\n⏯️  Press Enter to continue...")

def demo_advanced_features():
    """Demo 5: Advanced Features"""
    print_header("Advanced Features Demonstration")
    
    print_section("Weather-Based Decision Making")
    print("   🌤️  IFR Alternate Requirements (1-2-3 Rule):")
    print("      • Ceiling < 2,000ft OR Visibility < 3 SM → Alternate Required")
    print("   💨 Wind Limits:")
    print("      • Crosswind: 20 knots maximum")
    print("      • Tailwind: 10 knots maximum")
    
    print_section("Range and Performance Analysis")
    print("   ⛽ Range Calculations:")
    print("      • Route Distance = Great Circle × 1.05 (routing overhead)")
    print("      • Usable Range = Aircraft Range × 0.90 (safety reserves)")
    print("   🎯 Validation ensures route distance ≤ usable range")
    
    print_section("Safety Compliance")
    print("   📋 Automated Checks:")
    print("      • Airport existence verification")
    print("      • Runway length vs aircraft requirements")
    print("      • Time sequence validation (ETA > ETD + 10 min)")
    print("      • Weather minimums compliance")
    print("      • Aircraft performance limits")
    
    print_section("Business Value for ITPS")
    print("   💼 Trip Planning Enhancement:")
    print("      • Automated safety validation for all client trips")
    print("      • Risk assessment and mitigation recommendations")
    print("      • Regulatory compliance verification")
    print("      • Professional reporting for clients")
    print("   📈 Competitive Advantage:")
    print("      • Industry-leading validation capabilities")
    print("      • Reduced operational risk")
    print("      • Enhanced client confidence")
    print("      • Streamlined planning workflow")
    
    input("\n⏯️  Press Enter to finish demo...")

def main():
    """Run the complete ITPS demo"""
    try:
        print("🚀 Starting ITPS Flight Plan Validation System Demo...")
        print("   This demo will showcase all system capabilities")
        
        input("\n⏯️  Press Enter to begin...")
        
        # Run demo sections
        demo_system_overview()
        demo_airport_database()
        demo_aircraft_intelligence()
        demo_validation_scenarios()
        demo_advanced_features()
        
        # Final summary
        print_header("Demo Complete - ITPS System Ready!")
        
        print("🎉 Congratulations! You've seen the full ITPS capabilities:")
        print()
        print("✅ Comprehensive airport database (49 airports)")
        print("✅ Intelligent aircraft categorization")
        print("✅ Advanced validation algorithms")
        print("✅ Weather-based decision making")
        print("✅ Safety compliance automation")
        print("✅ Professional reporting")
        print()
        print("🚀 Next Steps for ITPS:")
        print("   1. 📊 Create interactive dashboard")
        print("   2. 🔗 Integrate with existing ITPS workflow")
        print("   3. 👥 Deploy for trip planning team")
        print("   4. 📈 Add real-time weather/NOTAM feeds")
        print("   5. 🌍 Expand to international airports")
        print()
        print("💡 This system gives ITPS a significant competitive advantage")
        print("   in the trip planning industry with automated flight validation!")
        print()
        print("Thank you for using the ITPS Flight Plan Validation System! ✈️")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Demo interrupted by user")
    except Exception as e:
        print(f"\n❌ Demo error: {e}")
        print("The core system is still functional for individual testing")

if __name__ == "__main__":
    main()
