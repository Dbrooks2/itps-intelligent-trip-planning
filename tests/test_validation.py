"""
Comprehensive tests for flight plan validation functionality.
"""
import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from app.main import app
from app.schemas.flight import FlightPlanRequest, PerformanceData, WeatherWindow
from app.validation.flightplan import validate_flight_plan
from app.utils.geo import haversine_nm
from app.validation.rules import infer_aircraft_category, check_alternate_required

client = TestClient(app)


class TestGeographicUtils:
    """Test geographic utility functions."""
    
    def test_haversine_distance_calculation(self):
        """Test great circle distance calculation."""
        # KDFW to KLAX distance should be approximately 1071 nm
        distance = haversine_nm(32.8968, -97.0380, 33.9416, -118.4085)
        assert 1065 <= distance <= 1075, f"Expected ~1071nm, got {distance:.1f}nm"
    
    def test_zero_distance(self):
        """Test distance calculation for same point."""
        distance = haversine_nm(32.8968, -97.0380, 32.8968, -97.0380)
        assert distance < 0.1, f"Expected ~0nm, got {distance:.1f}nm"


class TestAircraftCategoryInference:
    """Test aircraft category inference from type codes."""
    
    def test_light_jet_inference(self):
        """Test light jet category inference."""
        assert infer_aircraft_category("C25B") == "light_jet"
        assert infer_aircraft_category("C56X") == "light_jet"
        assert infer_aircraft_category("LJ35") == "light_jet"
    
    def test_midsize_jet_inference(self):
        """Test midsize jet category inference."""
        assert infer_aircraft_category("C560") == "midsize_jet"
        assert infer_aircraft_category("LR60") == "midsize_jet"
    
    def test_large_cabin_inference(self):
        """Test large cabin jet category inference."""
        assert infer_aircraft_category("G550") == "large_cabin"
        assert infer_aircraft_category("G450") == "large_cabin"
        assert infer_aircraft_category("F7X") == "large_cabin"
    
    def test_super_mid_inference(self):
        """Test super mid jet category inference."""
        assert infer_aircraft_category("C680") == "super_mid"
        assert infer_aircraft_category("G350") == "super_mid"
    
    def test_turboprop_inference(self):
        """Test turboprop category inference."""
        assert infer_aircraft_category("TBM9") == "turboprop"
        assert infer_aircraft_category("PC12") == "turboprop"
        assert infer_aircraft_category("King350") == "turboprop"
    
    def test_unknown_defaults_to_midsize(self):
        """Test unknown aircraft types default to midsize jet."""
        assert infer_aircraft_category("UNKNOWN123") == "midsize_jet"


class TestAlternateRequirements:
    """Test alternate airport requirement logic."""
    
    def test_good_weather_no_alternate(self):
        """Test that good weather doesn't require alternate."""
        assert not check_alternate_required(4000, 10.0)
    
    def test_low_ceiling_requires_alternate(self):
        """Test that low ceiling requires alternate."""
        assert check_alternate_required(800, 10.0)
    
    def test_low_visibility_requires_alternate(self):
        """Test that low visibility requires alternate."""
        assert check_alternate_required(4000, 2.0)
    
    def test_both_low_requires_alternate(self):
        """Test that both low ceiling and visibility requires alternate."""
        assert check_alternate_required(800, 2.0)
    
    def test_no_weather_data(self):
        """Test that missing weather data doesn't require alternate."""
        assert not check_alternate_required(None, None)


class TestFlightPlanValidation:
    """Test complete flight plan validation scenarios."""
    
    def _create_base_flight_plan(self) -> dict:
        """Create a valid baseline flight plan for testing."""
        etd = datetime.now().replace(microsecond=0)
        eta = etd + timedelta(hours=3, minutes=50)  # KDFW to KLAX flight time
        
        return {
            "flight_number": "ITPS123",
            "date": etd.strftime("%Y-%m-%d"),
            "etd_utc": etd.isoformat() + "Z",
            "eta_utc": eta.isoformat() + "Z",
            "origin_icao": "KDFW",
            "destination_icao": "KLAX",
            "aircraft_type": "C560XLS",
            "aircraft_category": "midsize_jet",
            "aircraft_range_nm": 2500,
            "perf": {"cruise_tas_kts": 430},
            "weather_window": {
                "dest_ceiling_ft": 4000,
                "dest_vis_sm": 10.0,
                "xwind_kts": 8,
                "tailwind_kts": 0
            }
        }
    
    def test_valid_flight_plan(self):
        """Test validation of a completely valid flight plan."""
        plan_data = self._create_base_flight_plan()
        plan = FlightPlanRequest(**plan_data)
        
        report = validate_flight_plan(plan)
        
        assert report.ok is True
        assert report.severity == "OK"
        assert len(report.issues) == 0
        assert report.computed.gc_distance_nm > 1060  # KDFW to KLAX is ~1071nm
        assert report.computed.runway_used is not None
        assert report.computed.runway_length_ft > 5000  # LAX has long runways
    
    def test_time_order_invalid(self):
        """Test validation failure for invalid time sequence."""
        plan_data = self._create_base_flight_plan()
        # Set ETA before ETD
        etd = datetime.now().replace(microsecond=0)
        eta = etd - timedelta(hours=1)
        plan_data["etd_utc"] = etd.isoformat() + "Z"
        plan_data["eta_utc"] = eta.isoformat() + "Z"
        
        plan = FlightPlanRequest(**plan_data)
        report = validate_flight_plan(plan)
        
        assert report.ok is False
        assert report.severity == "FAIL"
        assert any(issue.code == "TIME_ORDER_INVALID" for issue in report.issues)
    
    def test_airport_unknown(self):
        """Test validation failure for unknown airports."""
        plan_data = self._create_base_flight_plan()
        plan_data["destination_icao"] = "XXXX"  # Non-existent airport
        
        plan = FlightPlanRequest(**plan_data)
        report = validate_flight_plan(plan)
        
        assert report.ok is False
        assert report.severity == "FAIL"
        assert any(issue.code == "AIRPORT_UNKNOWN" for issue in report.issues)
    
    def test_runway_too_short(self):
        """Test validation failure for runway too short."""
        plan_data = self._create_base_flight_plan()
        plan_data["destination_icao"] = "KSMX"  # Santa Maria has 4500ft runway
        plan_data["aircraft_category"] = "large_cabin"  # Requires 6000ft
        
        plan = FlightPlanRequest(**plan_data)
        report = validate_flight_plan(plan)
        
        assert report.ok is False
        assert report.severity == "FAIL"
        assert any(issue.code == "RUNWAY_TOO_SHORT" for issue in report.issues)
    
    def test_distance_exceeds_range(self):
        """Test validation failure for insufficient aircraft range."""
        plan_data = self._create_base_flight_plan()
        plan_data["aircraft_range_nm"] = 800  # Too short for KDFW-KLAX
        
        plan = FlightPlanRequest(**plan_data)
        report = validate_flight_plan(plan)
        
        assert report.ok is False
        assert report.severity == "FAIL"
        assert any(issue.code == "DISTANCE_EXCEEDS_RANGE" for issue in report.issues)
    
    def test_alternate_required_weather(self):
        """Test alternate required due to weather conditions."""
        plan_data = self._create_base_flight_plan()
        plan_data["weather_window"]["dest_ceiling_ft"] = 800  # Below minimums
        plan_data["alternate_icao"] = "KIAH"  # Provide alternate
        
        plan = FlightPlanRequest(**plan_data)
        report = validate_flight_plan(plan)
        
        assert report.ok is False
        assert report.severity == "WARN"  # WARN because alternate is provided
        assert any(issue.code == "ALTERNATE_REQUIRED" for issue in report.issues)
        assert report.computed.alternate_required is True
    
    def test_alternate_required_no_alternate_provided(self):
        """Test alternate required but none provided."""
        plan_data = self._create_base_flight_plan()
        plan_data["weather_window"]["dest_vis_sm"] = 2.0  # Below minimums
        # Don't provide alternate_icao
        
        plan = FlightPlanRequest(**plan_data)
        report = validate_flight_plan(plan)
        
        assert report.ok is False
        assert report.severity == "FAIL"  # FAIL because no alternate provided
        assert any(issue.code == "ALTERNATE_REQUIRED" for issue in report.issues)
    
    def test_crosswind_exceeds_limit(self):
        """Test validation failure for excessive crosswind."""
        plan_data = self._create_base_flight_plan()
        plan_data["weather_window"]["xwind_kts"] = 25  # Exceeds 20kt limit
        
        plan = FlightPlanRequest(**plan_data)
        report = validate_flight_plan(plan)
        
        assert report.ok is False
        assert report.severity == "FAIL"
        assert any(issue.code == "CROSSWIND_EXCEEDS_LIMIT" for issue in report.issues)
    
    def test_tailwind_exceeds_limit(self):
        """Test validation failure for excessive tailwind."""
        plan_data = self._create_base_flight_plan()
        plan_data["weather_window"]["tailwind_kts"] = 12  # Exceeds 10kt limit
        
        plan = FlightPlanRequest(**plan_data)
        report = validate_flight_plan(plan)
        
        assert report.ok is False
        assert report.severity == "FAIL"
        assert any(issue.code == "TAILWIND_EXCEEDS_LIMIT" for issue in report.issues)


class TestAPIEndpoint:
    """Test the REST API endpoint."""
    
    def test_api_validate_success(self):
        """Test successful API validation call."""
        etd = datetime.now().replace(microsecond=0)
        eta = etd + timedelta(hours=3, minutes=50)
        
        payload = {
            "flight_number": "ITPS123",
            "date": etd.strftime("%Y-%m-%d"),
            "etd_utc": etd.isoformat() + "Z",
            "eta_utc": eta.isoformat() + "Z",
            "origin_icao": "KDFW",
            "destination_icao": "KLAX",
            "aircraft_type": "C560XLS",
            "aircraft_category": "midsize_jet",
            "aircraft_range_nm": 2500,
            "perf": {"cruise_tas_kts": 430},
            "weather_window": {
                "dest_ceiling_ft": 4000,
                "dest_vis_sm": 10.0,
                "xwind_kts": 8,
                "tailwind_kts": 0
            }
        }
        
        response = client.post("/api/v1/flights/validate", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["ok"] is True
        assert data["severity"] == "OK"
        assert "computed" in data
        assert data["computed"]["gc_distance_nm"] > 1060
    
    def test_api_validate_failure(self):
        """Test API validation with failure conditions."""
        etd = datetime.now().replace(microsecond=0)
        eta = etd + timedelta(hours=1)
        
        payload = {
            "flight_number": "FAIL123",
            "date": etd.strftime("%Y-%m-%d"),
            "etd_utc": etd.isoformat() + "Z",
            "eta_utc": eta.isoformat() + "Z",
            "origin_icao": "KDFW",
            "destination_icao": "XXXX",  # Invalid airport
            "aircraft_type": "C560XLS",
            "aircraft_range_nm": 500,  # Too short
            "weather_window": {
                "dest_ceiling_ft": 800,  # Too low
                "xwind_kts": 25  # Too high
            }
        }
        
        response = client.post("/api/v1/flights/validate", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["ok"] is False
        assert data["severity"] == "FAIL"
        assert len(data["issues"]) > 0
    
    def test_api_root_endpoint(self):
        """Test the root API endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "version" in data
    
    def test_api_health_endpoint(self):
        """Test the health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
