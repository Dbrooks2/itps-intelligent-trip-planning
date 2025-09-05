"""
Flight plan validation orchestrator.
"""
from typing import List
from app.schemas.flight import FlightPlanRequest, ValidationReport, ValidationIssue, ComputedData
from app.services.flightplan import flight_plan_service
from app.utils.geo import haversine_nm
from app.utils.time import validate_time_sequence
from app.validation.rules import (
    get_runway_requirement, check_alternate_required, check_wind_limits,
    calculate_route_distance, check_range_adequate, MIN_FLIGHT_TIME_MINUTES
)


def validate_flight_plan(plan: FlightPlanRequest, db_session=None) -> ValidationReport:
    """
    Validate a complete flight plan and return detailed report.
    
    Args:
        plan: Flight plan request to validate
        db_session: Optional database session
        
    Returns:
        Comprehensive validation report
    """
    issues: List[ValidationIssue] = []
    
    # Step 1: Basic time validation
    if not validate_time_sequence(plan.etd_utc, plan.eta_utc, MIN_FLIGHT_TIME_MINUTES):
        issues.append(ValidationIssue(
            code="TIME_ORDER_INVALID",
            severity="FAIL",
            message=f"ETA must be at least {MIN_FLIGHT_TIME_MINUTES} minutes after ETD",
            refs={"etd_utc": plan.etd_utc.isoformat(), "eta_utc": plan.eta_utc.isoformat()}
        ))
    
    # Step 2: Airport existence validation
    missing_airports = flight_plan_service.validate_airports_exist(
        plan.origin_icao, plan.destination_icao, plan.alternate_icao, db_session
    )
    
    for icao in missing_airports:
        issues.append(ValidationIssue(
            code="AIRPORT_UNKNOWN",
            severity="FAIL",
            message=f"Airport {icao} not found in database",
            refs={"icao": icao}
        ))
    
    # Get airport data for further validation
    origin_data = flight_plan_service.get_airport_data(plan.origin_icao, db_session)
    dest_data = flight_plan_service.get_airport_data(plan.destination_icao, db_session)
    
    # Initialize computed data
    gc_distance_nm = 0.0
    runway_used = None
    runway_length_ft = None
    required_runway_ft = None
    alternate_required = None
    
    # Step 3: Distance calculation
    if origin_data and dest_data:
        gc_distance_nm = haversine_nm(
            origin_data['lat'], origin_data['lon'],
            dest_data['lat'], dest_data['lon']
        )
    
    # Step 4: Aircraft category and runway requirements
    aircraft_category = flight_plan_service.determine_aircraft_category(
        plan.aircraft_type, plan.aircraft_category
    )
    required_runway_ft = get_runway_requirement(aircraft_category)
    
    # Step 5: Runway selection and validation
    if dest_data:
        runway_used, runway_length_ft = flight_plan_service.select_runway(
            dest_data, plan.selected_runway
        )
        
        if plan.selected_runway and runway_used != plan.selected_runway:
            issues.append(ValidationIssue(
                code="RUNWAY_NOT_AVAILABLE",
                severity="WARN",
                message=f"Requested runway {plan.selected_runway} not available, using {runway_used}",
                refs={"requested": plan.selected_runway, "selected": runway_used}
            ))
        
        if runway_length_ft and runway_length_ft < required_runway_ft:
            issues.append(ValidationIssue(
                code="RUNWAY_TOO_SHORT",
                severity="FAIL",
                message=f"Runway {runway_used} ({runway_length_ft}ft) is shorter than required {required_runway_ft}ft for {aircraft_category}",
                refs={
                    "runway": runway_used,
                    "runway_length_ft": runway_length_ft,
                    "required_length_ft": required_runway_ft,
                    "aircraft_category": aircraft_category
                }
            ))
    
    # Step 6: Range validation
    if plan.aircraft_range_nm and gc_distance_nm > 0:
        route_distance_nm = calculate_route_distance(gc_distance_nm)
        
        if not check_range_adequate(route_distance_nm, plan.aircraft_range_nm):
            issues.append(ValidationIssue(
                code="DISTANCE_EXCEEDS_RANGE",
                severity="FAIL",
                message=f"Route distance ({route_distance_nm:.0f}nm) exceeds 90% of aircraft range ({plan.aircraft_range_nm * 0.9:.0f}nm)",
                refs={
                    "route_distance_nm": round(route_distance_nm),
                    "aircraft_range_nm": plan.aircraft_range_nm,
                    "usable_range_nm": round(plan.aircraft_range_nm * 0.9)
                }
            ))
    
    # Step 7: Weather-based validations
    if plan.weather_window:
        # Alternate airport requirement
        alternate_required = check_alternate_required(
            plan.weather_window.dest_ceiling_ft,
            plan.weather_window.dest_vis_sm
        )
        
        if alternate_required:
            if not plan.alternate_icao:
                issues.append(ValidationIssue(
                    code="ALTERNATE_REQUIRED",
                    severity="FAIL",
                    message="Alternate airport required due to weather conditions but none provided",
                    refs={
                        "ceiling_ft": plan.weather_window.dest_ceiling_ft,
                        "visibility_sm": plan.weather_window.dest_vis_sm
                    }
                ))
            else:
                issues.append(ValidationIssue(
                    code="ALTERNATE_REQUIRED",
                    severity="WARN",
                    message="Alternate airport required due to weather conditions",
                    refs={
                        "alternate_icao": plan.alternate_icao,
                        "ceiling_ft": plan.weather_window.dest_ceiling_ft,
                        "visibility_sm": plan.weather_window.dest_vis_sm
                    }
                ))
        
        # Wind limits
        crosswind_exceeded, tailwind_exceeded = check_wind_limits(
            plan.weather_window.xwind_kts,
            plan.weather_window.tailwind_kts
        )
        
        if crosswind_exceeded:
            issues.append(ValidationIssue(
                code="CROSSWIND_EXCEEDS_LIMIT",
                severity="FAIL",
                message=f"Crosswind {abs(plan.weather_window.xwind_kts):.1f}kts exceeds limit of 20kts",
                refs={"crosswind_kts": plan.weather_window.xwind_kts, "limit_kts": 20}
            ))
        
        if tailwind_exceeded:
            issues.append(ValidationIssue(
                code="TAILWIND_EXCEEDS_LIMIT", 
                severity="FAIL",
                message=f"Tailwind {plan.weather_window.tailwind_kts:.1f}kts exceeds limit of 10kts",
                refs={"tailwind_kts": plan.weather_window.tailwind_kts, "limit_kts": 10}
            ))
    
    # Step 8: Determine overall validation result
    severity_levels = [issue.severity for issue in issues]
    
    if "FAIL" in severity_levels:
        overall_severity = "FAIL"
        overall_ok = False
    elif "WARN" in severity_levels:
        overall_severity = "WARN"
        overall_ok = False
    else:
        overall_severity = "OK"
        overall_ok = True
    
    # Build computed data
    computed = ComputedData(
        gc_distance_nm=round(gc_distance_nm, 1),
        runway_used=runway_used,
        runway_length_ft=runway_length_ft,
        required_runway_ft=required_runway_ft,
        alternate_required=alternate_required
    )
    
    return ValidationReport(
        ok=overall_ok,
        severity=overall_severity,
        issues=issues,
        computed=computed
    )
