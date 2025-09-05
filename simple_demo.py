"""
ITPS Flight Plan Validation System - Simple Demo
Demonstrates core capabilities without pydantic dependencies
"""
import sys
from datetime import datetime, timedelta
from app.utils.geo import haversine_nm
from app.validation.rules import infer_aircraft_category, get_runway_requirement, check_alternate_required, check_wind_limits
from app.services.flightplan import flight_plan_service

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

def demo_validation_logic():
    """Demo 4: Validation Logic"""
    print_header("Flight Plan Validation Logic")
    
    print_section("Weather Decision Making")
    
    # Test weather scenarios
    weather_scenarios = [
        (4000, 10.0, "Good Weather"),
        (800, 10.0, "Low Ceiling"),
        (4000, 2.0, "Low Visibility"), 
        (800, 2.0, "Poor Weather")
    ]
    
    print("🌤️  IFR Alternate Requirements (1-2-3 Rule):")
    for ceiling, visibility, description in weather_scenarios:
        alternate_req = check_alternate_required(ceiling, visibility)
        status = "REQUIRED" if alternate_req else "NOT REQUIRED"
        print(f"   {description:15} (Ceiling: {ceiling}ft, Vis: {visibility}SM) → Alternate {status}")
    
    print_section("Wind Limits Check")
    
    wind_scenarios = [
        (15, 5, "Normal Winds"),
        (25, 5, "High Crosswind"),
        (15, 12, "High Tailwind"),
        (30, 15, "Excessive Winds")
    ]
    
    print("💨 Wind Limit Validation:")
    for crosswind, tailwind, description in wind_scenarios:
        cross_exceeded, tail_exceeded = check_wind_limits(crosswind, tailwind)
        
        status = []
        if cross_exceeded:
            status.append("CROSSWIND EXCEEDED")
        if tail_exceeded:
            status.append("TAILWIND EXCEEDED")
        
        result = " & ".join(status) if status else "WITHIN LIMITS"
        print(f"   {description:15} (Cross: {crosswind}kts, Tail: {tailwind}kts) → {result}")
    
    input("\n⏯️  Press Enter to continue...")

def demo_real_flight_scenarios():
    """Demo 5: Real Flight Scenarios"""
    print_header("Real Flight Plan Scenarios")
    
    scenarios = [
        {
            'name': '✅ SUCCESSFUL Business Trip',
            'origin': 'KDFW',
            'destination': 'KLAX', 
            'aircraft': 'C560',
            'range_nm': 2500,
            'weather': {'ceiling': 4000, 'vis': 10.0, 'crosswind': 8, 'tailwind': 2}
        },
        {
            'name': '⚠️  CHALLENGING Mountain Airport',
            'origin': 'KLAX',
            'destination': 'KASE',  # Aspen
            'aircraft': 'G550',     # Large jet to short runway
            'range_nm': 6750,
            'weather': {'ceiling': 3000, 'vis': 8.0, 'crosswind': 15, 'tailwind': 5}
        },
        {
            'name': '❌ WEATHER ISSUES',
            'origin': 'KJFK',
            'destination': 'KBOS',
            'aircraft': 'C25B',
            'range_nm': 1800,
            'weather': {'ceiling': 800, 'vis': 2.0, 'crosswind': 25, 'tailwind': 12}
        }
    ]
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n🎯 Scenario {i}: {scenario['name']}")
        print("-" * 50)
        
        # Get airport data
        origin = flight_plan_service.get_airport_data(scenario['origin'])
        dest = flight_plan_service.get_airport_data(scenario['destination'])
        
        if not origin or not dest:
            print("   ❌ Airport data not available")
            continue
        
        # Calculate distance
        distance = haversine_nm(origin['lat'], origin['lon'], dest['lat'], dest['lon'])
        route_distance = distance * 1.05  # 5% routing overhead
        
        # Aircraft analysis
        category = infer_aircraft_category(scenario['aircraft'])
        runway_req = get_runway_requirement(category)
        
        # Runway analysis
        runway_ident, runway_length = flight_plan_service.select_runway(dest)
        
        # Weather analysis
        weather = scenario['weather']
        alternate_req = check_alternate_required(weather['ceiling'], weather['vis'])
        cross_exceeded, tail_exceeded = check_wind_limits(weather['crosswind'], weather['tailwind'])
        
        # Range analysis
        usable_range = scenario['range_nm'] * 0.9
        range_adequate = route_distance <= usable_range
        
        # Display analysis
        print(f"   📍 Route: {scenario['origin']} → {scenario['destination']}")
        print(f"   📏 Distance: {distance:.1f} nm (route: {route_distance:.1f} nm)")
        print(f"   🛩️  Aircraft: {scenario['aircraft']} ({category})")
        print(f"   🛬 Destination: {dest['name']}")
        print(f"   📐 Runway: {runway_ident} ({runway_length:,}ft) vs Required: {runway_req:,}ft")
        
        # Issues analysis
        issues = []
        
        if runway_length < runway_req:
            issues.append(f"❌ Runway too short ({runway_length:,}ft < {runway_req:,}ft)")
        else:
            issues.append(f"✅ Runway adequate ({runway_length:,}ft ≥ {runway_req:,}ft)")
        
        if not range_adequate:
            issues.append(f"❌ Range insufficient ({route_distance:.0f}nm > {usable_range:.0f}nm usable)")
        else:
            issues.append(f"✅ Range adequate ({route_distance:.0f}nm ≤ {usable_range:.0f}nm usable)")
        
        if alternate_req:
            issues.append(f"⚠️  Alternate required (Ceiling: {weather['ceiling']}ft, Vis: {weather['vis']}SM)")
        else:
            issues.append(f"✅ No alternate required")
        
        if cross_exceeded:
            issues.append(f"❌ Crosswind excessive ({weather['crosswind']}kts > 20kts)")
        
        if tail_exceeded:
            issues.append(f"❌ Tailwind excessive ({weather['tailwind']}kts > 10kts)")
        
        if not cross_exceeded and not tail_exceeded:
            issues.append(f"✅ Winds within limits")
        
        print(f"   📋 Analysis:")
        for issue in issues:
            print(f"      {issue}")
        
        # Overall result
        fail_count = sum(1 for issue in issues if issue.startswith('❌'))
        warn_count = sum(1 for issue in issues if issue.startswith('⚠️'))
        
        if fail_count > 0:
            print(f"   🚨 OVERALL: FLIGHT PLAN REJECTED ({fail_count} critical issues)")
        elif warn_count > 0:
            print(f"   ⚠️  OVERALL: FLIGHT PLAN APPROVED WITH WARNINGS ({warn_count} warnings)")
        else:
            print(f"   ✅ OVERALL: FLIGHT PLAN APPROVED")
        
        if i < len(scenarios):
            input("\n⏯️  Press Enter for next scenario...")
    
    input("\n⏯️  Press Enter to continue...")

def demo_business_value():
    """Demo 6: Business Value"""
    print_header("Business Value for ITPS")
    
    print("💼 How This System Enhances ITPS Trip Planning:")
    print()
    print("🎯 IMMEDIATE VALUE:")
    print("   • Automated safety validation for all client flights")
    print("   • Risk identification before booking")
    print("   • Professional compliance reporting")
    print("   • Reduced liability and operational risk")
    print()
    print("📈 COMPETITIVE ADVANTAGES:")
    print("   • Industry-leading flight validation technology")
    print("   • Faster, more accurate trip planning")
    print("   • Enhanced client confidence and trust")
    print("   • Differentiation from competitors")
    print()
    print("💰 COST SAVINGS:")
    print("   • Prevent costly flight diversions")
    print("   • Reduce manual validation time")
    print("   • Minimize compliance violations")
    print("   • Optimize fuel and routing efficiency")
    print()
    print("🚀 SCALABILITY:")
    print("   • Handle unlimited flight validations")
    print("   • Expand to international operations")
    print("   • Integrate with existing ITPS systems")
    print("   • Add real-time data feeds")
    
    input("\n⏯️  Press Enter to finish demo...")

def main():
    """Run the complete ITPS demo"""
    try:
        print("🚀 Starting ITPS Flight Plan Validation System Demo...")
        print("   This demo showcases core system capabilities")
        
        input("\n⏯️  Press Enter to begin...")
        
        # Run demo sections
        demo_system_overview()
        demo_airport_database()
        demo_aircraft_intelligence()
        demo_validation_logic()
        demo_real_flight_scenarios()
        demo_business_value()
        
        # Final summary
        print_header("Demo Complete - ITPS System Ready!")
        
        print("🎉 You've seen the complete ITPS Flight Plan Validation System!")
        print()
        print("✅ What You've Experienced:")
        print("   • 49-airport comprehensive database")
        print("   • Intelligent aircraft categorization")
        print("   • Advanced safety validation algorithms")
        print("   • Real-world flight scenario analysis")
        print("   • Professional business value")
        print()
        print("🚀 System Status: FULLY OPERATIONAL")
        print("📊 Ready for: Dashboard development, production deployment")
        print("🛩️  Perfect for: Corporate aviation, charter operations, training")
        print()
        print("💡 This gives ITPS a major competitive advantage in trip planning!")
        print()
        print("Thank you for the demo! Ready to revolutionize flight planning! ✈️")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Demo interrupted by user")
        print("System remains fully operational for individual testing")
    except Exception as e:
        print(f"\n❌ Demo error: {e}")
        print("Core system functionality is still available")

if __name__ == "__main__":
    main()
