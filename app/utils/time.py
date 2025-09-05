"""
Time utility functions for flight plan validation.
"""
from datetime import datetime
from typing import Optional


def parse_iso_datetime(dt_str: str) -> Optional[datetime]:
    """
    Parse ISO 8601 datetime string to datetime object.
    
    Args:
        dt_str: ISO 8601 formatted datetime string
        
    Returns:
        datetime object or None if parsing fails
    """
    try:
        # Handle various ISO 8601 formats
        if dt_str.endswith('Z'):
            # UTC timezone indicator
            return datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
        elif '+' in dt_str[-6:] or dt_str[-6] == '-':
            # Timezone offset present
            return datetime.fromisoformat(dt_str)
        else:
            # Assume UTC if no timezone info
            return datetime.fromisoformat(dt_str + '+00:00')
    except (ValueError, TypeError):
        return None


def validate_time_sequence(etd: datetime, eta: datetime, min_flight_minutes: int = 10) -> bool:
    """
    Validate that ETA is after ETD with minimum flight time.
    
    Args:
        etd: Estimated time of departure
        eta: Estimated time of arrival  
        min_flight_minutes: Minimum flight time in minutes
        
    Returns:
        True if time sequence is valid
    """
    if eta <= etd:
        return False
        
    flight_duration = (eta - etd).total_seconds() / 60  # minutes
    return flight_duration >= min_flight_minutes
