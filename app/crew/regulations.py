"""
Crew scheduling regulations and duty time rules.
Based on FAR Part 117 (Flight and Duty Time Limitations) and Part 135.
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from enum import Enum


class RegulationType(Enum):
    """Types of aviation regulations."""
    FAR_117 = "FAR_117"  # Part 121/135 scheduled operations
    FAR_135 = "FAR_135"  # Part 135 on-demand operations
    FAR_91 = "FAR_91"    # General aviation


class CrewPosition(Enum):
    """Crew positions."""
    PIC = "PIC"  # Pilot in Command
    SIC = "SIC"  # Second in Command
    FA = "FA"    # Flight Attendant


# FAR Part 117 Duty Time Limits (hours)
FAR_117_LIMITS = {
    "max_flight_duty_period": {
        1: 9.0,   # 1 flight segment
        2: 10.0,  # 2 flight segments
        3: 12.0,  # 3 flight segments
        4: 13.0,  # 4 flight segments
        5: 13.0,  # 5 flight segments
        6: 14.0,  # 6 flight segments
        7: 14.0,  # 7+ flight segments
    },
    "max_flight_time_per_duty": 8.0,
    "min_rest_period": 10.0,
    "max_consecutive_duty_periods": 7,
    "weekly_rest_requirement": 30.0,  # 30 consecutive hours in 7 days
}

# FAR Part 135 Limits (more restrictive for on-demand operations)
FAR_135_LIMITS = {
    "max_flight_time_daily": 8.0,
    "max_flight_time_monthly": 120.0,
    "max_flight_time_quarterly": 300.0,
    "max_flight_time_yearly": 1400.0,
    "max_duty_time_daily": 14.0,
    "min_rest_period": 10.0,
    "consecutive_days_limit": 7,
}

# Aircraft type requirements
AIRCRAFT_CREW_REQUIREMENTS = {
    # Light jets - single pilot capable
    "light_jet": {"pic": True, "sic": False, "fa": False},
    
    # Midsize jets - typically require SIC
    "midsize_jet": {"pic": True, "sic": True, "fa": False},
    
    # Super mid and larger - require SIC, may require FA
    "super_mid": {"pic": True, "sic": True, "fa": False},
    "large_cabin": {"pic": True, "sic": True, "fa": True},
    "ultra_long": {"pic": True, "sic": True, "fa": True},
    
    # Turboprops
    "turboprop": {"pic": True, "sic": False, "fa": False},
    
    # Pistons
    "piston": {"pic": True, "sic": False, "fa": False},
}


def get_crew_requirements(aircraft_category: str, passenger_count: int = 0) -> Dict[str, bool]:
    """
    Determine crew requirements based on aircraft category and passenger count.
    
    Args:
        aircraft_category: Aircraft category (light_jet, midsize_jet, etc.)
        passenger_count: Number of passengers
        
    Returns:
        Dictionary with crew position requirements
    """
    base_requirements = AIRCRAFT_CREW_REQUIREMENTS.get(
        aircraft_category, 
        {"pic": True, "sic": False, "fa": False}
    )
    
    # Flight attendant requirements based on passenger count
    # FAR 135.107: FA required for aircraft with 19+ passenger seats
    # Many operators require FA for 9+ passengers
    requirements = base_requirements.copy()
    
    if passenger_count >= 9:
        requirements["fa"] = True
    
    return requirements


def calculate_max_duty_time(
    regulation: RegulationType,
    flight_segments: int,
    start_time: datetime
) -> float:
    """
    Calculate maximum allowed duty time based on regulations.
    
    Args:
        regulation: Type of regulation to apply
        flight_segments: Number of flight segments
        start_time: Duty start time (for circadian considerations)
        
    Returns:
        Maximum duty time in hours
    """
    if regulation == RegulationType.FAR_117:
        # Part 117 considers flight segments and circadian rhythm
        base_limit = FAR_117_LIMITS["max_flight_duty_period"].get(
            min(flight_segments, 7), 14.0
        )
        
        # Circadian adjustment (simplified)
        # Reduce limits for early morning starts (02:00-05:59)
        hour = start_time.hour
        if 2 <= hour <= 5:
            base_limit -= 1.0
        
        return base_limit
    
    elif regulation == RegulationType.FAR_135:
        return FAR_135_LIMITS["max_duty_time_daily"]
    
    else:  # FAR 91 - more flexible
        return 16.0  # Reasonable limit for Part 91


def calculate_min_rest_time(
    regulation: RegulationType,
    preceding_duty_hours: float,
    time_zone_crossings: int = 0
) -> float:
    """
    Calculate minimum required rest time.
    
    Args:
        regulation: Type of regulation to apply
        preceding_duty_hours: Hours of preceding duty period
        time_zone_crossings: Number of time zones crossed
        
    Returns:
        Minimum rest time in hours
    """
    if regulation == RegulationType.FAR_117:
        base_rest = FAR_117_LIMITS["min_rest_period"]
        
        # Extended rest for long duty periods
        if preceding_duty_hours > 13.0:
            base_rest = 12.0
        
        # Additional rest for time zone crossings
        base_rest += min(time_zone_crossings * 0.5, 2.0)
        
        return base_rest
    
    else:
        return FAR_135_LIMITS["min_rest_period"]


def check_duty_time_compliance(
    crew_member_id: int,
    proposed_duty_start: datetime,
    proposed_duty_end: datetime,
    flight_time: float,
    regulation: RegulationType = RegulationType.FAR_117
) -> Tuple[bool, List[str]]:
    """
    Check if proposed duty period complies with regulations.
    
    Args:
        crew_member_id: ID of crew member
        proposed_duty_start: Start of proposed duty
        proposed_duty_end: End of proposed duty
        flight_time: Flight time within duty period
        regulation: Regulation type to apply
        
    Returns:
        Tuple of (is_compliant, list_of_violations)
    """
    violations = []
    
    # Calculate duty time
    duty_time = (proposed_duty_end - proposed_duty_start).total_seconds() / 3600
    
    # Check maximum duty time
    max_duty = calculate_max_duty_time(regulation, 1, proposed_duty_start)
    if duty_time > max_duty:
        violations.append(f"Duty time {duty_time:.1f}h exceeds maximum {max_duty:.1f}h")
    
    # Check maximum flight time
    if regulation == RegulationType.FAR_117:
        max_flight = FAR_117_LIMITS["max_flight_time_per_duty"]
    else:
        max_flight = FAR_135_LIMITS["max_flight_time_daily"]
    
    if flight_time > max_flight:
        violations.append(f"Flight time {flight_time:.1f}h exceeds maximum {max_flight:.1f}h")
    
    # TODO: Check rest requirements (would need access to previous duty periods)
    # This would require database queries to check recent duty history
    
    return len(violations) == 0, violations


def calculate_crew_costs(
    crew_assignments: List[Dict],
    base_hourly_rates: Dict[str, float] = None
) -> Dict[str, float]:
    """
    Calculate crew costs for flight assignments.
    
    Args:
        crew_assignments: List of crew assignment dictionaries
        base_hourly_rates: Base hourly rates by position
        
    Returns:
        Dictionary with cost breakdown
    """
    if base_hourly_rates is None:
        base_hourly_rates = {
            "PIC": 150.0,  # $150/hour
            "SIC": 100.0,  # $100/hour
            "FA": 75.0,    # $75/hour
        }
    
    costs = {
        "crew_costs": 0.0,
        "overtime_costs": 0.0,
        "per_diem": 0.0,
        "total_costs": 0.0
    }
    
    for assignment in crew_assignments:
        position = assignment.get("position", "PIC")
        duty_hours = assignment.get("duty_hours", 0.0)
        flight_time = assignment.get("flight_time", 0.0)
        
        # Base pay (minimum 4 hours or actual duty time)
        pay_hours = max(4.0, duty_hours)
        base_rate = base_hourly_rates.get(position, 100.0)
        
        crew_cost = pay_hours * base_rate
        costs["crew_costs"] += crew_cost
        
        # Overtime (over 8 hours at 1.5x rate)
        if duty_hours > 8.0:
            overtime_hours = duty_hours - 8.0
            overtime_cost = overtime_hours * base_rate * 0.5  # Additional 0.5x
            costs["overtime_costs"] += overtime_cost
        
        # Per diem (simplified - $50/day for overnight trips)
        if duty_hours > 12.0:  # Assume overnight
            costs["per_diem"] += 50.0
    
    costs["total_costs"] = costs["crew_costs"] + costs["overtime_costs"] + costs["per_diem"]
    
    return costs


def get_crew_scheduling_summary() -> Dict[str, any]:
    """Get summary of crew scheduling rules and capabilities."""
    return {
        "regulations_supported": [reg.value for reg in RegulationType],
        "crew_positions": [pos.value for pos in CrewPosition],
        "max_duty_hours": {
            "FAR_117": "9-14 hours (based on flight segments)",
            "FAR_135": "14 hours",
            "FAR_91": "16 hours (recommended)"
        },
        "min_rest_hours": {
            "FAR_117": "10-12 hours (based on duty length)",
            "FAR_135": "10 hours",
            "FAR_91": "8 hours (recommended)"
        },
        "aircraft_requirements": AIRCRAFT_CREW_REQUIREMENTS,
        "cost_factors": [
            "Base hourly rates by position",
            "Overtime (>8 hours at 1.5x)",
            "Per diem for overnight trips",
            "Minimum 4-hour pay guarantee"
        ]
    }
