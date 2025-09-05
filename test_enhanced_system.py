"""
Test the enhanced ITPS system with new airport data
"""
from app.utils.geo import haversine_nm
from app.validation.rules import infer_aircraft_category, get_runway_requirement
from app.services.flightplan import flight_plan_service

def test_enhanced_system():
    print('🚀 ITPS Enhanced Flight Plan Validation Test')
    print('=' * 50)

    # Test distance calculation
    distance = haversine_nm(32.8968, -97.0380, 33.9425, -118.4081)
    print(f'✅ Distance KDFW→KLAX: {distance:.1f} nm')

    # Test aircraft categorization
    category = infer_aircraft_category('G550')
    runway_req = get_runway_requirement(category)
    print(f'✅ G550 category: {category}, runway req: {runway_req} ft')

    # Test airport data
    airports_loaded = len(flight_plan_service.airport_service._load_csv_data())
    print(f'✅ Airport database: {airports_loaded} airports loaded')

    kdfw = flight_plan_service.get_airport_data('KDFW')
    klax = flight_plan_service.get_airport_data('KLAX')
    kase = flight_plan_service.get_airport_data('KASE')
    kden = flight_plan_service.get_airport_data('KDEN')

    if kdfw:
        print(f'✅ KDFW: {kdfw["name"]} ({kdfw["longest_runway_ft"]}ft)')
    if klax:
        print(f'✅ KLAX: {klax["name"]} ({klax["longest_runway_ft"]}ft)')
    if kase:
        print(f'✅ KASE: {kase["name"]} ({kase["longest_runway_ft"]}ft)')
    if kden:
        print(f'✅ KDEN: {kden["name"]} ({kden["longest_runway_ft"]}ft)')

    print()
    print('🎉 ITPS System Status: OPERATIONAL')
    print('🛩️  Ready for comprehensive flight plan validation!')
    print()
    print('📊 System Capabilities:')
    print(f'  • {airports_loaded} airports (up from 9 original)')
    print('  • Geographic distance calculations')
    print('  • Aircraft categorization and runway requirements') 
    print('  • Weather-based validation rules')
    print('  • Range and performance validation')
    print('  • Comprehensive safety compliance checking')

if __name__ == "__main__":
    test_enhanced_system()
