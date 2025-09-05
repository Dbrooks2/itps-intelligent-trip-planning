"""
METAR and TAF parsing system for aviation weather analysis.
Parses weather reports and forecasts into structured data for risk assessment.
"""
import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import json


class WeatherCondition(Enum):
    """Weather condition types."""
    CLEAR = "clear"
    FEW = "few"
    SCATTERED = "scattered"
    BROKEN = "broken"
    OVERCAST = "overcast"
    RAIN = "rain"
    SNOW = "snow"
    THUNDERSTORM = "thunderstorm"
    FOG = "fog"
    MIST = "mist"
    HAZE = "haze"
    SMOKE = "smoke"


class FlightCategory(Enum):
    """Flight category based on ceiling and visibility."""
    VFR = "VFR"      # Visual Flight Rules
    MVFR = "MVFR"    # Marginal VFR
    IFR = "IFR"      # Instrument Flight Rules
    LIFR = "LIFR"    # Low IFR


@dataclass
class WindData:
    """Wind information."""
    direction: Optional[int] = None  # degrees
    speed: Optional[int] = None      # knots
    gusts: Optional[int] = None      # knots
    variable: bool = False
    calm: bool = False


@dataclass
class VisibilityData:
    """Visibility information."""
    statute_miles: Optional[float] = None
    meters: Optional[int] = None
    runway_visual_range: Optional[Dict[str, int]] = None


@dataclass
class CloudLayer:
    """Cloud layer information."""
    coverage: WeatherCondition
    altitude_ft: Optional[int] = None
    cloud_type: Optional[str] = None  # CB, TCU, etc.


@dataclass
class WeatherPhenomena:
    """Weather phenomena (precipitation, obscuration, etc.)."""
    intensity: Optional[str] = None  # Light (-), Moderate, Heavy (+)
    descriptor: Optional[str] = None  # SH (showers), TS (thunderstorm), etc.
    precipitation: List[str] = None  # RA (rain), SN (snow), etc.
    obscuration: List[str] = None    # FG (fog), BR (mist), etc.
    other: List[str] = None          # Other phenomena


@dataclass
class ParsedWeather:
    """Parsed weather report."""
    station: str
    report_time: Optional[datetime] = None
    report_type: str = "METAR"  # METAR, TAF, SPECI
    
    # Core weather data
    wind: Optional[WindData] = None
    visibility: Optional[VisibilityData] = None
    clouds: List[CloudLayer] = None
    weather_phenomena: List[WeatherPhenomena] = None
    
    # Atmospheric conditions
    temperature_c: Optional[int] = None
    dewpoint_c: Optional[int] = None
    altimeter_inhg: Optional[float] = None
    
    # Flight category
    flight_category: Optional[FlightCategory] = None
    
    # TAF specific
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None
    forecast_groups: List[Dict[str, Any]] = None
    
    # Raw data
    raw_text: str = ""
    parsing_confidence: float = 0.0
    parsing_notes: List[str] = None


class METARParser:
    """Advanced METAR/TAF parser for aviation weather."""
    
    def __init__(self):
        self.cloud_coverage_map = {
            'CLR': WeatherCondition.CLEAR,
            'SKC': WeatherCondition.CLEAR,
            'FEW': WeatherCondition.FEW,
            'SCT': WeatherCondition.SCATTERED,
            'BKN': WeatherCondition.BROKEN,
            'OVC': WeatherCondition.OVERCAST
        }
        
        self.weather_phenomena_map = {
            # Precipitation
            'RA': 'rain',
            'SN': 'snow',
            'DZ': 'drizzle',
            'GR': 'hail',
            'GS': 'small_hail',
            'PL': 'ice_pellets',
            'IC': 'ice_crystals',
            'UP': 'unknown_precipitation',
            
            # Obscuration
            'FG': 'fog',
            'BR': 'mist',
            'HZ': 'haze',
            'FU': 'smoke',
            'VA': 'volcanic_ash',
            'DU': 'dust',
            'SA': 'sand',
            
            # Other
            'TS': 'thunderstorm',
            'SQ': 'squall',
            'FC': 'funnel_cloud',
            'SS': 'sandstorm',
            'DS': 'duststorm'
        }
        
    def parse_metar(self, metar_text: str) -> ParsedWeather:
        """
        Parse a METAR report into structured data.
        
        Args:
            metar_text: Raw METAR text
            
        Returns:
            ParsedWeather object with parsed data
        """
        metar_text = metar_text.strip()
        parsed = ParsedWeather(
            station="",
            raw_text=metar_text,
            report_type="METAR",
            clouds=[],
            weather_phenomena=[],
            parsing_notes=[]
        )
        
        # Split into components
        components = metar_text.split()
        if not components:
            return parsed
        
        try:
            # Parse station identifier
            station_match = re.match(r'^[A-Z]{4}$', components[0])
            if station_match:
                parsed.station = components[0]
                components = components[1:]
            
            # Parse report time
            if components and re.match(r'^\d{6}Z$', components[0]):
                parsed.report_time = self._parse_time(components[0])
                components = components[1:]
            
            # Parse AUTO/COR indicators
            while components and components[0] in ['AUTO', 'COR', 'SPECI']:
                if components[0] == 'SPECI':
                    parsed.report_type = 'SPECI'
                components = components[1:]
            
            # Parse wind
            if components:
                wind_data = self._parse_wind(components[0])
                if wind_data:
                    parsed.wind = wind_data
                    components = components[1:]
            
            # Parse variable wind direction
            if components and re.match(r'^\d{3}V\d{3}$', components[0]):
                # Variable wind direction (already handled in wind parsing)
                components = components[1:]
            
            # Parse visibility
            if components:
                visibility_data = self._parse_visibility(components[0])
                if visibility_data:
                    parsed.visibility = visibility_data
                    components = components[1:]
            
            # Parse runway visual range
            while components and components[0].startswith('R'):
                rvr_match = re.match(r'^R(\d{2}[LCR]?)/(\d{4})(?:V(\d{4}))?(?:FT|M)?(?:/([UD]))?$', components[0])
                if rvr_match:
                    if not parsed.visibility:
                        parsed.visibility = VisibilityData()
                    if not parsed.visibility.runway_visual_range:
                        parsed.visibility.runway_visual_range = {}
                    
                    runway = rvr_match.group(1)
                    rvr_value = int(rvr_match.group(2))
                    parsed.visibility.runway_visual_range[runway] = rvr_value
                    components = components[1:]
                else:
                    break
            
            # Parse weather phenomena
            while components and self._is_weather_phenomena(components[0]):
                phenomena = self._parse_weather_phenomena(components[0])
                if phenomena:
                    parsed.weather_phenomena.append(phenomena)
                components = components[1:]
            
            # Parse clouds
            while components and self._is_cloud_group(components[0]):
                cloud_layer = self._parse_cloud_layer(components[0])
                if cloud_layer:
                    parsed.clouds.append(cloud_layer)
                components = components[1:]
            
            # Parse temperature and dewpoint
            if components and re.match(r'^M?\d{2}/M?\d{2}$', components[0]):
                temp_dewpoint = self._parse_temperature_dewpoint(components[0])
                if temp_dewpoint:
                    parsed.temperature_c, parsed.dewpoint_c = temp_dewpoint
                components = components[1:]
            
            # Parse altimeter
            if components and re.match(r'^[AQ]\d{4}$', components[0]):
                parsed.altimeter_inhg = self._parse_altimeter(components[0])
                components = components[1:]
            
            # Determine flight category
            parsed.flight_category = self._determine_flight_category(parsed)
            
            # Calculate parsing confidence
            parsed.parsing_confidence = self._calculate_confidence(parsed)
            
        except Exception as e:
            parsed.parsing_notes.append(f"Parsing error: {str(e)}")
            parsed.parsing_confidence = 0.0
        
        return parsed
    
    def parse_taf(self, taf_text: str) -> ParsedWeather:
        """
        Parse a TAF forecast into structured data.
        
        Args:
            taf_text: Raw TAF text
            
        Returns:
            ParsedWeather object with forecast data
        """
        taf_text = taf_text.strip()
        parsed = ParsedWeather(
            station="",
            raw_text=taf_text,
            report_type="TAF",
            clouds=[],
            weather_phenomena=[],
            forecast_groups=[],
            parsing_notes=[]
        )
        
        # Remove TAF keyword and parse
        if taf_text.startswith('TAF '):
            taf_text = taf_text[4:]
        
        components = taf_text.split()
        if not components:
            return parsed
        
        try:
            # Parse station
            if re.match(r'^[A-Z]{4}$', components[0]):
                parsed.station = components[0]
                components = components[1:]
            
            # Parse valid period
            if components and re.match(r'^\d{6}/\d{6}$', components[0]):
                valid_period = self._parse_taf_valid_period(components[0])
                if valid_period:
                    parsed.valid_from, parsed.valid_to = valid_period
                components = components[1:]
            
            # Parse initial conditions (similar to METAR)
            parsed = self._parse_taf_conditions(parsed, components)
            
            # Parse forecast groups (BECMG, TEMPO, FM, etc.)
            parsed.forecast_groups = self._parse_taf_groups(components)
            
            parsed.parsing_confidence = self._calculate_confidence(parsed)
            
        except Exception as e:
            parsed.parsing_notes.append(f"TAF parsing error: {str(e)}")
            parsed.parsing_confidence = 0.0
        
        return parsed
    
    def _parse_time(self, time_str: str) -> Optional[datetime]:
        """Parse time string (e.g., '251253Z') into datetime."""
        try:
            day = int(time_str[:2])
            hour = int(time_str[2:4])
            minute = int(time_str[4:6])
            
            # Assume current month/year for simplicity
            now = datetime.utcnow()
            return now.replace(day=day, hour=hour, minute=minute, second=0, microsecond=0)
        except (ValueError, IndexError):
            return None
    
    def _parse_wind(self, wind_str: str) -> Optional[WindData]:
        """Parse wind component (e.g., '27008KT', '00000KT', 'VRB05KT')."""
        wind_data = WindData()
        
        # Calm wind
        if wind_str == '00000KT':
            wind_data.calm = True
            return wind_data
        
        # Variable direction
        if wind_str.startswith('VRB'):
            wind_data.variable = True
            speed_match = re.search(r'VRB(\d{2,3})(?:G(\d{2,3}))?KT', wind_str)
            if speed_match:
                wind_data.speed = int(speed_match.group(1))
                if speed_match.group(2):
                    wind_data.gusts = int(speed_match.group(2))
            return wind_data
        
        # Normal wind
        wind_match = re.match(r'^(\d{3})(\d{2,3})(?:G(\d{2,3}))?KT$', wind_str)
        if wind_match:
            wind_data.direction = int(wind_match.group(1))
            wind_data.speed = int(wind_match.group(2))
            if wind_match.group(3):
                wind_data.gusts = int(wind_match.group(3))
            return wind_data
        
        return None
    
    def _parse_visibility(self, vis_str: str) -> Optional[VisibilityData]:
        """Parse visibility (e.g., '10SM', '1/2SM', '6000')."""
        vis_data = VisibilityData()
        
        # Statute miles
        if vis_str.endswith('SM'):
            vis_part = vis_str[:-2]
            
            # Handle fractions (e.g., '1/2SM', '1 1/2SM')
            if '/' in vis_part:
                parts = vis_part.split()
                if len(parts) == 2:  # e.g., '1 1/2'
                    whole = int(parts[0])
                    frac_parts = parts[1].split('/')
                    fraction = int(frac_parts[0]) / int(frac_parts[1])
                    vis_data.statute_miles = whole + fraction
                else:  # e.g., '1/2'
                    frac_parts = vis_part.split('/')
                    vis_data.statute_miles = int(frac_parts[0]) / int(frac_parts[1])
            else:
                try:
                    vis_data.statute_miles = float(vis_part)
                except ValueError:
                    return None
            
            return vis_data
        
        # Meters (international format)
        if vis_str.isdigit():
            vis_data.meters = int(vis_str)
            vis_data.statute_miles = int(vis_str) * 0.000621371  # Convert to statute miles
            return vis_data
        
        return None
    
    def _parse_weather_phenomena(self, wx_str: str) -> Optional[WeatherPhenomena]:
        """Parse weather phenomena (e.g., '-RA', '+TSRA', 'VCFG')."""
        phenomena = WeatherPhenomena(
            precipitation=[],
            obscuration=[],
            other=[]
        )
        
        # Parse intensity
        if wx_str.startswith('-'):
            phenomena.intensity = 'light'
            wx_str = wx_str[1:]
        elif wx_str.startswith('+'):
            phenomena.intensity = 'heavy'
            wx_str = wx_str[1:]
        else:
            phenomena.intensity = 'moderate'
        
        # Parse descriptor
        descriptors = ['VC', 'MI', 'PR', 'BC', 'DR', 'BL', 'SH', 'TS', 'FZ']
        for desc in descriptors:
            if wx_str.startswith(desc):
                phenomena.descriptor = desc.lower()
                wx_str = wx_str[len(desc):]
                break
        
        # Parse phenomena (2-character codes)
        i = 0
        while i < len(wx_str) - 1:
            code = wx_str[i:i+2]
            if code in self.weather_phenomena_map:
                phenomenon = self.weather_phenomena_map[code]
                
                # Categorize phenomenon
                if code in ['RA', 'SN', 'DZ', 'GR', 'GS', 'PL', 'IC', 'UP']:
                    phenomena.precipitation.append(phenomenon)
                elif code in ['FG', 'BR', 'HZ', 'FU', 'VA', 'DU', 'SA']:
                    phenomena.obscuration.append(phenomenon)
                else:
                    phenomena.other.append(phenomenon)
            
            i += 2
        
        # Return only if we found some phenomena
        if phenomena.precipitation or phenomena.obscuration or phenomena.other:
            return phenomena
        
        return None
    
    def _parse_cloud_layer(self, cloud_str: str) -> Optional[CloudLayer]:
        """Parse cloud layer (e.g., 'BKN020', 'OVC010CB')."""
        cloud_match = re.match(r'^(CLR|SKC|FEW|SCT|BKN|OVC)(\d{3})?(CB|TCU)?$', cloud_str)
        
        if cloud_match:
            coverage_code = cloud_match.group(1)
            altitude_code = cloud_match.group(2)
            cloud_type = cloud_match.group(3)
            
            coverage = self.cloud_coverage_map.get(coverage_code)
            if not coverage:
                return None
            
            cloud_layer = CloudLayer(coverage=coverage)
            
            if altitude_code:
                cloud_layer.altitude_ft = int(altitude_code) * 100  # Convert to feet
            
            if cloud_type:
                cloud_layer.cloud_type = cloud_type
            
            return cloud_layer
        
        return None
    
    def _parse_temperature_dewpoint(self, temp_str: str) -> Optional[Tuple[int, int]]:
        """Parse temperature/dewpoint (e.g., '25/18', 'M05/M10')."""
        parts = temp_str.split('/')
        if len(parts) != 2:
            return None
        
        try:
            # Parse temperature
            temp_part = parts[0]
            if temp_part.startswith('M'):
                temperature = -int(temp_part[1:])
            else:
                temperature = int(temp_part)
            
            # Parse dewpoint
            dewpoint_part = parts[1]
            if dewpoint_part.startswith('M'):
                dewpoint = -int(dewpoint_part[1:])
            else:
                dewpoint = int(dewpoint_part)
            
            return temperature, dewpoint
            
        except ValueError:
            return None
    
    def _parse_altimeter(self, alt_str: str) -> Optional[float]:
        """Parse altimeter setting (e.g., 'A3012', 'Q1013')."""
        if alt_str.startswith('A'):
            # Inches of mercury (US format)
            try:
                inches_hundredths = int(alt_str[1:])
                return inches_hundredths / 100.0
            except ValueError:
                return None
        elif alt_str.startswith('Q'):
            # Hectopascals (international format)
            try:
                hpa = int(alt_str[1:])
                return hpa * 0.02953  # Convert to inches Hg
            except ValueError:
                return None
        
        return None
    
    def _parse_taf_valid_period(self, period_str: str) -> Optional[Tuple[datetime, datetime]]:
        """Parse TAF valid period (e.g., '251200/251800')."""
        try:
            from_str, to_str = period_str.split('/')
            
            from_day = int(from_str[:2])
            from_hour = int(from_str[2:4])
            
            to_day = int(to_str[:2])
            to_hour = int(to_str[2:4])
            
            now = datetime.utcnow()
            
            valid_from = now.replace(day=from_day, hour=from_hour, minute=0, second=0, microsecond=0)
            valid_to = now.replace(day=to_day, hour=to_hour, minute=0, second=0, microsecond=0)
            
            # Handle month rollover
            if to_day < from_day:
                if now.month == 12:
                    valid_to = valid_to.replace(month=1, year=now.year + 1)
                else:
                    valid_to = valid_to.replace(month=now.month + 1)
            
            return valid_from, valid_to
            
        except (ValueError, IndexError):
            return None
    
    def _parse_taf_conditions(self, parsed: ParsedWeather, components: List[str]) -> ParsedWeather:
        """Parse initial TAF conditions (similar to METAR parsing)."""
        # This would contain similar logic to METAR parsing for initial conditions
        # Simplified for demo purposes
        return parsed
    
    def _parse_taf_groups(self, components: List[str]) -> List[Dict[str, Any]]:
        """Parse TAF forecast groups (BECMG, TEMPO, FM, etc.)."""
        groups = []
        # This would parse change groups in TAF
        # Simplified for demo purposes
        return groups
    
    def _determine_flight_category(self, parsed: ParsedWeather) -> FlightCategory:
        """Determine flight category based on ceiling and visibility."""
        # Get ceiling (lowest broken or overcast layer)
        ceiling_ft = None
        for cloud in parsed.clouds:
            if cloud.coverage in [WeatherCondition.BROKEN, WeatherCondition.OVERCAST]:
                if cloud.altitude_ft is not None:
                    if ceiling_ft is None or cloud.altitude_ft < ceiling_ft:
                        ceiling_ft = cloud.altitude_ft
        
        # Get visibility
        visibility_sm = parsed.visibility.statute_miles if parsed.visibility else None
        
        # Determine category
        if ceiling_ft is None:
            ceiling_ft = 10000  # Assume high ceiling if no broken/overcast layers
        
        if visibility_sm is None:
            visibility_sm = 10.0  # Assume good visibility if not reported
        
        # Apply flight category rules
        if ceiling_ft < 500 or visibility_sm < 1.0:
            return FlightCategory.LIFR
        elif ceiling_ft < 1000 or visibility_sm < 3.0:
            return FlightCategory.IFR
        elif ceiling_ft <= 3000 or visibility_sm <= 5.0:
            return FlightCategory.MVFR
        else:
            return FlightCategory.VFR
    
    def _is_weather_phenomena(self, component: str) -> bool:
        """Check if component is a weather phenomena group."""
        # Remove intensity and descriptor prefixes
        test_str = component
        if test_str.startswith(('+', '-')):
            test_str = test_str[1:]
        
        descriptors = ['VC', 'MI', 'PR', 'BC', 'DR', 'BL', 'SH', 'TS', 'FZ']
        for desc in descriptors:
            if test_str.startswith(desc):
                test_str = test_str[len(desc):]
                break
        
        # Check if remaining part contains weather phenomena codes
        return any(code in test_str for code in self.weather_phenomena_map.keys())
    
    def _is_cloud_group(self, component: str) -> bool:
        """Check if component is a cloud group."""
        return bool(re.match(r'^(CLR|SKC|FEW|SCT|BKN|OVC)(\d{3})?(CB|TCU)?$', component))
    
    def _calculate_confidence(self, parsed: ParsedWeather) -> float:
        """Calculate parsing confidence based on successfully parsed elements."""
        score = 0.0
        total_possible = 0.0
        
        # Station ID
        if parsed.station:
            score += 1.0
        total_possible += 1.0
        
        # Time
        if parsed.report_time:
            score += 1.0
        total_possible += 1.0
        
        # Wind
        if parsed.wind:
            score += 1.0
        total_possible += 1.0
        
        # Visibility
        if parsed.visibility:
            score += 1.0
        total_possible += 1.0
        
        # Clouds
        if parsed.clouds:
            score += 1.0
        total_possible += 1.0
        
        # Temperature/Dewpoint
        if parsed.temperature_c is not None:
            score += 1.0
        total_possible += 1.0
        
        # Altimeter
        if parsed.altimeter_inhg:
            score += 1.0
        total_possible += 1.0
        
        return score / total_possible if total_possible > 0 else 0.0


def create_sample_weather_reports() -> List[Dict[str, str]]:
    """Create sample METAR and TAF reports for testing."""
    return [
        {
            'type': 'METAR',
            'station': 'KDFW',
            'report': 'METAR KDFW 251253Z 27008KT 10SM FEW250 25/18 A3012 RMK AO2 SLP201 T02500178',
            'description': 'Dallas/Fort Worth - Clear conditions, light winds'
        },
        {
            'type': 'METAR', 
            'station': 'KLAX',
            'report': 'METAR KLAX 251253Z 24005KT 2SM BR BKN008 OVC015 18/17 A2995 RMK AO2 SLP142',
            'description': 'Los Angeles - Low visibility in mist, broken clouds'
        },
        {
            'type': 'METAR',
            'station': 'KJFK',
            'report': 'METAR KJFK 251251Z 28015G25KT 1/2SM +RA FG BKN005 OVC010 15/14 A2980 RMK AO2 P0045',
            'description': 'JFK - Heavy rain, fog, very low visibility'
        },
        {
            'type': 'METAR',
            'station': 'KASE',
            'report': 'METAR KASE 251253Z 27025G35KT 3SM -SN BKN020 OVC035 M05/M08 A2985 RMK AO2',
            'description': 'Aspen - High winds, light snow, cold temperatures'
        },
        {
            'type': 'TAF',
            'station': 'KDFW',
            'report': 'TAF KDFW 251200Z 251218 27008KT P6SM FEW250 TEMPO 1416 BKN015 BECMG 1618 35012KT',
            'description': 'Dallas/Fort Worth - Generally good conditions with temporary clouds'
        },
        {
            'type': 'TAF',
            'station': 'KLAX',
            'report': 'TAF KLAX 251200Z 251218 24005KT 3SM BR BKN010 FM1500 26008KT 5SM HZ SCT015 BKN025',
            'description': 'Los Angeles - Marine layer clearing to hazy conditions'
        }
    ]
