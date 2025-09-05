"""
Flight plan validation rules and configurable thresholds.
"""
import re
from typing import Dict, Optional, Tuple


# Aircraft category runway requirements (feet)
RUNWAY_REQUIREMENTS: Dict[str, int] = {
    "piston": 3000,
    "turboprop": 4000,
    "light_jet": 4500,
    "midsize_jet": 5000,
    "super_mid": 5500,
    "large_cabin": 6000,
    "ultra_long": 6500,
}

# Default runway requirement if category unknown
DEFAULT_RUNWAY_REQUIREMENT = 5000

# Wind limits (knots)
CROSSWIND_LIMIT_KTS = 20
TAILWIND_LIMIT_KTS = 10

# IFR alternate requirements (US 91.169 "1-2-3" rule simplified)
ALTERNATE_CEILING_THRESHOLD_FT = 2000
ALTERNATE_VISIBILITY_THRESHOLD_SM = 3.0

# Range calculation factors
ROUTE_DISTANCE_FUDGE_FACTOR = 1.05  # 5% routing overhead
AIRCRAFT_RANGE_RESERVE_FACTOR = 0.90  # 10% reserve required

# Minimum flight time
MIN_FLIGHT_TIME_MINUTES = 10

# Aircraft type to category mapping patterns (order matters - more specific first)
AIRCRAFT_TYPE_PATTERNS: Dict[str, str] = {
    # Turboprops (check before other patterns)
    r"TBM": "turboprop",
    r"PC12": "turboprop", 
    r"King\d+": "turboprop",  # King350, King200, etc.
    r"BE20": "turboprop",
    r"MU2": "turboprop",
    r"DHC6|DHC8": "turboprop",
    r"AT72|AT42": "turboprop",
    
    # Piston aircraft
    r"C172|C182|C206": "piston",
    r"PA28|PA32": "piston",
    r"BE35|BE36": "piston",
    
    # Specific aircraft patterns (most specific first)
    r"C560": "midsize_jet",
    r"C680": "super_mid",
    
    # Light jets
    r"C25": "light_jet",
    r"C56[^0]": "light_jet",  # C56X but not C560
    r"C68[^0]": "light_jet",  # C68X but not C680
    r"C75": "light_jet",
    r"LJ": "light_jet",
    r"HDJT": "light_jet",
    r"E50P": "light_jet",
    
    # Midsize jets
    r"LR60|LR75": "midsize_jet",
    r"H25": "midsize_jet",
    
    # Super mid jets
    r"^G280|^G350": "super_mid",  # Use ^ to match start of string
    r"F900|F2TH": "super_mid",
    r"CL60": "super_mid",
    
    # Large cabin jets
    r"G450|G550|G650": "large_cabin",
    r"F7X|FA7X": "large_cabin",
    r"GL5T|GL6T": "large_cabin",
    
    # Ultra long range
    r"G700|G800": "ultra_long",
    r"B748": "ultra_long",
}


def get_runway_requirement(aircraft_category: Optional[str]) -> int:
    """
    Get runway length requirement for aircraft category.
    
    Args:
        aircraft_category: Aircraft category or None
        
    Returns:
        Required runway length in feet
    """
    if aircraft_category and aircraft_category in RUNWAY_REQUIREMENTS:
        return RUNWAY_REQUIREMENTS[aircraft_category]
    return DEFAULT_RUNWAY_REQUIREMENT


def infer_aircraft_category(aircraft_type: str, hint: Optional[str] = None) -> str:
    """
    Infer aircraft category from aircraft type using pattern matching.
    
    Args:
        aircraft_type: Aircraft type designation (e.g., C560, G550)
        hint: Optional category hint to use if provided
        
    Returns:
        Inferred aircraft category
    """
    if hint and hint in RUNWAY_REQUIREMENTS:
        return hint
        
    aircraft_type_upper = aircraft_type.upper()
    
    for pattern, category in AIRCRAFT_TYPE_PATTERNS.items():
        if re.search(pattern, aircraft_type_upper):
            return category
            
    # Default to midsize_jet if no match found
    return "midsize_jet"


def check_alternate_required(ceiling_ft: Optional[int], visibility_sm: Optional[float]) -> bool:
    """
    Check if alternate airport is required based on weather conditions.
    Implements simplified US 91.169 "1-2-3" rule.
    
    Args:
        ceiling_ft: Destination ceiling in feet
        visibility_sm: Destination visibility in statute miles
        
    Returns:
        True if alternate is required
    """
    if ceiling_ft is None and visibility_sm is None:
        return False
        
    if ceiling_ft is not None and ceiling_ft < ALTERNATE_CEILING_THRESHOLD_FT:
        return True
        
    if visibility_sm is not None and visibility_sm < ALTERNATE_VISIBILITY_THRESHOLD_SM:
        return True
        
    return False


def check_wind_limits(crosswind_kts: Optional[float], tailwind_kts: Optional[float]) -> Tuple[bool, bool]:
    """
    Check if wind components exceed limits.
    
    Args:
        crosswind_kts: Crosswind component in knots
        tailwind_kts: Tailwind component in knots
        
    Returns:
        Tuple of (crosswind_exceeded, tailwind_exceeded)
    """
    crosswind_exceeded = crosswind_kts is not None and abs(crosswind_kts) > CROSSWIND_LIMIT_KTS
    tailwind_exceeded = tailwind_kts is not None and tailwind_kts > TAILWIND_LIMIT_KTS
    
    return crosswind_exceeded, tailwind_exceeded


def calculate_route_distance(gc_distance_nm: float) -> float:
    """
    Calculate estimated route distance with routing overhead.
    
    Args:
        gc_distance_nm: Great circle distance in nautical miles
        
    Returns:
        Estimated route distance with routing overhead
    """
    return gc_distance_nm * ROUTE_DISTANCE_FUDGE_FACTOR


def check_range_adequate(route_distance_nm: float, aircraft_range_nm: int) -> bool:
    """
    Check if aircraft range is adequate for route with reserves.
    
    Args:
        route_distance_nm: Route distance in nautical miles
        aircraft_range_nm: Aircraft maximum range in nautical miles
        
    Returns:
        True if range is adequate
    """
    usable_range_nm = aircraft_range_nm * AIRCRAFT_RANGE_RESERVE_FACTOR
    return route_distance_nm <= usable_range_nm
