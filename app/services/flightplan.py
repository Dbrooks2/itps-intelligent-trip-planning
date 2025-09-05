"""
Flight plan service layer providing airport data and runway selection.
"""
import csv
import os
from typing import Optional, Dict, Any, List
from app.db.models import Airport, Runway
from app.validation.rules import infer_aircraft_category


class AirportService:
    """Service for airport data management with CSV fallback."""
    
    def __init__(self):
        self._csv_airports: Optional[Dict[str, Dict[str, Any]]] = None
        self._csv_loaded = False
    
    def _load_csv_data(self) -> Dict[str, Dict[str, Any]]:
        """Load airport data from CSV file as fallback."""
        if self._csv_airports is not None:
            return self._csv_airports
            
        self._csv_airports = {}
        
        # Try enhanced data first, then NASR, then original
        csv_paths = [
            os.path.join("data", "samples", "airports_enhanced.csv"),
            os.path.join("data", "samples", "airports_nasr.csv"),
            os.path.join("data", "samples", "airports_min.csv")
        ]
        
        for csv_path in csv_paths:
            if os.path.exists(csv_path):
                try:
                    with open(csv_path, 'r', encoding='utf-8') as f:
                        reader = csv.DictReader(f)
                        for row in reader:
                            icao = row['icao'].upper()
                            self._csv_airports[icao] = {
                                'icao': icao,
                                'name': row['name'],
                                'country': row['country'],
                                'lat': float(row['lat']),
                                'lon': float(row['lon']),
                                'longest_runway_ft': int(row['longest_runway_ft']),
                                'runway_idents': row['runway_idents']
                            }
                    self._csv_loaded = True
                    print(f"✅ Loaded {len(self._csv_airports)} airports from {csv_path}")
                    break
                except (FileNotFoundError, ValueError, KeyError) as e:
                    print(f"Warning: Could not load airport CSV data from {csv_path}: {e}")
                    continue
                
        return self._csv_airports
    
    def get_airport(self, icao: str, db_session=None) -> Optional[Dict[str, Any]]:
        """
        Get airport information by ICAO code.
        
        Args:
            icao: ICAO airport code
            db_session: Database session (optional, falls back to CSV)
            
        Returns:
            Airport data dictionary or None if not found
        """
        icao = icao.upper()
        
        # Try database first if session provided
        if db_session:
            try:
                airport = db_session.query(Airport).filter(Airport.icao == icao).first()
                if airport:
                    return {
                        'icao': airport.icao,
                        'name': airport.name,
                        'country': airport.country,
                        'lat': airport.lat,
                        'lon': airport.lon,
                        'longest_runway_ft': airport.longest_runway_ft,
                        'runway_idents': airport.runway_idents
                    }
            except Exception as e:
                print(f"Database query failed for {icao}: {e}")
        
        # Fallback to CSV data
        csv_data = self._load_csv_data()
        return csv_data.get(icao)
    
    def pick_runway(self, airport_data: Dict[str, Any], selected_ident: Optional[str] = None) -> tuple[Optional[str], Optional[int]]:
        """
        Select runway for the airport.
        
        Args:
            airport_data: Airport data dictionary
            selected_ident: Preferred runway identifier
            
        Returns:
            Tuple of (runway_ident, runway_length_ft)
        """
        if not airport_data:
            return None, None
            
        runway_idents = airport_data.get('runway_idents', '').split(';')
        runway_idents = [r.strip() for r in runway_idents if r.strip()]
        
        # If specific runway requested, check if it exists
        if selected_ident:
            for ident in runway_idents:
                if ident.upper() == selected_ident.upper():
                    # For this demo, assume selected runway has the longest length
                    # In a real system, we'd have detailed runway data
                    return ident, airport_data.get('longest_runway_ft')
        
        # Default to longest runway (first one listed is typically the longest)
        if runway_idents:
            return runway_idents[0], airport_data.get('longest_runway_ft')
            
        return None, None


class FlightPlanService:
    """Main flight plan service orchestrating validation data."""
    
    def __init__(self):
        self.airport_service = AirportService()
    
    def get_airport_data(self, icao: str, db_session=None) -> Optional[Dict[str, Any]]:
        """Get airport data by ICAO code."""
        return self.airport_service.get_airport(icao, db_session)
    
    def select_runway(self, airport_data: Dict[str, Any], selected_runway: Optional[str] = None) -> tuple[Optional[str], Optional[int]]:
        """Select appropriate runway for airport."""
        return self.airport_service.pick_runway(airport_data, selected_runway)
    
    def determine_aircraft_category(self, aircraft_type: str, provided_category: Optional[str] = None) -> str:
        """Determine aircraft category from type and optional hint."""
        return infer_aircraft_category(aircraft_type, provided_category)
    
    def validate_airports_exist(self, origin_icao: str, dest_icao: str, alt_icao: Optional[str] = None, db_session=None) -> List[str]:
        """
        Validate that required airports exist in our data.
        
        Args:
            origin_icao: Origin airport ICAO
            dest_icao: Destination airport ICAO  
            alt_icao: Optional alternate airport ICAO
            db_session: Optional database session
            
        Returns:
            List of missing airport ICAO codes
        """
        missing = []
        
        if not self.get_airport_data(origin_icao, db_session):
            missing.append(origin_icao)
            
        if not self.get_airport_data(dest_icao, db_session):
            missing.append(dest_icao)
            
        if alt_icao and not self.get_airport_data(alt_icao, db_session):
            missing.append(alt_icao)
            
        return missing


# Global service instance
flight_plan_service = FlightPlanService()
