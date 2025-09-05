"""
Continuous weather and NOTAM monitoring system.
Monitors active flight legs and triggers alerts for risk changes.
"""
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import json

from app.weather.metar_parser import METARParser, ParsedWeather
from app.weather.notam_parser import NOTAMParser, ParsedNOTAM
from app.weather.risk_assessment import WeatherRiskAssessor, RiskLevel, FlightLegRisk


class AlertType(Enum):
    """Types of weather alerts."""
    RISK_INCREASE = "risk_increase"
    RISK_DECREASE = "risk_decrease"
    NEW_NOTAM = "new_notam"
    WEATHER_CHANGE = "weather_change"
    FORECAST_UPDATE = "forecast_update"
    THRESHOLD_EXCEEDED = "threshold_exceeded"


class AlertPriority(Enum):
    """Alert priority levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


@dataclass
class MonitoredFlight:
    """Flight being monitored for weather/NOTAM changes."""
    flight_id: str
    flight_number: str
    origin: str
    destination: str
    scheduled_departure: datetime
    scheduled_arrival: datetime
    aircraft_type: str = ""
    
    # Monitoring window (ETA ± 2 hours)
    monitoring_start: datetime = None
    monitoring_end: datetime = None
    
    # Current risk assessment
    current_risk: Optional[FlightLegRisk] = None
    last_assessment_time: Optional[datetime] = None
    
    # Alert history
    alerts_sent: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if not self.monitoring_start:
            self.monitoring_start = self.scheduled_departure - timedelta(hours=2)
        if not self.monitoring_end:
            self.monitoring_end = self.scheduled_arrival + timedelta(hours=2)


@dataclass
class WeatherAlert:
    """Weather/NOTAM alert."""
    alert_id: str
    flight_id: str
    alert_type: AlertType
    priority: AlertPriority
    
    # Alert content
    title: str
    message: str
    affected_airport: str
    
    # Risk information
    previous_risk: Optional[RiskLevel] = None
    current_risk: Optional[RiskLevel] = None
    risk_factors: List[str] = field(default_factory=list)
    
    # Recommendations
    recommendations: List[str] = field(default_factory=list)
    alternate_airports: List[str] = field(default_factory=list)
    
    # Recipients
    notify_dispatcher: bool = True
    notify_crew: bool = False
    notify_client: bool = False
    
    # Timing
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None


class WeatherMonitor:
    """Continuous weather and NOTAM monitoring system."""
    
    def __init__(self):
        self.metar_parser = METARParser()
        self.notam_parser = NOTAMParser()
        self.risk_assessor = WeatherRiskAssessor()
        
        # Monitored flights
        self.monitored_flights: Dict[str, MonitoredFlight] = {}
        
        # Alert handlers
        self.alert_handlers: List[Callable[[WeatherAlert], None]] = []
        
        # Monitoring configuration
        self.monitoring_interval = 300  # 5 minutes
        self.risk_threshold_increase = 1  # Alert if risk increases by 1 level
        
        # Data sources (simulated)
        self.weather_cache: Dict[str, ParsedWeather] = {}
        self.notam_cache: Dict[str, List[ParsedNOTAM]] = {}
        
        # Monitoring state
        self.is_monitoring = False
        self.last_update_time: Optional[datetime] = None
    
    def add_flight(self, flight: MonitoredFlight) -> None:
        """Add a flight to the monitoring system."""
        self.monitored_flights[flight.flight_id] = flight
        
        # Perform initial risk assessment
        self._perform_initial_assessment(flight)
        
        print(f"✅ Added flight {flight.flight_number} ({flight.flight_id}) to monitoring")
        print(f"   Route: {flight.origin} → {flight.destination}")
        print(f"   Monitoring: {flight.monitoring_start.strftime('%H:%M')} - {flight.monitoring_end.strftime('%H:%M')}")
    
    def remove_flight(self, flight_id: str) -> None:
        """Remove a flight from monitoring."""
        if flight_id in self.monitored_flights:
            flight = self.monitored_flights.pop(flight_id)
            print(f"🔄 Removed flight {flight.flight_number} from monitoring")
    
    def add_alert_handler(self, handler: Callable[[WeatherAlert], None]) -> None:
        """Add an alert handler function."""
        self.alert_handlers.append(handler)
    
    async def start_monitoring(self) -> None:
        """Start continuous monitoring loop."""
        self.is_monitoring = True
        print("🚀 Starting weather monitoring system...")
        
        while self.is_monitoring:
            try:
                await self._monitoring_cycle()
                await asyncio.sleep(self.monitoring_interval)
            except Exception as e:
                print(f"❌ Monitoring error: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error
    
    def stop_monitoring(self) -> None:
        """Stop the monitoring system."""
        self.is_monitoring = False
        print("⏹️  Weather monitoring stopped")
    
    async def _monitoring_cycle(self) -> None:
        """Perform one monitoring cycle."""
        current_time = datetime.utcnow()
        
        # Clean up expired flights
        self._cleanup_expired_flights(current_time)
        
        if not self.monitored_flights:
            return
        
        print(f"\n🔍 Weather monitoring cycle at {current_time.strftime('%H:%M:%S')}")
        print(f"   Monitoring {len(self.monitored_flights)} flights")
        
        # Update weather and NOTAM data
        await self._update_weather_data()
        await self._update_notam_data()
        
        # Check each monitored flight
        for flight_id, flight in self.monitored_flights.items():
            if self._is_flight_in_monitoring_window(flight, current_time):
                await self._check_flight_conditions(flight)
        
        self.last_update_time = current_time
    
    async def _update_weather_data(self) -> None:
        """Update weather data for monitored airports."""
        airports = set()
        for flight in self.monitored_flights.values():
            airports.add(flight.origin)
            airports.add(flight.destination)
        
        # Simulate weather data updates
        for airport in airports:
            # In production, this would fetch real METAR/TAF data
            weather_data = self._simulate_weather_update(airport)
            if weather_data:
                self.weather_cache[airport] = weather_data
    
    async def _update_notam_data(self) -> None:
        """Update NOTAM data for monitored airports."""
        airports = set()
        for flight in self.monitored_flights.values():
            airports.add(flight.origin)
            airports.add(flight.destination)
        
        # Simulate NOTAM data updates
        for airport in airports:
            # In production, this would fetch real NOTAM data
            notam_data = self._simulate_notam_update(airport)
            if notam_data:
                self.notam_cache[airport] = notam_data
    
    async def _check_flight_conditions(self, flight: MonitoredFlight) -> None:
        """Check weather conditions for a specific flight."""
        try:
            # Get current weather and NOTAMs
            origin_weather = self.weather_cache.get(flight.origin)
            dest_weather = self.weather_cache.get(flight.destination)
            origin_notams = self.notam_cache.get(flight.origin, [])
            dest_notams = self.notam_cache.get(flight.destination, [])
            
            # Perform risk assessment
            new_risk = self.risk_assessor.assess_flight_leg_risk(
                leg_id=flight.flight_id,
                origin=flight.origin,
                destination=flight.destination,
                scheduled_departure=flight.scheduled_departure,
                scheduled_arrival=flight.scheduled_arrival,
                origin_weather=origin_weather,
                dest_weather=dest_weather,
                origin_notams=origin_notams,
                dest_notams=dest_notams
            )
            
            # Compare with previous assessment
            if flight.current_risk:
                await self._check_for_risk_changes(flight, flight.current_risk, new_risk)
            
            # Update flight risk
            flight.current_risk = new_risk
            flight.last_assessment_time = datetime.utcnow()
            
        except Exception as e:
            print(f"❌ Error checking conditions for flight {flight.flight_number}: {e}")
    
    async def _check_for_risk_changes(
        self, 
        flight: MonitoredFlight, 
        previous_risk: FlightLegRisk, 
        current_risk: FlightLegRisk
    ) -> None:
        """Check for significant risk changes and generate alerts."""
        
        # Define risk level values for comparison
        risk_values = {
            RiskLevel.LOW: 0,
            RiskLevel.MODERATE: 1,
            RiskLevel.HIGH: 2,
            RiskLevel.CRITICAL: 3
        }
        
        prev_level = risk_values[previous_risk.overall_leg_risk]
        curr_level = risk_values[current_risk.overall_leg_risk]
        
        # Check for risk increase
        if curr_level > prev_level:
            await self._generate_risk_increase_alert(flight, previous_risk, current_risk)
        
        # Check for specific condition changes
        await self._check_specific_conditions(flight, previous_risk, current_risk)
    
    async def _generate_risk_increase_alert(
        self, 
        flight: MonitoredFlight, 
        previous_risk: FlightLegRisk, 
        current_risk: FlightLegRisk
    ) -> None:
        """Generate alert for risk level increase."""
        
        # Determine priority based on new risk level
        priority_map = {
            RiskLevel.CRITICAL: AlertPriority.CRITICAL,
            RiskLevel.HIGH: AlertPriority.HIGH,
            RiskLevel.MODERATE: AlertPriority.MEDIUM,
            RiskLevel.LOW: AlertPriority.LOW
        }
        
        priority = priority_map[current_risk.overall_leg_risk]
        
        # Create alert
        alert = WeatherAlert(
            alert_id=f"RISK_{flight.flight_id}_{datetime.utcnow().strftime('%H%M%S')}",
            flight_id=flight.flight_id,
            alert_type=AlertType.RISK_INCREASE,
            priority=priority,
            title=f"Risk Increased: {flight.flight_number}",
            message=f"Risk level increased from {previous_risk.overall_leg_risk.value.upper()} to {current_risk.overall_leg_risk.value.upper()}",
            affected_airport=self._get_highest_risk_airport(current_risk),
            previous_risk=previous_risk.overall_leg_risk,
            current_risk=current_risk.overall_leg_risk,
            notify_dispatcher=True,
            notify_crew=(priority in [AlertPriority.CRITICAL, AlertPriority.HIGH]),
            notify_client=(priority == AlertPriority.CRITICAL)
        )
        
        # Add risk factors
        all_factors = []
        for risk_assessment in [current_risk.origin_risk, current_risk.destination_risk]:
            for factor in risk_assessment.risk_factors:
                if factor["level"] in ["high", "critical"]:
                    all_factors.append(f"{risk_assessment.airport}: {factor['description']}")
        
        alert.risk_factors = all_factors
        
        # Add recommendations
        all_recommendations = []
        all_recommendations.extend(current_risk.origin_risk.recommendations)
        all_recommendations.extend(current_risk.destination_risk.recommendations)
        alert.recommendations = list(set(all_recommendations))
        
        # Add alternates
        all_alternates = []
        all_alternates.extend(current_risk.origin_risk.alternate_airports)
        all_alternates.extend(current_risk.destination_risk.alternate_airports)
        alert.alternate_airports = list(set(all_alternates))
        
        # Send alert
        await self._send_alert(alert)
    
    async def _check_specific_conditions(
        self, 
        flight: MonitoredFlight, 
        previous_risk: FlightLegRisk, 
        current_risk: FlightLegRisk
    ) -> None:
        """Check for specific condition changes (visibility, ceiling, etc.)."""
        
        # Check for visibility drops at destination
        dest_weather = self.weather_cache.get(flight.destination)
        if dest_weather and dest_weather.visibility:
            vis = dest_weather.visibility.statute_miles
            if vis and vis <= 2.0:  # Visibility 2SM or less
                alert = WeatherAlert(
                    alert_id=f"VIS_{flight.flight_id}_{datetime.utcnow().strftime('%H%M%S')}",
                    flight_id=flight.flight_id,
                    alert_type=AlertType.THRESHOLD_EXCEEDED,
                    priority=AlertPriority.HIGH,
                    title=f"Low Visibility: {flight.destination}",
                    message=f"Visibility at {flight.destination} is {vis}SM → Propose alternates + notify dispatcher/client",
                    affected_airport=flight.destination,
                    current_risk=current_risk.overall_leg_risk,
                    alternate_airports=current_risk.destination_risk.alternate_airports,
                    notify_dispatcher=True,
                    notify_client=True
                )
                
                await self._send_alert(alert)
        
        # Check for new critical NOTAMs
        for airport in [flight.origin, flight.destination]:
            notams = self.notam_cache.get(airport, [])
            for notam in notams:
                if (notam.impact_level.value == "critical" and 
                    notam.notam_id not in flight.alerts_sent):
                    
                    alert = WeatherAlert(
                        alert_id=f"NOTAM_{flight.flight_id}_{notam.notam_id}",
                        flight_id=flight.flight_id,
                        alert_type=AlertType.NEW_NOTAM,
                        priority=AlertPriority.CRITICAL,
                        title=f"Critical NOTAM: {airport}",
                        message=f"New critical NOTAM at {airport}: {notam.subject}",
                        affected_airport=airport,
                        current_risk=current_risk.overall_leg_risk,
                        notify_dispatcher=True,
                        notify_crew=True
                    )
                    
                    flight.alerts_sent.append(notam.notam_id)
                    await self._send_alert(alert)
    
    async def _send_alert(self, alert: WeatherAlert) -> None:
        """Send alert to all registered handlers."""
        print(f"\n🚨 ALERT: {alert.title}")
        print(f"   Priority: {alert.priority.value.upper()}")
        print(f"   Message: {alert.message}")
        print(f"   Airport: {alert.affected_airport}")
        
        if alert.risk_factors:
            print(f"   Risk Factors:")
            for factor in alert.risk_factors:
                print(f"      • {factor}")
        
        if alert.recommendations:
            print(f"   Recommendations:")
            for rec in alert.recommendations:
                print(f"      • {rec}")
        
        if alert.alternate_airports:
            print(f"   Alternates: {', '.join(alert.alternate_airports)}")
        
        # Notify recipients
        recipients = []
        if alert.notify_dispatcher:
            recipients.append("Dispatcher")
        if alert.notify_crew:
            recipients.append("Flight Crew")
        if alert.notify_client:
            recipients.append("Client")
        
        if recipients:
            print(f"   📧 Notifying: {', '.join(recipients)}")
        
        # Call alert handlers
        for handler in self.alert_handlers:
            try:
                handler(alert)
            except Exception as e:
                print(f"❌ Alert handler error: {e}")
    
    def _perform_initial_assessment(self, flight: MonitoredFlight) -> None:
        """Perform initial risk assessment for a newly added flight."""
        try:
            # Get current data
            origin_weather = self.weather_cache.get(flight.origin)
            dest_weather = self.weather_cache.get(flight.destination)
            origin_notams = self.notam_cache.get(flight.origin, [])
            dest_notams = self.notam_cache.get(flight.destination, [])
            
            # Perform assessment
            initial_risk = self.risk_assessor.assess_flight_leg_risk(
                leg_id=flight.flight_id,
                origin=flight.origin,
                destination=flight.destination,
                scheduled_departure=flight.scheduled_departure,
                scheduled_arrival=flight.scheduled_arrival,
                origin_weather=origin_weather,
                dest_weather=dest_weather,
                origin_notams=origin_notams,
                dest_notams=dest_notams
            )
            
            flight.current_risk = initial_risk
            flight.last_assessment_time = datetime.utcnow()
            
            print(f"   Initial Risk: {initial_risk.overall_leg_risk.value.upper()}")
            print(f"   Go/No-Go: {initial_risk.go_no_go_recommendation}")
            
        except Exception as e:
            print(f"❌ Error in initial assessment: {e}")
    
    def _is_flight_in_monitoring_window(self, flight: MonitoredFlight, current_time: datetime) -> bool:
        """Check if flight is within monitoring window."""
        return flight.monitoring_start <= current_time <= flight.monitoring_end
    
    def _cleanup_expired_flights(self, current_time: datetime) -> None:
        """Remove flights that are outside monitoring window."""
        expired_flights = []
        
        for flight_id, flight in self.monitored_flights.items():
            if current_time > flight.monitoring_end:
                expired_flights.append(flight_id)
        
        for flight_id in expired_flights:
            self.remove_flight(flight_id)
    
    def _get_highest_risk_airport(self, flight_risk: FlightLegRisk) -> str:
        """Get the airport with the highest risk level."""
        risk_values = {
            RiskLevel.LOW: 0,
            RiskLevel.MODERATE: 1,
            RiskLevel.HIGH: 2,
            RiskLevel.CRITICAL: 3
        }
        
        origin_risk = risk_values[flight_risk.origin_risk.overall_risk]
        dest_risk = risk_values[flight_risk.destination_risk.overall_risk]
        
        return flight_risk.destination if dest_risk >= origin_risk else flight_risk.origin
    
    def _simulate_weather_update(self, airport: str) -> Optional[ParsedWeather]:
        """Simulate weather data update (in production, would fetch real data)."""
        # Return existing cached data or create sample data
        if airport in self.weather_cache:
            return self.weather_cache[airport]
        
        # Create sample weather data based on airport
        sample_metars = {
            "KDFW": "METAR KDFW 251253Z 27008KT 10SM FEW250 25/18 A3012",
            "KLAX": "METAR KLAX 251253Z 24005KT 2SM BR BKN008 OVC015 18/17 A2995",
            "KJFK": "METAR KJFK 251251Z 28015G25KT 3SM -RA BKN010 OVC020 15/14 A2980",
            "KASE": "METAR KASE 251253Z 27025G35KT 10SM CLR M05/M08 A2985"
        }
        
        metar_text = sample_metars.get(airport, f"METAR {airport} 251253Z 27008KT 10SM CLR 20/15 A3000")
        return self.metar_parser.parse_metar(metar_text)
    
    def _simulate_notam_update(self, airport: str) -> List[ParsedNOTAM]:
        """Simulate NOTAM data update (in production, would fetch real data)."""
        # Return existing cached data or empty list
        if airport in self.notam_cache:
            return self.notam_cache[airport]
        
        return []  # No NOTAMs by default
    
    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get current monitoring system status."""
        return {
            "is_monitoring": self.is_monitoring,
            "monitored_flights": len(self.monitored_flights),
            "last_update": self.last_update_time.isoformat() if self.last_update_time else None,
            "monitoring_interval_seconds": self.monitoring_interval,
            "flights": [
                {
                    "flight_id": flight.flight_id,
                    "flight_number": flight.flight_number,
                    "route": f"{flight.origin}-{flight.destination}",
                    "current_risk": flight.current_risk.overall_leg_risk.value if flight.current_risk else "unknown",
                    "last_assessment": flight.last_assessment_time.isoformat() if flight.last_assessment_time else None
                }
                for flight in self.monitored_flights.values()
            ]
        }


def create_sample_monitored_flights() -> List[MonitoredFlight]:
    """Create sample flights for monitoring demonstration."""
    base_time = datetime.utcnow()
    
    return [
        MonitoredFlight(
            flight_id="ITPS101",
            flight_number="ITPS101",
            origin="KDFW",
            destination="KLAX",
            scheduled_departure=base_time + timedelta(hours=2),
            scheduled_arrival=base_time + timedelta(hours=5, minutes=30),
            aircraft_type="C560"
        ),
        MonitoredFlight(
            flight_id="ITPS102",
            flight_number="ITPS102", 
            origin="KJFK",
            destination="KBOS",
            scheduled_departure=base_time + timedelta(hours=1),
            scheduled_arrival=base_time + timedelta(hours=2, minutes=15),
            aircraft_type="G550"
        ),
        MonitoredFlight(
            flight_id="ITPS103",
            flight_number="ITPS103",
            origin="KASE",
            destination="KDEN",
            scheduled_departure=base_time + timedelta(hours=3),
            scheduled_arrival=base_time + timedelta(hours=4, minutes=30),
            aircraft_type="PC12"
        )
    ]
