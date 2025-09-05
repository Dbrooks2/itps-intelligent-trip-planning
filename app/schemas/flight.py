"""
Pydantic schemas for flight plan validation requests and responses.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field, validator


class PerformanceData(BaseModel):
    """Aircraft performance data for validation."""
    cruise_tas_kts: Optional[int] = Field(None, description="Cruise true airspeed in knots")
    burn_lb_per_hr: Optional[int] = Field(None, description="Fuel burn rate in pounds per hour")
    planned_fuel_lb: Optional[int] = Field(None, description="Planned fuel load in pounds")


class WeatherWindow(BaseModel):
    """Weather conditions for destination airport validation."""
    dest_ceiling_ft: Optional[int] = Field(None, description="Forecast minimum ceiling in feet within ETA±1h")
    dest_vis_sm: Optional[float] = Field(None, description="Forecast minimum visibility in statute miles")
    xwind_kts: Optional[float] = Field(None, description="Expected crosswind component in knots")
    tailwind_kts: Optional[float] = Field(None, description="Expected tailwind component in knots")


class FlightPlanRequest(BaseModel):
    """Flight plan validation request schema."""
    flight_number: str = Field(..., description="Flight identifier")
    date: str = Field(..., regex=r"^\d{4}-\d{2}-\d{2}$", description="Flight date in YYYY-MM-DD format")
    etd_utc: datetime = Field(..., description="Estimated time of departure in UTC (ISO 8601)")
    eta_utc: datetime = Field(..., description="Estimated time of arrival in UTC (ISO 8601)")
    origin_icao: str = Field(..., min_length=4, max_length=4, description="Origin airport ICAO code")
    destination_icao: str = Field(..., min_length=4, max_length=4, description="Destination airport ICAO code")
    alternate_icao: Optional[str] = Field(None, min_length=4, max_length=4, description="Alternate airport ICAO code")
    aircraft_type: str = Field(..., description="Aircraft type designation (e.g., C25B, G550, A320)")
    aircraft_category: Optional[Literal["light_jet", "midsize_jet", "super_mid", "large_cabin", "ultra_long", "turboprop", "piston"]] = Field(
        None, description="Aircraft category for performance calculations"
    )
    aircraft_range_nm: Optional[int] = Field(None, description="Aircraft maximum range in nautical miles")
    selected_runway: Optional[str] = Field(None, description="Preferred runway identifier (e.g., 18R)")
    route_text: Optional[str] = Field(None, description="Free-text route description")
    perf: Optional[PerformanceData] = Field(None, description="Aircraft performance data")
    weather_window: Optional[WeatherWindow] = Field(None, description="Weather conditions for validation")
    
    @validator
    def validate_icao_codes(cls, v):
        if v is not None:
            return v.upper()
        return v


class ValidationIssue(BaseModel):
    """Individual validation issue."""
    code: str = Field(..., description="Issue code identifier")
    severity: Literal["INFO", "WARN", "FAIL"] = Field(..., description="Issue severity level")
    message: str = Field(..., description="Human-readable issue description")
    refs: Optional[Dict[str, Any]] = Field(None, description="Additional reference data")


class ComputedData(BaseModel):
    """Computed flight plan data."""
    gc_distance_nm: float = Field(..., description="Great circle distance in nautical miles")
    runway_used: Optional[str] = Field(None, description="Selected or recommended runway")
    runway_length_ft: Optional[int] = Field(None, description="Length of selected runway in feet")
    required_runway_ft: Optional[int] = Field(None, description="Required runway length for aircraft category")
    alternate_required: Optional[bool] = Field(None, description="Whether alternate airport is required")


class ValidationReport(BaseModel):
    """Flight plan validation report."""
    ok: bool = Field(..., description="Overall validation result")
    severity: Literal["OK", "WARN", "FAIL"] = Field(..., description="Highest severity level found")
    issues: List[ValidationIssue] = Field(default_factory=list, description="List of validation issues")
    computed: ComputedData = Field(..., description="Computed flight plan data")
