"""
Flight plan validation API endpoints.
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.schemas.flight import FlightPlanRequest, ValidationReport
from app.validation.flightplan import validate_flight_plan
from app.db.database import get_db

router = APIRouter(prefix="/flights", tags=["flights"])


@router.post("/validate", response_model=ValidationReport)
async def validate_flight_plan_endpoint(
    flight_plan: FlightPlanRequest,
    db: Session = Depends(get_db)
) -> ValidationReport:
    """
    Validate a flight plan against safety rules and operational requirements.
    
    This endpoint performs comprehensive validation including:
    - Airport existence verification
    - Runway length requirements
    - Aircraft range validation  
    - Weather-based alternate requirements
    - Wind limit checks
    - Time sequence validation
    
    Args:
        flight_plan: Complete flight plan data including route, aircraft, and weather
        db: Database session dependency
        
    Returns:
        Detailed validation report with issues and computed data
        
    Raises:
        HTTPException: For invalid input data or server errors
    """
    try:
        # Perform comprehensive flight plan validation
        validation_report = validate_flight_plan(flight_plan, db)
        
        return validation_report
        
    except Exception as e:
        # Log the error in a real application
        raise HTTPException(
            status_code=500,
            detail=f"Flight plan validation failed: {str(e)}"
        )
