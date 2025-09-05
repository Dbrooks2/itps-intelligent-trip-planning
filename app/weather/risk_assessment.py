"""
Weather and NOTAM risk assessment system.
Evaluates operational risk levels and recommends actions.
"""
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import json

from app.weather.metar_parser import ParsedWeather, FlightCategory, WeatherCondition
from app.weather.notam_parser import ParsedNOTAM, NOTAMType, ImpactLevel


class RiskLevel(Enum):
    """Overall risk levels."""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class RiskFactor(Enum):
    """Types of risk factors."""
    WEATHER_CEILING = "weather_ceiling"
    WEATHER_VISIBILITY = "weather_visibility"
    WEATHER_WIND = "weather_wind"
    WEATHER_PRECIPITATION = "weather_precipitation"
    WEATHER_THUNDERSTORMS = "weather_thunderstorms"
    NOTAM_RUNWAY = "notam_runway"
    NOTAM_APPROACH = "notam_approach"
    NOTAM_NAVAID = "notam_navaid"
    NOTAM_AIRSPACE = "notam_airspace"
    FORECAST_DETERIORATING = "forecast_deteriorating"


@dataclass
class RiskAssessment:
    """Risk assessment result."""
    airport: str
    overall_risk: RiskLevel
    risk_score: float  # 0-100
    risk_factors: List[Dict[str, Any]]
    recommendations: List[str]
    alternate_airports: List[str]
    
    # Source data
    weather_data: Optional[ParsedWeather] = None
    forecast_data: Optional[ParsedWeather] = None
    notams: List[ParsedNOTAM] = None
    
    # Timing
    assessment_time: datetime = None
    valid_until: datetime = None


@dataclass
class FlightLegRisk:
    """Risk assessment for a specific flight leg."""
    leg_id: str
    origin: str
    destination: str
    scheduled_departure: datetime
    scheduled_arrival: datetime
    
    origin_risk: RiskAssessment
    destination_risk: RiskAssessment
    enroute_risk: Optional[RiskAssessment] = None
    
    overall_leg_risk: RiskLevel = RiskLevel.LOW
    go_no_go_recommendation: str = "GO"
    contingency_plans: List[str] = None


class WeatherRiskAssessor:
    """Advanced weather and NOTAM risk assessment system."""
    
    def __init__(self):
        self.risk_thresholds = self._load_risk_thresholds()
        self.alternate_airports = self._load_alternate_airports()
        
    def assess_airport_risk(
        self,
        airport: str,
        weather: Optional[ParsedWeather] = None,
        forecast: Optional[ParsedWeather] = None,
        notams: List[ParsedNOTAM] = None
    ) -> RiskAssessment:
        """
        Assess operational risk for a specific airport.
        
        Args:
            airport: Airport ICAO code
            weather: Current weather data
            forecast: Forecast data (TAF)
            notams: List of relevant NOTAMs
            
        Returns:
            RiskAssessment with overall risk and recommendations
        """
        assessment = RiskAssessment(
            airport=airport,
            overall_risk=RiskLevel.LOW,
            risk_score=0.0,
            risk_factors=[],
            recommendations=[],
            alternate_airports=[],
            weather_data=weather,
            forecast_data=forecast,
            notams=notams or [],
            assessment_time=datetime.utcnow(),
            valid_until=datetime.utcnow() + timedelta(hours=6)
        )
        
        # Assess weather risks
        if weather:
            self._assess_weather_risks(assessment, weather)
        
        # Assess forecast risks
        if forecast:
            self._assess_forecast_risks(assessment, forecast)
        
        # Assess NOTAM risks
        if notams:
            self._assess_notam_risks(assessment, notams)
        
        # Calculate overall risk
        self._calculate_overall_risk(assessment)
        
        # Generate recommendations
        self._generate_recommendations(assessment)
        
        # Suggest alternates if needed
        if assessment.overall_risk in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            assessment.alternate_airports = self._suggest_alternates(airport)
        
        return assessment
    
    def assess_flight_leg_risk(
        self,
        leg_id: str,
        origin: str,
        destination: str,
        scheduled_departure: datetime,
        scheduled_arrival: datetime,
        origin_weather: Optional[ParsedWeather] = None,
        dest_weather: Optional[ParsedWeather] = None,
        origin_forecast: Optional[ParsedWeather] = None,
        dest_forecast: Optional[ParsedWeather] = None,
        origin_notams: List[ParsedNOTAM] = None,
        dest_notams: List[ParsedNOTAM] = None
    ) -> FlightLegRisk:
        """
        Assess risk for a complete flight leg.
        
        Returns:
            FlightLegRisk with comprehensive assessment
        """
        # Assess origin risk
        origin_risk = self.assess_airport_risk(
            airport=origin,
            weather=origin_weather,
            forecast=origin_forecast,
            notams=origin_notams or []
        )
        
        # Assess destination risk
        dest_risk = self.assess_airport_risk(
            airport=destination,
            weather=dest_weather,
            forecast=dest_forecast,
            notams=dest_notams or []
        )
        
        # Create flight leg risk
        leg_risk = FlightLegRisk(
            leg_id=leg_id,
            origin=origin,
            destination=destination,
            scheduled_departure=scheduled_departure,
            scheduled_arrival=scheduled_arrival,
            origin_risk=origin_risk,
            destination_risk=dest_risk,
            contingency_plans=[]
        )
        
        # Determine overall leg risk (highest of origin/destination)
        risk_levels = [RiskLevel.LOW, RiskLevel.MODERATE, RiskLevel.HIGH, RiskLevel.CRITICAL]
        origin_level = risk_levels.index(origin_risk.overall_risk)
        dest_level = risk_levels.index(dest_risk.overall_risk)
        
        leg_risk.overall_leg_risk = risk_levels[max(origin_level, dest_level)]
        
        # Generate go/no-go recommendation
        if leg_risk.overall_leg_risk == RiskLevel.CRITICAL:
            leg_risk.go_no_go_recommendation = "NO GO"
        elif leg_risk.overall_leg_risk == RiskLevel.HIGH:
            leg_risk.go_no_go_recommendation = "CAUTION - Consider Delay"
        else:
            leg_risk.go_no_go_recommendation = "GO"
        
        # Generate contingency plans
        self._generate_contingency_plans(leg_risk)
        
        return leg_risk
    
    def _assess_weather_risks(self, assessment: RiskAssessment, weather: ParsedWeather) -> None:
        """Assess weather-related risks."""
        
        # Ceiling risk
        if weather.clouds:
            lowest_ceiling = None
            for cloud in weather.clouds:
                if cloud.coverage in [WeatherCondition.BROKEN, WeatherCondition.OVERCAST]:
                    if cloud.altitude_ft is not None:
                        if lowest_ceiling is None or cloud.altitude_ft < lowest_ceiling:
                            lowest_ceiling = cloud.altitude_ft
            
            if lowest_ceiling is not None:
                if lowest_ceiling < 200:
                    self._add_risk_factor(assessment, RiskFactor.WEATHER_CEILING, 
                                        "critical", f"Ceiling {lowest_ceiling}ft - Below minimums")
                elif lowest_ceiling < 500:
                    self._add_risk_factor(assessment, RiskFactor.WEATHER_CEILING,
                                        "high", f"Low ceiling {lowest_ceiling}ft")
                elif lowest_ceiling < 1000:
                    self._add_risk_factor(assessment, RiskFactor.WEATHER_CEILING,
                                        "moderate", f"Marginal ceiling {lowest_ceiling}ft")
        
        # Visibility risk
        if weather.visibility and weather.visibility.statute_miles is not None:
            vis = weather.visibility.statute_miles
            if vis < 0.5:
                self._add_risk_factor(assessment, RiskFactor.WEATHER_VISIBILITY,
                                    "critical", f"Visibility {vis}SM - Below minimums")
            elif vis < 1.0:
                self._add_risk_factor(assessment, RiskFactor.WEATHER_VISIBILITY,
                                    "high", f"Low visibility {vis}SM")
            elif vis < 3.0:
                self._add_risk_factor(assessment, RiskFactor.WEATHER_VISIBILITY,
                                    "moderate", f"Marginal visibility {vis}SM")
        
        # Wind risk
        if weather.wind:
            wind_speed = weather.wind.speed or 0
            gust_speed = weather.wind.gusts or 0
            
            if gust_speed > 35 or wind_speed > 30:
                self._add_risk_factor(assessment, RiskFactor.WEATHER_WIND,
                                    "high", f"Strong winds {wind_speed}kt gusting {gust_speed}kt")
            elif gust_speed > 25 or wind_speed > 20:
                self._add_risk_factor(assessment, RiskFactor.WEATHER_WIND,
                                    "moderate", f"Moderate winds {wind_speed}kt gusting {gust_speed}kt")
        
        # Precipitation risk
        if weather.weather_phenomena:
            for phenomenon in weather.weather_phenomena:
                if phenomenon.precipitation:
                    intensity = phenomenon.intensity or "moderate"
                    precip_types = ", ".join(phenomenon.precipitation)
                    
                    if intensity == "heavy":
                        self._add_risk_factor(assessment, RiskFactor.WEATHER_PRECIPITATION,
                                            "high", f"Heavy precipitation: {precip_types}")
                    elif "thunderstorm" in phenomenon.other:
                        self._add_risk_factor(assessment, RiskFactor.WEATHER_THUNDERSTORMS,
                                            "high", "Thunderstorms in area")
                    else:
                        self._add_risk_factor(assessment, RiskFactor.WEATHER_PRECIPITATION,
                                            "moderate", f"{intensity.title()} precipitation: {precip_types}")
    
    def _assess_forecast_risks(self, assessment: RiskAssessment, forecast: ParsedWeather) -> None:
        """Assess forecast-related risks."""
        # Compare current weather to forecast to identify deteriorating conditions
        if assessment.weather_data:
            current = assessment.weather_data
            
            # Check for deteriorating visibility
            if (current.visibility and forecast.visibility and 
                current.visibility.statute_miles and forecast.visibility.statute_miles):
                if forecast.visibility.statute_miles < current.visibility.statute_miles - 1:
                    self._add_risk_factor(assessment, RiskFactor.FORECAST_DETERIORATING,
                                        "moderate", "Forecast shows decreasing visibility")
            
            # Check for developing weather phenomena
            current_phenomena = set()
            if current.weather_phenomena:
                for phenom in current.weather_phenomena:
                    current_phenomena.update(phenom.precipitation or [])
                    current_phenomena.update(phenom.other or [])
            
            forecast_phenomena = set()
            if forecast.weather_phenomena:
                for phenom in forecast.weather_phenomena:
                    forecast_phenomena.update(phenom.precipitation or [])
                    forecast_phenomena.update(phenom.other or [])
            
            new_phenomena = forecast_phenomena - current_phenomena
            if new_phenomena:
                if "thunderstorm" in new_phenomena:
                    self._add_risk_factor(assessment, RiskFactor.FORECAST_DETERIORATING,
                                        "high", "Thunderstorms forecast to develop")
                elif new_phenomena:
                    self._add_risk_factor(assessment, RiskFactor.FORECAST_DETERIORATING,
                                        "moderate", f"Forecast shows developing: {', '.join(new_phenomena)}")
    
    def _assess_notam_risks(self, assessment: RiskAssessment, notams: List[ParsedNOTAM]) -> None:
        """Assess NOTAM-related risks."""
        for notam in notams:
            risk_level = "info"
            
            if notam.impact_level == ImpactLevel.CRITICAL:
                risk_level = "critical"
            elif notam.impact_level == ImpactLevel.HIGH:
                risk_level = "high"
            elif notam.impact_level == ImpactLevel.MODERATE:
                risk_level = "moderate"
            
            # Map NOTAM type to risk factor
            risk_factor_map = {
                NOTAMType.RUNWAY: RiskFactor.NOTAM_RUNWAY,
                NOTAMType.APPROACH: RiskFactor.NOTAM_APPROACH,
                NOTAMType.NAVAID: RiskFactor.NOTAM_NAVAID,
                NOTAMType.AIRSPACE: RiskFactor.NOTAM_AIRSPACE,
            }
            
            risk_factor = risk_factor_map.get(notam.notam_type, None)
            if risk_factor:
                self._add_risk_factor(assessment, risk_factor, risk_level, 
                                    f"{notam.notam_type.value.title()}: {notam.subject}")
    
    def _add_risk_factor(self, assessment: RiskAssessment, factor: RiskFactor, 
                        level: str, description: str) -> None:
        """Add a risk factor to the assessment."""
        # Convert level to score
        level_scores = {"info": 10, "moderate": 30, "high": 60, "critical": 90}
        score = level_scores.get(level, 0)
        
        risk_factor = {
            "factor": factor.value,
            "level": level,
            "score": score,
            "description": description
        }
        
        assessment.risk_factors.append(risk_factor)
    
    def _calculate_overall_risk(self, assessment: RiskAssessment) -> None:
        """Calculate overall risk level and score."""
        if not assessment.risk_factors:
            assessment.overall_risk = RiskLevel.LOW
            assessment.risk_score = 0.0
            return
        
        # Calculate weighted risk score
        total_score = 0.0
        max_score = 0.0
        
        for factor in assessment.risk_factors:
            score = factor["score"]
            total_score += score
            max_score = max(max_score, score)
        
        # Use a combination of total and maximum scores
        assessment.risk_score = min(100.0, (total_score * 0.6) + (max_score * 0.4))
        
        # Determine risk level
        if assessment.risk_score >= 80:
            assessment.overall_risk = RiskLevel.CRITICAL
        elif assessment.risk_score >= 60:
            assessment.overall_risk = RiskLevel.HIGH
        elif assessment.risk_score >= 30:
            assessment.overall_risk = RiskLevel.MODERATE
        else:
            assessment.overall_risk = RiskLevel.LOW
    
    def _generate_recommendations(self, assessment: RiskAssessment) -> None:
        """Generate operational recommendations based on risk factors."""
        recommendations = []
        
        # Weather-based recommendations
        for factor in assessment.risk_factors:
            factor_type = factor["factor"]
            level = factor["level"]
            
            if factor_type == RiskFactor.WEATHER_CEILING.value and level in ["high", "critical"]:
                recommendations.append("Consider ILS approach if available")
                recommendations.append("Verify alternate airport weather")
            
            if factor_type == RiskFactor.WEATHER_VISIBILITY.value and level in ["high", "critical"]:
                recommendations.append("Ensure CAT II/III approach capability if available")
                recommendations.append("Brief low visibility procedures")
            
            if factor_type == RiskFactor.WEATHER_WIND.value and level in ["moderate", "high"]:
                recommendations.append("Brief crosswind landing procedures")
                recommendations.append("Consider runway with most favorable wind component")
            
            if factor_type == RiskFactor.WEATHER_THUNDERSTORMS.value:
                recommendations.append("Monitor weather radar continuously")
                recommendations.append("Have alternate routing ready")
                recommendations.append("Consider delay until storms pass")
            
            if factor_type == RiskFactor.NOTAM_RUNWAY.value and level in ["high", "critical"]:
                recommendations.append("Verify alternate runway availability")
                recommendations.append("Review runway length and performance calculations")
            
            if factor_type == RiskFactor.NOTAM_APPROACH.value and level in ["high", "critical"]:
                recommendations.append("Brief alternate approach procedures")
                recommendations.append("Verify backup navigation capability")
        
        # General recommendations based on overall risk
        if assessment.overall_risk == RiskLevel.CRITICAL:
            recommendations.append("RECOMMEND DELAY OR CANCELLATION")
            recommendations.append("Consult with chief pilot before proceeding")
        elif assessment.overall_risk == RiskLevel.HIGH:
            recommendations.append("Enhanced briefing required")
            recommendations.append("Verify crew currency and qualification")
            recommendations.append("Consider additional fuel for holding/alternates")
        
        assessment.recommendations = list(set(recommendations))  # Remove duplicates
    
    def _generate_contingency_plans(self, leg_risk: FlightLegRisk) -> None:
        """Generate contingency plans for flight leg."""
        plans = []
        
        # Based on origin risk
        if leg_risk.origin_risk.overall_risk in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            plans.append(f"Departure alternate: Consider {leg_risk.origin_risk.alternate_airports[0] if leg_risk.origin_risk.alternate_airports else 'nearest suitable airport'}")
        
        # Based on destination risk
        if leg_risk.destination_risk.overall_risk in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            plans.append(f"Destination alternate: {leg_risk.destination_risk.alternate_airports[0] if leg_risk.destination_risk.alternate_airports else 'Required'}")
            plans.append("Carry additional fuel for alternate and holding")
        
        # Weather-specific plans
        for risk in [leg_risk.origin_risk, leg_risk.destination_risk]:
            for factor in risk.risk_factors:
                if factor["factor"] == RiskFactor.WEATHER_THUNDERSTORMS.value:
                    plans.append("Weather radar monitoring - be prepared for deviations")
                elif factor["factor"] == RiskFactor.WEATHER_WIND.value and factor["level"] == "high":
                    plans.append("Brief wind shear procedures and go-around criteria")
        
        leg_risk.contingency_plans = list(set(plans))
    
    def _suggest_alternates(self, airport: str) -> List[str]:
        """Suggest alternate airports based on distance and capabilities."""
        alternates = self.alternate_airports.get(airport, [])
        return alternates[:3]  # Return top 3 alternates
    
    def _load_risk_thresholds(self) -> Dict[str, Any]:
        """Load risk assessment thresholds."""
        return {
            "ceiling_critical": 200,  # feet
            "ceiling_high": 500,
            "ceiling_moderate": 1000,
            "visibility_critical": 0.5,  # statute miles
            "visibility_high": 1.0,
            "visibility_moderate": 3.0,
            "wind_high": 30,  # knots
            "wind_moderate": 20,
            "gust_high": 35,
            "gust_moderate": 25
        }
    
    def _load_alternate_airports(self) -> Dict[str, List[str]]:
        """Load alternate airport recommendations."""
        return {
            "KDFW": ["KADS", "KFTW", "KDAL"],
            "KLAX": ["KBUR", "KLGB", "KSNA"],
            "KJFK": ["KLGA", "KEWR", "KISP"],
            "KORD": ["KMDW", "KPWK", "KDPA"],
            "KBOS": ["KBVY", "KOWD", "KPVC"],
            "KASE": ["KGJT", "KEGE", "KCOS"],
            "KLGA": ["KJFK", "KEWR", "KHVN"],
            "KIAH": ["KDWH", "KSGR", "KHOU"],
            "KDEN": ["KBJC", "KAPA", "KCOS"],
            "KPHX": ["KSDL", "KDVT", "KGYR"]
        }


def create_sample_risk_scenarios() -> List[Dict[str, Any]]:
    """Create sample risk assessment scenarios."""
    return [
        {
            "scenario": "low_visibility_fog",
            "airport": "KLAX",
            "description": "Marine layer with low visibility",
            "risk_factors": [
                {"type": "visibility", "value": "1SM", "level": "high"},
                {"type": "ceiling", "value": "200ft", "level": "critical"}
            ],
            "expected_risk": RiskLevel.CRITICAL
        },
        {
            "scenario": "thunderstorms_developing", 
            "airport": "KDFW",
            "description": "Thunderstorms forecast to develop",
            "risk_factors": [
                {"type": "weather_phenomena", "value": "thunderstorms", "level": "high"},
                {"type": "wind", "value": "25G35KT", "level": "moderate"}
            ],
            "expected_risk": RiskLevel.HIGH
        },
        {
            "scenario": "runway_closure",
            "airport": "KJFK",
            "description": "Primary runway closed for maintenance",
            "risk_factors": [
                {"type": "notam_runway", "value": "04L/22R closed", "level": "high"},
                {"type": "wind", "value": "crosswind for alternate runway", "level": "moderate"}
            ],
            "expected_risk": RiskLevel.HIGH
        },
        {
            "scenario": "marginal_conditions",
            "airport": "KASE",
            "description": "Marginal weather in mountains",
            "risk_factors": [
                {"type": "ceiling", "value": "2500ft", "level": "moderate"},
                {"type": "wind", "value": "mountain wave conditions", "level": "moderate"}
            ],
            "expected_risk": RiskLevel.MODERATE
        }
    ]
