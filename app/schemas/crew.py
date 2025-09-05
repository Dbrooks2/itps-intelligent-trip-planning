"""
Pydantic schemas for crew scheduling API.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class CrewMemberResponse(BaseModel):
    """Crew member information response."""
    id: int
    employee_id: str
    name: str
    position: str  # PIC, SIC, FA
    base_airport: str
    type_ratings: List[str]
    total_hours: float
    pic_hours: float
    active: bool
    current_location: Optional[str] = None


class FlightScheduleRequest(BaseModel):
    """Flight information for scheduling."""
    flight_id: int
    flight_number: str
    origin_icao: str = Field(..., min_length=4, max_length=4)
    destination_icao: str = Field(..., min_length=4, max_length=4)
    aircraft_type: str
    aircraft_category: str
    scheduled_departure: datetime
    scheduled_arrival: datetime
    passenger_count: Optional[int] = 0


class CrewAssignmentRequest(BaseModel):
    """Request for crew assignment to a flight."""
    flight_id: int
    flight_number: str
    origin_icao: str = Field(..., min_length=4, max_length=4)
    destination_icao: str = Field(..., min_length=4, max_length=4)
    aircraft_type: str
    aircraft_category: str
    scheduled_departure: datetime
    scheduled_arrival: datetime
    passenger_count: Optional[int] = 0
    buffer_hours: Optional[float] = 2.0


class CrewAssignmentResponse(BaseModel):
    """Response for crew assignment."""
    success: bool
    flight_id: int
    assignments: List[Dict[str, Any]]
    issues: List[str]
    costs: Dict[str, float]
    total_crew_cost: float


class OptimizationRequest(BaseModel):
    """Request for schedule optimization."""
    flights: List[FlightScheduleRequest]
    optimization_goals: Optional[List[str]] = ["minimize_cost", "maximize_coverage"]
    time_window_hours: Optional[int] = 24


class ScheduleOptimizationResponse(BaseModel):
    """Response for schedule optimization."""
    success: bool
    total_flights: int
    assigned_flights: int
    total_cost: float
    coverage_rate: float
    avg_crew_utilization: float
    assignments: Dict[int, Any]  # Flight ID -> Assignment result
    unassigned_flights: List[Dict[str, Any]]
    crew_utilization: Dict[int, float]  # Crew ID -> utilization hours
    optimization_metrics: Dict[str, Any]


class CrewAvailabilityRequest(BaseModel):
    """Request to check crew availability."""
    start_datetime: datetime
    end_datetime: datetime
    aircraft_type: Optional[str] = None
    position: Optional[str] = None  # PIC, SIC, FA
    base_airport: Optional[str] = None


class CrewAvailabilityResponse(BaseModel):
    """Response for crew availability check."""
    success: bool
    period_start: datetime
    period_end: datetime
    available_crew_count: int
    available_crew: List[Dict[str, Any]]


class DutyTimeRequest(BaseModel):
    """Request to check duty time compliance."""
    crew_member_id: int
    proposed_duty_start: datetime
    proposed_duty_end: datetime
    flight_time: float
    regulation_type: Optional[str] = "FAR_117"


class DutyTimeResponse(BaseModel):
    """Response for duty time compliance check."""
    compliant: bool
    violations: List[str]
    duty_hours: float
    max_allowed_duty: float
    min_rest_required: float


class CrewCostEstimate(BaseModel):
    """Crew cost estimation request."""
    aircraft_category: str
    flight_hours: float
    duty_hours: float
    passenger_count: Optional[int] = 0
    overnight: Optional[bool] = False


class CrewCostResponse(BaseModel):
    """Crew cost estimation response."""
    success: bool
    crew_requirements: Dict[str, bool]
    cost_breakdown: Dict[str, float]
    crew_count: int
    estimated_total: float
