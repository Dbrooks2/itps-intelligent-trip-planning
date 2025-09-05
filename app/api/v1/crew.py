"""
Crew scheduling API endpoints.
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from app.db.database import get_db
from app.crew.scheduler import CrewScheduler, CrewMemberInfo, FlightInfo
from app.crew.regulations import get_crew_scheduling_summary, calculate_crew_costs
from app.schemas.crew import (
    CrewMemberResponse, CrewAssignmentRequest, CrewAssignmentResponse,
    FlightScheduleRequest, OptimizationRequest, ScheduleOptimizationResponse
)

router = APIRouter(prefix="/crew", tags=["crew"])

# Initialize crew scheduler
crew_scheduler = CrewScheduler()


@router.get("/summary", response_model=dict)
async def get_crew_scheduling_summary_endpoint():
    """
    Get summary of crew scheduling capabilities and regulations.
    
    Returns overview of supported regulations, crew positions, and limits.
    """
    try:
        summary = get_crew_scheduling_summary()
        return {
            "status": "success",
            "data": summary,
            "message": "Crew scheduling system operational"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get summary: {str(e)}")


@router.post("/assign", response_model=CrewAssignmentResponse)
async def assign_crew_to_flight(
    request: CrewAssignmentRequest,
    db: Session = Depends(get_db)
):
    """
    Assign crew to a specific flight.
    
    Finds qualified and available crew members for the specified flight
    based on aircraft type, schedule, and regulatory requirements.
    """
    try:
        # Convert request to internal format
        flight = FlightInfo(
            id=request.flight_id,
            flight_number=request.flight_number,
            origin_icao=request.origin_icao,
            destination_icao=request.destination_icao,
            aircraft_type=request.aircraft_type,
            aircraft_category=request.aircraft_category,
            scheduled_departure=request.scheduled_departure,
            scheduled_arrival=request.scheduled_arrival,
            passenger_count=request.passenger_count or 0
        )
        
        # Get available crew (in production, this would query database)
        crew_pool = _get_available_crew_pool(db)
        
        # Find crew assignment
        result = crew_scheduler.find_available_crew(
            flight=flight,
            crew_pool=crew_pool,
            buffer_hours=request.buffer_hours or 2.0
        )
        
        return CrewAssignmentResponse(
            success=result.success,
            flight_id=request.flight_id,
            assignments=result.assignments,
            issues=result.issues,
            costs=result.costs,
            total_crew_cost=result.costs.get('total_costs', 0.0)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Crew assignment failed: {str(e)}")


@router.post("/schedule/optimize", response_model=ScheduleOptimizationResponse)
async def optimize_crew_schedule(
    request: OptimizationRequest,
    db: Session = Depends(get_db)
):
    """
    Optimize crew assignments across multiple flights.
    
    Uses scheduling algorithms to minimize costs and maximize crew utilization
    while ensuring regulatory compliance.
    """
    try:
        # Convert flights to internal format
        flights = []
        for flight_req in request.flights:
            flight = FlightInfo(
                id=flight_req.flight_id,
                flight_number=flight_req.flight_number,
                origin_icao=flight_req.origin_icao,
                destination_icao=flight_req.destination_icao,
                aircraft_type=flight_req.aircraft_type,
                aircraft_category=flight_req.aircraft_category,
                scheduled_departure=flight_req.scheduled_departure,
                scheduled_arrival=flight_req.scheduled_arrival,
                passenger_count=flight_req.passenger_count or 0
            )
            flights.append(flight)
        
        # Get crew pool
        crew_pool = _get_available_crew_pool(db)
        
        # Optimize schedule
        optimization_result = crew_scheduler.optimize_crew_schedule(
            flights=flights,
            crew_pool=crew_pool,
            optimization_goals=request.optimization_goals
        )
        
        return ScheduleOptimizationResponse(
            success=len(optimization_result['unassigned_flights']) == 0,
            total_flights=optimization_result['metrics']['total_flights'],
            assigned_flights=optimization_result['metrics']['flights_scheduled'],
            total_cost=optimization_result['total_cost'],
            coverage_rate=optimization_result['coverage_rate'],
            avg_crew_utilization=optimization_result['avg_crew_utilization'],
            assignments=optimization_result['assignments'],
            unassigned_flights=optimization_result['unassigned_flights'],
            crew_utilization=optimization_result['crew_utilization'],
            optimization_metrics=optimization_result['metrics']
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Schedule optimization failed: {str(e)}")


@router.get("/members", response_model=List[CrewMemberResponse])
async def get_crew_members(
    position: Optional[str] = Query(None, description="Filter by position (PIC, SIC, FA)"),
    base_airport: Optional[str] = Query(None, description="Filter by base airport ICAO"),
    active_only: bool = Query(True, description="Return only active crew members"),
    db: Session = Depends(get_db)
):
    """
    Get list of crew members with optional filtering.
    
    Returns crew members with their qualifications, experience, and availability status.
    """
    try:
        # In production, this would query the database
        crew_pool = _get_available_crew_pool(db)
        
        # Apply filters
        filtered_crew = crew_pool
        
        if position:
            filtered_crew = [c for c in filtered_crew if c.position == position.upper()]
        
        if base_airport:
            filtered_crew = [c for c in filtered_crew if c.base_airport == base_airport.upper()]
        
        if active_only:
            filtered_crew = [c for c in filtered_crew if c.active]
        
        # Convert to response format
        crew_responses = []
        for crew in filtered_crew:
            crew_responses.append(CrewMemberResponse(
                id=crew.id,
                employee_id=crew.employee_id,
                name=crew.name,
                position=crew.position,
                base_airport=crew.base_airport,
                type_ratings=crew.type_ratings,
                total_hours=crew.total_hours,
                pic_hours=crew.pic_hours,
                active=crew.active,
                current_location=crew.current_location
            ))
        
        return crew_responses
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get crew members: {str(e)}")


@router.get("/costs/estimate")
async def estimate_crew_costs(
    aircraft_category: str = Query(..., description="Aircraft category"),
    flight_hours: float = Query(..., description="Flight time in hours"),
    duty_hours: float = Query(..., description="Total duty time in hours"),
    passenger_count: int = Query(0, description="Number of passengers"),
    overnight: bool = Query(False, description="Is this an overnight trip?")
):
    """
    Estimate crew costs for a flight.
    
    Provides cost breakdown including base pay, overtime, and per diem.
    """
    try:
        from app.crew.regulations import get_crew_requirements
        
        # Determine crew requirements
        crew_reqs = get_crew_requirements(aircraft_category, passenger_count)
        
        # Create mock assignments for cost calculation
        assignments = []
        
        if crew_reqs.get('pic', True):
            assignments.append({
                'position': 'PIC',
                'duty_hours': duty_hours,
                'flight_time': flight_hours
            })
        
        if crew_reqs.get('sic', False):
            assignments.append({
                'position': 'SIC', 
                'duty_hours': duty_hours,
                'flight_time': flight_hours
            })
        
        if crew_reqs.get('fa', False):
            assignments.append({
                'position': 'FA',
                'duty_hours': duty_hours,
                'flight_time': flight_hours
            })
        
        # Calculate costs
        costs = calculate_crew_costs(assignments)
        
        # Add overnight per diem if applicable
        if overnight:
            costs['per_diem'] += len(assignments) * 50.0  # $50 per crew member
            costs['total_costs'] = costs['crew_costs'] + costs['overtime_costs'] + costs['per_diem']
        
        return {
            "success": True,
            "crew_requirements": crew_reqs,
            "cost_breakdown": costs,
            "crew_count": len(assignments),
            "estimated_total": costs['total_costs']
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cost estimation failed: {str(e)}")


@router.get("/availability/check")
async def check_crew_availability(
    start_datetime: datetime = Query(..., description="Start of duty period"),
    end_datetime: datetime = Query(..., description="End of duty period"),
    aircraft_type: str = Query(..., description="Aircraft type requiring type rating"),
    position: Optional[str] = Query(None, description="Required position (PIC, SIC, FA)"),
    db: Session = Depends(get_db)
):
    """
    Check crew availability for a specific time period.
    
    Returns list of available crew members who meet the requirements.
    """
    try:
        crew_pool = _get_available_crew_pool(db)
        available_crew = []
        
        for crew in crew_pool:
            # Check if active
            if not crew.active:
                continue
            
            # Check position if specified
            if position and crew.position != position.upper():
                continue
            
            # Check type rating for pilots
            if crew.position in ['PIC', 'SIC']:
                if aircraft_type.upper() not in [r.upper() for r in crew.type_ratings]:
                    continue
            
            # Check availability (simplified)
            if crew.last_duty_end:
                time_since_duty = start_datetime - crew.last_duty_end
                if time_since_duty < timedelta(hours=10):  # Minimum rest
                    continue
            
            available_crew.append({
                "crew_member_id": crew.id,
                "employee_id": crew.employee_id,
                "name": crew.name,
                "position": crew.position,
                "base_airport": crew.base_airport,
                "total_hours": crew.total_hours,
                "pic_hours": crew.pic_hours
            })
        
        return {
            "success": True,
            "period_start": start_datetime,
            "period_end": end_datetime,
            "aircraft_type": aircraft_type,
            "available_crew_count": len(available_crew),
            "available_crew": available_crew
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Availability check failed: {str(e)}")


def _get_available_crew_pool(db: Session) -> List[CrewMemberInfo]:
    """
    Get available crew pool from database.
    
    In production, this would query the actual database.
    For demo, returns sample crew pool.
    """
    from app.crew.scheduler import create_sample_crew_pool
    
    # TODO: Replace with actual database query
    # crew_members = db.query(CrewMember).filter(CrewMember.active == True).all()
    
    return create_sample_crew_pool()
