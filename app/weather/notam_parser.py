"""
NOTAM (Notice to Airmen) parsing and classification system.
Analyzes NOTAMs for operational impact on flight operations.
"""
import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum


class NOTAMType(Enum):
    """Types of NOTAMs."""
    RUNWAY = "runway"
    TAXIWAY = "taxiway"
    APPROACH = "approach"
    NAVAID = "navaid"
    AIRSPACE = "airspace"
    AIRPORT_SERVICES = "airport_services"
    CONSTRUCTION = "construction"
    LIGHTING = "lighting"
    FREQUENCY = "frequency"
    OBSTACLE = "obstacle"
    MILITARY = "military"
    WEATHER = "weather"
    OTHER = "other"


class ImpactLevel(Enum):
    """Impact level of NOTAM on operations."""
    CRITICAL = "critical"    # Prevents operations
    HIGH = "high"           # Major impact on operations
    MODERATE = "moderate"   # Some impact on operations
    LOW = "low"            # Minimal impact
    INFO = "info"          # Informational only


class NOTAMStatus(Enum):
    """NOTAM status."""
    ACTIVE = "active"
    CANCELLED = "cancelled"
    REPLACED = "replaced"
    EXPIRED = "expired"


@dataclass
class NOTAMPeriod:
    """NOTAM effective period."""
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    permanent: bool = False
    estimated: bool = False


@dataclass
class RunwayInfo:
    """Runway-specific information."""
    runway_id: Optional[str] = None
    closed: bool = False
    length_available: Optional[int] = None
    displaced_threshold: Optional[int] = None
    restrictions: List[str] = None


@dataclass
class ParsedNOTAM:
    """Parsed NOTAM information."""
    notam_id: str
    station: str
    notam_type: NOTAMType
    impact_level: ImpactLevel
    status: NOTAMStatus = NOTAMStatus.ACTIVE
    
    # Content
    subject: str = ""
    description: str = ""
    conditions: List[str] = None
    
    # Timing
    effective_period: Optional[NOTAMPeriod] = None
    
    # Location specific
    runway_info: Optional[RunwayInfo] = None
    navaid_affected: List[str] = None
    frequencies_affected: List[str] = None
    
    # Raw data
    raw_text: str = ""
    parsing_confidence: float = 0.0
    parsing_notes: List[str] = None


class NOTAMParser:
    """Advanced NOTAM parser and classifier."""
    
    def __init__(self):
        self.runway_patterns = [
            r'RWY\s*(\d{2}[LCR]?)',
            r'RUNWAY\s*(\d{2}[LCR]?)',
            r'(\d{2}[LCR]?)\s*(?:RWY|RUNWAY)',
        ]
        
        self.critical_keywords = [
            'closed', 'clsd', 'unusable', 'out of service',
            'not available', 'n/a', 'inoperative', 'inop'
        ]
        
        self.high_impact_keywords = [
            'reduced', 'shortened', 'displaced', 'limited',
            'restricted', 'caution', 'hazard', 'obstacle'
        ]
        
        self.navaid_types = [
            'ILS', 'VOR', 'DME', 'TACAN', 'NDB', 'GPS', 'RNAV',
            'LOC', 'GS', 'MM', 'OM', 'IM', 'LDA', 'SDF'
        ]
        
        self.approach_keywords = [
            'approach', 'apch', 'landing', 'departure', 'dep',
            'takeoff', 'to', 'missed approach', 'ma'
        ]
    
    def parse_notam(self, notam_text: str) -> ParsedNOTAM:
        """
        Parse a NOTAM into structured data.
        
        Args:
            notam_text: Raw NOTAM text
            
        Returns:
            ParsedNOTAM object with parsed information
        """
        notam_text = notam_text.strip()
        
        parsed = ParsedNOTAM(
            notam_id="",
            station="",
            notam_type=NOTAMType.OTHER,
            impact_level=ImpactLevel.INFO,
            raw_text=notam_text,
            conditions=[],
            navaid_affected=[],
            frequencies_affected=[],
            parsing_notes=[]
        )
        
        try:
            # Extract NOTAM ID and station
            self._extract_id_and_station(parsed, notam_text)
            
            # Extract effective period
            parsed.effective_period = self._extract_effective_period(notam_text)
            
            # Classify NOTAM type
            parsed.notam_type = self._classify_notam_type(notam_text)
            
            # Extract specific information based on type
            if parsed.notam_type == NOTAMType.RUNWAY:
                parsed.runway_info = self._extract_runway_info(notam_text)
            elif parsed.notam_type == NOTAMType.NAVAID:
                parsed.navaid_affected = self._extract_navaid_info(notam_text)
            elif parsed.notam_type == NOTAMType.FREQUENCY:
                parsed.frequencies_affected = self._extract_frequency_info(notam_text)
            
            # Determine impact level
            parsed.impact_level = self._assess_impact_level(notam_text, parsed.notam_type)
            
            # Extract subject and description
            parsed.subject, parsed.description = self._extract_subject_description(notam_text)
            
            # Extract conditions
            parsed.conditions = self._extract_conditions(notam_text)
            
            # Calculate confidence
            parsed.parsing_confidence = self._calculate_confidence(parsed)
            
        except Exception as e:
            parsed.parsing_notes.append(f"Parsing error: {str(e)}")
            parsed.parsing_confidence = 0.0
        
        return parsed
    
    def _extract_id_and_station(self, parsed: ParsedNOTAM, text: str) -> None:
        """Extract NOTAM ID and station identifier."""
        # Look for NOTAM ID patterns
        id_patterns = [
            r'NOTAM\s+([A-Z]\d{4}/\d{2})',
            r'([A-Z]\d{4}/\d{2})',
            r'NOTAM\s+(\d+/\d+)',
            r'(\d+/\d+)'
        ]
        
        for pattern in id_patterns:
            match = re.search(pattern, text)
            if match:
                parsed.notam_id = match.group(1)
                break
        
        # Extract station (4-letter ICAO code)
        station_match = re.search(r'\b([A-Z]{4})\b', text)
        if station_match:
            parsed.station = station_match.group(1)
    
    def _extract_effective_period(self, text: str) -> Optional[NOTAMPeriod]:
        """Extract effective period from NOTAM text."""
        period = NOTAMPeriod()
        
        # Look for date/time patterns
        datetime_patterns = [
            r'(\d{10})-(\d{10})',  # YYMMDDHHmm-YYMMDDHHmm
            r'(\d{8})\s*(\d{4})-(\d{8})\s*(\d{4})',  # YYYYMMDD HHMM-YYYYMMDD HHMM
            r'FROM\s+(\d{8})\s*(\d{4})\s+TO\s+(\d{8})\s*(\d{4})',
            r'EFF\s+(\d{8})\s*(\d{4})',  # Effective date only
        ]
        
        for pattern in datetime_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                groups = match.groups()
                if len(groups) >= 2:
                    try:
                        # Parse start time
                        if len(groups[0]) == 10:  # YYMMDDHHmm format
                            start_str = groups[0]
                            year = 2000 + int(start_str[:2])
                            month = int(start_str[2:4])
                            day = int(start_str[4:6])
                            hour = int(start_str[6:8])
                            minute = int(start_str[8:10])
                            period.start_time = datetime(year, month, day, hour, minute)
                        
                        # Parse end time if available
                        if len(groups) > 1 and groups[1]:
                            if len(groups[1]) == 10:  # YYMMDDHHmm format
                                end_str = groups[1]
                                year = 2000 + int(end_str[:2])
                                month = int(end_str[2:4])
                                day = int(end_str[4:6])
                                hour = int(end_str[6:8])
                                minute = int(end_str[8:10])
                                period.end_time = datetime(year, month, day, hour, minute)
                        
                        break
                    except ValueError:
                        continue
        
        # Check for permanent NOTAMs
        if re.search(r'\bPERM\b|\bPERMANENT\b', text, re.IGNORECASE):
            period.permanent = True
        
        # Check for estimated times
        if re.search(r'\bEST\b|\bESTIMATED\b', text, re.IGNORECASE):
            period.estimated = True
        
        return period if period.start_time or period.permanent else None
    
    def _classify_notam_type(self, text: str) -> NOTAMType:
        """Classify NOTAM type based on content."""
        text_lower = text.lower()
        
        # Runway-related
        if any(re.search(pattern, text, re.IGNORECASE) for pattern in self.runway_patterns):
            return NOTAMType.RUNWAY
        
        # Taxiway-related
        if re.search(r'\btwy\b|\btaxiway\b', text_lower):
            return NOTAMType.TAXIWAY
        
        # Navigation aid related
        if any(navaid in text.upper() for navaid in self.navaid_types):
            return NOTAMType.NAVAID
        
        # Approach related
        if any(keyword in text_lower for keyword in self.approach_keywords):
            return NOTAMType.APPROACH
        
        # Airspace related
        if re.search(r'\bairspace\b|\bairway\b|\bprohibited\b|\brestricted\b', text_lower):
            return NOTAMType.AIRSPACE
        
        # Lighting related
        if re.search(r'\blight\b|\blighting\b|\bpapi\b|\bvasi\b|\breil\b', text_lower):
            return NOTAMType.LIGHTING
        
        # Frequency related
        if re.search(r'\bfreq\b|\bfrequency\b|\bmhz\b|\bkhz\b', text_lower):
            return NOTAMType.FREQUENCY
        
        # Construction related
        if re.search(r'\bconstruction\b|\bconstr\b|\bwork\b|\bmaintenance\b', text_lower):
            return NOTAMType.CONSTRUCTION
        
        # Airport services
        if re.search(r'\bfuel\b|\bcustoms\b|\bfire\b|\brescue\b|\bservices\b', text_lower):
            return NOTAMType.AIRPORT_SERVICES
        
        # Obstacle related
        if re.search(r'\bobstacle\b|\bobstruction\b|\bcrane\b|\btower\b', text_lower):
            return NOTAMType.OBSTACLE
        
        # Military related
        if re.search(r'\bmilitary\b|\btraining\b|\bexercise\b|\bweapons\b', text_lower):
            return NOTAMType.MILITARY
        
        return NOTAMType.OTHER
    
    def _assess_impact_level(self, text: str, notam_type: NOTAMType) -> ImpactLevel:
        """Assess the operational impact level of the NOTAM."""
        text_lower = text.lower()
        
        # Critical impact keywords
        if any(keyword in text_lower for keyword in self.critical_keywords):
            return ImpactLevel.CRITICAL
        
        # Type-specific critical conditions
        if notam_type == NOTAMType.RUNWAY:
            if re.search(r'runway\s+closed|rwy\s+closed', text_lower):
                return ImpactLevel.CRITICAL
        
        if notam_type == NOTAMType.APPROACH:
            if re.search(r'approach\s+not\s+available|apch\s+n/a', text_lower):
                return ImpactLevel.CRITICAL
        
        # High impact keywords
        if any(keyword in text_lower for keyword in self.high_impact_keywords):
            return ImpactLevel.HIGH
        
        # Type-specific high impact
        if notam_type in [NOTAMType.RUNWAY, NOTAMType.APPROACH, NOTAMType.NAVAID]:
            return ImpactLevel.HIGH
        
        # Moderate impact for operational NOTAMs
        if notam_type in [NOTAMType.TAXIWAY, NOTAMType.LIGHTING, NOTAMType.CONSTRUCTION]:
            return ImpactLevel.MODERATE
        
        # Low impact for informational NOTAMs
        if notam_type in [NOTAMType.FREQUENCY, NOTAMType.AIRPORT_SERVICES]:
            return ImpactLevel.LOW
        
        return ImpactLevel.INFO
    
    def _extract_runway_info(self, text: str) -> Optional[RunwayInfo]:
        """Extract runway-specific information."""
        runway_info = RunwayInfo(restrictions=[])
        
        # Extract runway identifier
        for pattern in self.runway_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                runway_info.runway_id = match.group(1)
                break
        
        # Check if runway is closed
        if any(keyword in text.lower() for keyword in ['closed', 'clsd']):
            runway_info.closed = True
        
        # Extract length information
        length_match = re.search(r'(\d{4,5})\s*(?:ft|feet|m|meters)', text, re.IGNORECASE)
        if length_match:
            runway_info.length_available = int(length_match.group(1))
        
        # Extract displaced threshold
        threshold_match = re.search(r'displaced\s+(\d+)\s*(?:ft|feet)', text, re.IGNORECASE)
        if threshold_match:
            runway_info.displaced_threshold = int(threshold_match.group(1))
        
        # Extract restrictions
        restriction_keywords = ['weight limit', 'ppr', 'prior permission', 'daylight only', 'vfr only']
        for keyword in restriction_keywords:
            if keyword in text.lower():
                runway_info.restrictions.append(keyword)
        
        return runway_info if runway_info.runway_id else None
    
    def _extract_navaid_info(self, text: str) -> List[str]:
        """Extract navigation aid information."""
        navaids = []
        
        for navaid_type in self.navaid_types:
            if navaid_type in text.upper():
                navaids.append(navaid_type)
        
        return navaids
    
    def _extract_frequency_info(self, text: str) -> List[str]:
        """Extract frequency information."""
        frequencies = []
        
        # Look for frequency patterns
        freq_patterns = [
            r'(\d{3}\.\d{1,3})\s*mhz',
            r'(\d{3,4})\s*khz',
            r'freq\s+(\d{3}\.\d{1,3})',
        ]
        
        for pattern in freq_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            frequencies.extend(matches)
        
        return frequencies
    
    def _extract_subject_description(self, text: str) -> Tuple[str, str]:
        """Extract subject and detailed description."""
        lines = text.split('\n')
        
        # First line is often the subject
        subject = lines[0].strip() if lines else ""
        
        # Rest is description
        description = '\n'.join(lines[1:]).strip() if len(lines) > 1 else ""
        
        # Clean up subject (remove NOTAM ID if present)
        subject = re.sub(r'^NOTAM\s+[A-Z]\d{4}/\d{2}\s*', '', subject, flags=re.IGNORECASE)
        subject = re.sub(r'^[A-Z]\d{4}/\d{2}\s*', '', subject)
        
        return subject, description
    
    def _extract_conditions(self, text: str) -> List[str]:
        """Extract operational conditions and restrictions."""
        conditions = []
        
        condition_patterns = [
            r'condition:\s*([^\n]+)',
            r'restriction:\s*([^\n]+)',
            r'caution:\s*([^\n]+)',
            r'note:\s*([^\n]+)',
        ]
        
        for pattern in condition_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            conditions.extend(matches)
        
        return conditions
    
    def _calculate_confidence(self, parsed: ParsedNOTAM) -> float:
        """Calculate parsing confidence based on extracted information."""
        score = 0.0
        total_possible = 0.0
        
        # NOTAM ID
        if parsed.notam_id:
            score += 1.0
        total_possible += 1.0
        
        # Station
        if parsed.station:
            score += 1.0
        total_possible += 1.0
        
        # Type classification
        if parsed.notam_type != NOTAMType.OTHER:
            score += 1.0
        total_possible += 1.0
        
        # Effective period
        if parsed.effective_period:
            score += 1.0
        total_possible += 1.0
        
        # Type-specific information
        if parsed.notam_type == NOTAMType.RUNWAY and parsed.runway_info:
            score += 1.0
        elif parsed.notam_type == NOTAMType.NAVAID and parsed.navaid_affected:
            score += 1.0
        elif parsed.notam_type == NOTAMType.FREQUENCY and parsed.frequencies_affected:
            score += 1.0
        else:
            score += 0.5  # Partial credit for other types
        total_possible += 1.0
        
        return score / total_possible if total_possible > 0 else 0.0


def create_sample_notams() -> List[Dict[str, str]]:
    """Create sample NOTAMs for testing."""
    return [
        {
            'id': 'A1234/24',
            'station': 'KDFW',
            'text': '''NOTAM A1234/24 KDFW
RWY 18L/36R CLOSED DUE TO CONSTRUCTION
EFF 2403251200-2403251800
CONTACT TOWER FOR ALTERNATE RUNWAY ASSIGNMENT''',
            'description': 'Runway closure at Dallas/Fort Worth'
        },
        {
            'id': 'B5678/24',
            'station': 'KLAX',
            'text': '''NOTAM B5678/24 KLAX  
ILS RWY 25L GLIDESLOPE OUT OF SERVICE
EFF 2403251000-2403261000 EST
LOCALIZER AVAILABLE, CONTACT APPROACH FOR VECTORS''',
            'description': 'ILS glideslope out of service at LAX'
        },
        {
            'id': 'C9012/24',
            'station': 'KJFK',
            'text': '''NOTAM C9012/24 KJFK
TWY A BETWEEN A7 AND A9 CLOSED FOR MAINTENANCE
EFF 2403252200-2403260600
USE TWY B FOR TERMINAL ACCESS''',
            'description': 'Taxiway closure at JFK'
        },
        {
            'id': 'D3456/24',
            'station': 'KASE',
            'text': '''NOTAM D3456/24 KASE
RWY 15/33 SHORTENED TO 6400FT DUE TO SNOW REMOVAL EQUIPMENT
EFF 2403250600-2403251200
DISPLACED THRESHOLD 15: 600FT''',
            'description': 'Runway shortened at Aspen due to snow operations'
        },
        {
            'id': 'E7890/24',
            'station': 'KBOS',
            'text': '''NOTAM E7890/24 KBOS
CONSTRUCTION CRANE 150FT AGL 1/2 NM NORTHEAST OF FIELD
EFF 2403201200-2403301200
CAUTION ADVISED FOR ALL OPERATIONS''',
            'description': 'Obstacle NOTAM for construction crane at Boston'
        },
        {
            'id': 'F2468/24',
            'station': 'KORD',
            'text': '''NOTAM F2468/24 KORD
APPROACH CONTROL FREQ 120.55 OUT OF SERVICE
EFF 2403251400-2403251600
USE ALTERNATE FREQ 119.35 FOR APPROACH CONTROL''',
            'description': 'Frequency change at Chicago O\'Hare'
        }
    ]
