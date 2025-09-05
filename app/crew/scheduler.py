"""
Crew scheduling algorithms and assignment logic.
"""
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from app.crew.regulations import (
    get_crew_requirements, 
    check_duty_time_compliance, 
    RegulationType,
    calculate_crew_costs
)


@dataclass
class CrewMemberInfo:
    """Crew member information for scheduling."""
    id: int
    employee_id: str
    name: str
    position: str
    base_airport: str
    type_ratings: List[str]
    total_hours: float
    pic_hours: float
    active: bool
    current_location: Optional[str] = None
    last_duty_end: Optional[datetime] = None


@dataclass
class FlightInfo:
    """Flight information for crew scheduling."""
    id: int
    flight_number: str
    origin_icao: str
    destination_icao: str
    aircraft_type: str
    aircraft_category: str
    scheduled_departure: datetime
    scheduled_arrival: datetime
    passenger_count: int = 0
    crew_requirements: Optional[Dict[str, bool]] = None


@dataclass
class CrewAssignmentResult:
    """Result of crew assignment attempt."""
    success: bool
    assignments: List[Dict]
    issues: List[str]
    costs: Dict[str, float]
    alternative_crews: List[Dict] = None


class CrewScheduler:
    """Main crew scheduling engine."""
    
    def __init__(self):
        self.regulation_type = RegulationType.FAR_117
        self.min_experience_hours = {
            "PIC": 1500,  # Minimum hours for PIC
            "SIC": 250,   # Minimum hours for SIC
            "FA": 0       # No minimum for FA
        }
    
    def find_available_crew(
        self,
        flight: FlightInfo,
        crew_pool: List[CrewMemberInfo],
        buffer_hours: float = 2.0
    ) -> CrewAssignmentResult:
        """
        Find and assign crew for a flight.
        
        Args:
            flight: Flight information
            crew_pool: Available crew members
            buffer_hours: Buffer time before/after flight
            
        Returns:
            CrewAssignmentResult with assignments or issues
        """
        # Determine crew requirements
        if not flight.crew_requirements:
            flight.crew_requirements = get_crew_requirements(
                flight.aircraft_category,
                flight.passenger_count
            )
        
        # Calculate duty period
        duty_start = flight.scheduled_departure - timedelta(hours=buffer_hours)
        duty_end = flight.scheduled_arrival + timedelta(hours=buffer_hours)
        flight_time = (flight.scheduled_arrival - flight.scheduled_departure).total_seconds() / 3600
        
        assignments = []
        issues = []
        
        # Find PIC (Pilot in Command)
        if flight.crew_requirements.get("pic", True):
            pic = self._find_qualified_pilot(
                crew_pool, "PIC", flight, duty_start, duty_end, flight_time
            )
            if pic:
                assignments.append({
                    "crew_member_id": pic.id,
                    "position": "PIC",
                    "name": pic.name,
                    "duty_start": duty_start,
                    "duty_end": duty_end,
                    "flight_time": flight_time,
                    "duty_hours": (duty_end - duty_start).total_seconds() / 3600
                })
                # Remove from available pool
                crew_pool = [c for c in crew_pool if c.id != pic.id]
            else:
                issues.append("No qualified PIC available")
        
        # Find SIC (Second in Command)
        if flight.crew_requirements.get("sic", False):
            sic = self._find_qualified_pilot(
                crew_pool, "SIC", flight, duty_start, duty_end, flight_time
            )
            if sic:
                assignments.append({
                    "crew_member_id": sic.id,
                    "position": "SIC",
                    "name": sic.name,
                    "duty_start": duty_start,
                    "duty_end": duty_end,
                    "flight_time": flight_time,
                    "duty_hours": (duty_end - duty_start).total_seconds() / 3600
                })
                crew_pool = [c for c in crew_pool if c.id != sic.id]
            else:
                issues.append("No qualified SIC available")
        
        # Find Flight Attendant
        if flight.crew_requirements.get("fa", False):
            fa = self._find_qualified_fa(
                crew_pool, flight, duty_start, duty_end, flight_time
            )
            if fa:
                assignments.append({
                    "crew_member_id": fa.id,
                    "position": "FA",
                    "name": fa.name,
                    "duty_start": duty_start,
                    "duty_end": duty_end,
                    "flight_time": flight_time,
                    "duty_hours": (duty_end - duty_start).total_seconds() / 3600
                })
            else:
                issues.append("No qualified Flight Attendant available")
        
        # Calculate costs
        costs = calculate_crew_costs(assignments)
        
        success = len(issues) == 0
        
        return CrewAssignmentResult(
            success=success,
            assignments=assignments,
            issues=issues,
            costs=costs
        )
    
    def _find_qualified_pilot(
        self,
        crew_pool: List[CrewMemberInfo],
        position: str,
        flight: FlightInfo,
        duty_start: datetime,
        duty_end: datetime,
        flight_time: float
    ) -> Optional[CrewMemberInfo]:
        """Find qualified pilot for specific position."""
        
        qualified_pilots = []
        
        for pilot in crew_pool:
            # Check basic qualifications
            if not pilot.active:
                continue
            
            if pilot.position not in [position, "PIC"]:  # PIC can fly SIC
                continue
            
            # Check type rating
            if not self._has_type_rating(pilot, flight.aircraft_type):
                continue
            
            # Check minimum experience
            min_hours = self.min_experience_hours.get(position, 0)
            pilot_hours = pilot.pic_hours if position == "PIC" else pilot.total_hours
            
            if pilot_hours < min_hours:
                continue
            
            # Check duty time compliance
            compliant, violations = check_duty_time_compliance(
                pilot.id, duty_start, duty_end, flight_time, self.regulation_type
            )
            
            if not compliant:
                continue
            
            # Check availability (simplified - would need database check)
            if not self._is_available(pilot, duty_start, duty_end):
                continue
            
            qualified_pilots.append(pilot)
        
        if not qualified_pilots:
            return None
        
        # Select best pilot based on criteria
        return self._select_best_pilot(qualified_pilots, flight, position)
    
    def _find_qualified_fa(
        self,
        crew_pool: List[CrewMemberInfo],
        flight: FlightInfo,
        duty_start: datetime,
        duty_end: datetime,
        flight_time: float
    ) -> Optional[CrewMemberInfo]:
        """Find qualified flight attendant."""
        
        for fa in crew_pool:
            if not fa.active or fa.position != "FA":
                continue
            
            # Check duty time compliance
            compliant, violations = check_duty_time_compliance(
                fa.id, duty_start, duty_end, flight_time, self.regulation_type
            )
            
            if not compliant:
                continue
            
            # Check availability
            if not self._is_available(fa, duty_start, duty_end):
                continue
            
            return fa
        
        return None
    
    def _has_type_rating(self, pilot: CrewMemberInfo, aircraft_type: str) -> bool:
        """Check if pilot has type rating for aircraft."""
        return aircraft_type.upper() in [rating.upper() for rating in pilot.type_ratings]
    
    def _is_available(
        self, 
        crew_member: CrewMemberInfo, 
        duty_start: datetime, 
        duty_end: datetime
    ) -> bool:
        """Check if crew member is available (simplified)."""
        # In real implementation, this would check:
        # - Crew availability records
        # - Existing assignments
        # - Rest requirements from previous duties
        # - Vacation/training schedules
        
        # For demo, check if enough rest from last duty
        if crew_member.last_duty_end:
            time_since_duty = duty_start - crew_member.last_duty_end
            min_rest = timedelta(hours=10)  # Minimum rest
            
            if time_since_duty < min_rest:
                return False
        
        return True
    
    def _select_best_pilot(
        self, 
        candidates: List[CrewMemberInfo], 
        flight: FlightInfo, 
        position: str
    ) -> CrewMemberInfo:
        """Select best pilot from qualified candidates."""
        
        # Scoring criteria
        def score_pilot(pilot):
            score = 0
            
            # Experience bonus
            if position == "PIC":
                score += min(pilot.pic_hours / 100, 50)  # Up to 50 points for experience
            else:
                score += min(pilot.total_hours / 100, 30)
            
            # Base proximity bonus
            if pilot.base_airport == flight.origin_icao:
                score += 20
            
            # Current location bonus (if at origin)
            if pilot.current_location == flight.origin_icao:
                score += 15
            
            # Type rating experience bonus (simplified)
            if flight.aircraft_type.upper() in [r.upper() for r in pilot.type_ratings]:
                score += 10
            
            return score
        
        # Sort by score (highest first)
        candidates.sort(key=score_pilot, reverse=True)
        
        return candidates[0]
    
    def optimize_crew_schedule(
        self,
        flights: List[FlightInfo],
        crew_pool: List[CrewMemberInfo],
        optimization_goals: List[str] = None
    ) -> Dict[str, any]:
        """
        Optimize crew assignments across multiple flights.
        
        Args:
            flights: List of flights to schedule
            crew_pool: Available crew members
            optimization_goals: Goals like 'minimize_cost', 'maximize_utilization'
            
        Returns:
            Optimization results with assignments and metrics
        """
        if optimization_goals is None:
            optimization_goals = ['minimize_cost', 'maximize_coverage']
        
        # Sort flights by departure time
        flights.sort(key=lambda f: f.scheduled_departure)
        
        assignments_by_flight = {}
        total_costs = 0.0
        unassigned_flights = []
        crew_utilization = {crew.id: 0.0 for crew in crew_pool}
        
        # Greedy assignment approach
        available_crew = crew_pool.copy()
        
        for flight in flights:
            result = self.find_available_crew(flight, available_crew.copy())
            
            if result.success:
                assignments_by_flight[flight.id] = result
                total_costs += result.costs['total_costs']
                
                # Update crew utilization
                for assignment in result.assignments:
                    crew_id = assignment['crew_member_id']
                    duty_hours = assignment['duty_hours']
                    crew_utilization[crew_id] += duty_hours
                
                # Remove assigned crew from available pool temporarily
                # (This is simplified - real optimization would consider crew recovery)
                assigned_crew_ids = {a['crew_member_id'] for a in result.assignments}
                available_crew = [c for c in available_crew if c.id not in assigned_crew_ids]
                
            else:
                unassigned_flights.append({
                    'flight': flight,
                    'issues': result.issues
                })
        
        # Calculate metrics
        coverage_rate = len(assignments_by_flight) / len(flights) if flights else 0
        avg_utilization = sum(crew_utilization.values()) / len(crew_pool) if crew_pool else 0
        
        return {
            'assignments': assignments_by_flight,
            'total_cost': total_costs,
            'coverage_rate': coverage_rate,
            'avg_crew_utilization': avg_utilization,
            'unassigned_flights': unassigned_flights,
            'crew_utilization': crew_utilization,
            'metrics': {
                'flights_scheduled': len(assignments_by_flight),
                'total_flights': len(flights),
                'total_crew': len(crew_pool),
                'cost_per_flight': total_costs / len(flights) if flights else 0
            }
        }


def create_sample_crew_pool() -> List[CrewMemberInfo]:
    """Create sample crew pool for demonstration."""
    return [
        CrewMemberInfo(
            id=1, employee_id="PIC001", name="Captain John Smith", position="PIC",
            base_airport="KDFW", type_ratings=["C560", "G550", "C25B"],
            total_hours=8500, pic_hours=6000, active=True
        ),
        CrewMemberInfo(
            id=2, employee_id="PIC002", name="Captain Sarah Johnson", position="PIC",
            base_airport="KLAX", type_ratings=["G550", "F7X", "C680"],
            total_hours=12000, pic_hours=8500, active=True
        ),
        CrewMemberInfo(
            id=3, employee_id="SIC001", name="First Officer Mike Davis", position="SIC",
            base_airport="KJFK", type_ratings=["C560", "C25B", "LR60"],
            total_hours=3500, pic_hours=500, active=True
        ),
        CrewMemberInfo(
            id=4, employee_id="SIC002", name="First Officer Lisa Chen", position="SIC",
            base_airport="KDFW", type_ratings=["G550", "C680", "F7X"],
            total_hours=4200, pic_hours=800, active=True
        ),
        CrewMemberInfo(
            id=5, employee_id="FA001", name="Flight Attendant Robert Wilson", position="FA",
            base_airport="KLAX", type_ratings=[], 
            total_hours=2500, pic_hours=0, active=True
        ),
        CrewMemberInfo(
            id=6, employee_id="FA002", name="Flight Attendant Emma Thompson", position="FA",
            base_airport="KJFK", type_ratings=[],
            total_hours=1800, pic_hours=0, active=True
        )
    ]


def create_sample_flights() -> List[FlightInfo]:
    """Create sample flights for demonstration."""
    base_time = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    
    return [
        FlightInfo(
            id=1, flight_number="ITPS101", origin_icao="KDFW", destination_icao="KLAX",
            aircraft_type="C560", aircraft_category="midsize_jet",
            scheduled_departure=base_time + timedelta(hours=2),
            scheduled_arrival=base_time + timedelta(hours=5, minutes=30),
            passenger_count=6
        ),
        FlightInfo(
            id=2, flight_number="ITPS102", origin_icao="KJFK", destination_icao="KBOS",
            aircraft_type="G550", aircraft_category="large_cabin",
            scheduled_departure=base_time + timedelta(hours=3),
            scheduled_arrival=base_time + timedelta(hours=4, minutes=15),
            passenger_count=12
        ),
        FlightInfo(
            id=3, flight_number="ITPS103", origin_icao="KLAX", destination_icao="KASE",
            aircraft_type="C25B", aircraft_category="light_jet",
            scheduled_departure=base_time + timedelta(hours=4),
            scheduled_arrival=base_time + timedelta(hours=6),
            passenger_count=4
        )
    ]
