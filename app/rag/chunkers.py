"""
Text chunking utilities for RAG system.
Handles different document types with appropriate chunking strategies.
"""
import re
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime, timedelta
import json


class TextChunk:
    """Represents a text chunk with metadata."""
    
    def __init__(
        self,
        content: str,
        ordinal: int,
        page_from: Optional[int] = None,
        page_to: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.content = content.strip()
        self.ordinal = ordinal
        self.page_from = page_from
        self.page_to = page_to
        self.metadata = metadata or {}
    
    def __len__(self):
        return len(self.content)
    
    def __str__(self):
        return self.content[:100] + "..." if len(self.content) > 100 else self.content


class BaseChunker:
    """Base class for text chunkers."""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 150):
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk(self, text: str, metadata: Dict[str, Any] = None) -> List[TextChunk]:
        """Chunk text into segments."""
        raise NotImplementedError
    
    def _split_by_tokens(self, text: str) -> List[str]:
        """Simple token splitting (approximation)."""
        # Rough approximation: 1 token ≈ 4 characters
        target_chars = self.chunk_size * 4
        overlap_chars = self.overlap * 4
        
        if len(text) <= target_chars:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + target_chars
            
            if end >= len(text):
                chunks.append(text[start:])
                break
            
            # Try to break at sentence boundary
            sentence_end = text.rfind('.', start, end)
            if sentence_end > start + target_chars // 2:
                end = sentence_end + 1
            else:
                # Try to break at word boundary
                word_end = text.rfind(' ', start, end)
                if word_end > start + target_chars // 2:
                    end = word_end
            
            chunks.append(text[start:end])
            start = end - overlap_chars
        
        return chunks


class SOPChunker(BaseChunker):
    """Chunker for Standard Operating Procedures."""
    
    def chunk(self, text: str, metadata: Dict[str, Any] = None) -> List[TextChunk]:
        """Chunk SOP text preserving section structure."""
        metadata = metadata or {}
        
        # Split by headers first
        sections = self._split_by_headers(text)
        
        chunks = []
        ordinal = 0
        
        for section in sections:
            if len(section) <= self.chunk_size * 4:  # Small section
                chunks.append(TextChunk(
                    content=section,
                    ordinal=ordinal,
                    metadata={**metadata, 'section': True}
                ))
                ordinal += 1
            else:
                # Large section - split further
                section_chunks = self._split_by_tokens(section)
                for chunk_text in section_chunks:
                    chunks.append(TextChunk(
                        content=chunk_text,
                        ordinal=ordinal,
                        metadata=metadata
                    ))
                    ordinal += 1
        
        return chunks
    
    def _split_by_headers(self, text: str) -> List[str]:
        """Split text by markdown headers."""
        # Match headers (# ## ### etc.)
        header_pattern = r'^#{1,6}\s+.+$'
        
        sections = []
        current_section = []
        
        for line in text.split('\n'):
            if re.match(header_pattern, line, re.MULTILINE):
                if current_section:
                    sections.append('\n'.join(current_section))
                    current_section = [line]
                else:
                    current_section = [line]
            else:
                current_section.append(line)
        
        if current_section:
            sections.append('\n'.join(current_section))
        
        return sections


class NOTAMChunker(BaseChunker):
    """Chunker for NOTAM data."""
    
    def chunk(self, text: str, metadata: Dict[str, Any] = None) -> List[TextChunk]:
        """Chunk NOTAM text, typically 1-3 lines per chunk."""
        metadata = metadata or {}
        
        # Split by NOTAM entries (typically start with airport code)
        notam_entries = self._split_notam_entries(text)
        
        chunks = []
        ordinal = 0
        
        for entry in notam_entries:
            # Parse NOTAM metadata
            notam_meta = self._parse_notam_metadata(entry)
            
            chunks.append(TextChunk(
                content=entry,
                ordinal=ordinal,
                metadata={**metadata, **notam_meta}
            ))
            ordinal += 1
        
        return chunks
    
    def _split_notam_entries(self, text: str) -> List[str]:
        """Split text into individual NOTAM entries."""
        # NOTAMs typically separated by blank lines or start with airport codes
        entries = []
        current_entry = []
        
        for line in text.split('\n'):
            line = line.strip()
            if not line:
                if current_entry:
                    entries.append('\n'.join(current_entry))
                    current_entry = []
            elif self._looks_like_notam_start(line):
                if current_entry:
                    entries.append('\n'.join(current_entry))
                current_entry = [line]
            else:
                current_entry.append(line)
        
        if current_entry:
            entries.append('\n'.join(current_entry))
        
        return entries
    
    def _looks_like_notam_start(self, line: str) -> bool:
        """Check if line looks like start of NOTAM."""
        # Look for patterns like "KDFW 12/345" or "A1234/24"
        patterns = [
            r'^[A-Z]{4}\s+\d{2}/\d{3}',  # ICAO + number
            r'^[A-Z]\d{4}/\d{2}',        # A1234/24 format
            r'^\d{2}/\d{3}\s+NOTAM',     # Number + NOTAM
        ]
        
        return any(re.match(pattern, line) for pattern in patterns)
    
    def _parse_notam_metadata(self, entry: str) -> Dict[str, Any]:
        """Parse metadata from NOTAM entry."""
        metadata = {}
        
        # Extract ICAO code
        icao_match = re.search(r'\b([A-Z]{4})\b', entry)
        if icao_match:
            metadata['icao'] = icao_match.group(1)
        
        # Look for runway references
        runway_match = re.search(r'\bRWY?\s*(\d{2}[LRC]?)\b', entry, re.IGNORECASE)
        if runway_match:
            metadata['runway'] = runway_match.group(1)
        
        # Look for time references
        if 'PERM' in entry:
            metadata['duration'] = 'permanent'
        elif re.search(r'\d{10}', entry):  # Looks like datetime
            metadata['duration'] = 'temporary'
        
        # Classify NOTAM type
        if any(word in entry.upper() for word in ['RWY', 'RUNWAY']):
            metadata['notam_type'] = 'runway'
        elif any(word in entry.upper() for word in ['TWY', 'TAXIWAY']):
            metadata['notam_type'] = 'taxiway'
        elif any(word in entry.upper() for word in ['NAVAID', 'ILS', 'VOR']):
            metadata['notam_type'] = 'navaid'
        else:
            metadata['notam_type'] = 'info'
        
        return metadata


class WeatherChunker(BaseChunker):
    """Chunker for weather data."""
    
    def chunk(self, data: str, metadata: Dict[str, Any] = None) -> List[TextChunk]:
        """Chunk weather data into structured facts."""
        metadata = metadata or {}
        
        try:
            # Try to parse as JSON first
            weather_data = json.loads(data) if isinstance(data, str) else data
        except (json.JSONDecodeError, TypeError):
            # Treat as raw text
            return self._chunk_weather_text(data, metadata)
        
        return self._chunk_weather_json(weather_data, metadata)
    
    def _chunk_weather_json(self, data: Dict[str, Any], metadata: Dict[str, Any]) -> List[TextChunk]:
        """Chunk structured weather data."""
        chunks = []
        ordinal = 0
        
        icao = data.get('icao', metadata.get('icao', 'UNKNOWN'))
        
        # Current conditions chunk
        if 'metar' in data:
            metar_text = self._format_metar_summary(data['metar'], icao)
            chunks.append(TextChunk(
                content=metar_text,
                ordinal=ordinal,
                metadata={**metadata, 'weather_type': 'current', 'icao': icao}
            ))
            ordinal += 1
        
        # Forecast chunk
        if 'taf' in data:
            taf_text = self._format_taf_summary(data['taf'], icao)
            chunks.append(TextChunk(
                content=taf_text,
                ordinal=ordinal,
                metadata={**metadata, 'weather_type': 'forecast', 'icao': icao}
            ))
            ordinal += 1
        
        # Risk assessment chunk
        if 'risk_assessment' in data:
            risk_text = self._format_risk_summary(data['risk_assessment'], icao)
            chunks.append(TextChunk(
                content=risk_text,
                ordinal=ordinal,
                metadata={**metadata, 'weather_type': 'risk', 'icao': icao}
            ))
            ordinal += 1
        
        return chunks
    
    def _chunk_weather_text(self, text: str, metadata: Dict[str, Any]) -> List[TextChunk]:
        """Chunk raw weather text."""
        # Split by METAR/TAF entries
        entries = re.split(r'\n(?=METAR|TAF|SPECI)', text)
        
        chunks = []
        ordinal = 0
        
        for entry in entries:
            if entry.strip():
                chunks.append(TextChunk(
                    content=entry.strip(),
                    ordinal=ordinal,
                    metadata=metadata
                ))
                ordinal += 1
        
        return chunks
    
    def _format_metar_summary(self, metar: Dict[str, Any], icao: str) -> str:
        """Format METAR data as readable summary."""
        summary_parts = [f"Current conditions at {icao}:"]
        
        if 'visibility_sm' in metar:
            summary_parts.append(f"Visibility: {metar['visibility_sm']} SM")
        
        if 'ceiling_ft' in metar:
            summary_parts.append(f"Ceiling: {metar['ceiling_ft']} ft")
        
        if 'wind' in metar:
            wind = metar['wind']
            summary_parts.append(f"Wind: {wind.get('direction', '???')}°/{wind.get('speed', '?')} kts")
        
        if 'phenomena' in metar and metar['phenomena']:
            summary_parts.append(f"Weather: {', '.join(metar['phenomena'])}")
        
        return ' '.join(summary_parts)
    
    def _format_taf_summary(self, taf: Dict[str, Any], icao: str) -> str:
        """Format TAF data as readable summary."""
        summary_parts = [f"Forecast for {icao}:"]
        
        if 'periods' in taf:
            for i, period in enumerate(taf['periods'][:3]):  # First 3 periods
                period_text = f"Period {i+1}:"
                if 'visibility_sm' in period:
                    period_text += f" vis {period['visibility_sm']} SM"
                if 'ceiling_ft' in period:
                    period_text += f" ceil {period['ceiling_ft']} ft"
                summary_parts.append(period_text)
        
        return ' '.join(summary_parts)
    
    def _format_risk_summary(self, risk: Dict[str, Any], icao: str) -> str:
        """Format risk assessment as readable summary."""
        risk_level = risk.get('level', 'unknown')
        score = risk.get('score', 0)
        
        summary = f"Risk assessment for {icao}: {risk_level.upper()} ({score} points)"
        
        if 'factors' in risk:
            factors = risk['factors'][:3]  # Top 3 factors
            if factors:
                summary += f" Key factors: {', '.join(factors)}"
        
        return summary


class VendorChunker(BaseChunker):
    """Chunker for vendor information."""
    
    def chunk(self, text: str, metadata: Dict[str, Any] = None) -> List[TextChunk]:
        """Chunk vendor directory information."""
        metadata = metadata or {}
        
        # Split by vendor entries (look for headers or contact blocks)
        vendors = self._split_vendor_entries(text)
        
        chunks = []
        ordinal = 0
        
        for vendor_text in vendors:
            vendor_meta = self._parse_vendor_metadata(vendor_text)
            
            chunks.append(TextChunk(
                content=vendor_text,
                ordinal=ordinal,
                metadata={**metadata, **vendor_meta}
            ))
            ordinal += 1
        
        return chunks
    
    def _split_vendor_entries(self, text: str) -> List[str]:
        """Split text into individual vendor entries."""
        # Look for vendor name patterns or contact blocks
        entries = []
        current_entry = []
        
        for line in text.split('\n'):
            line = line.strip()
            if not line:
                continue
            
            # Look for vendor name patterns
            if (self._looks_like_vendor_header(line) and current_entry):
                entries.append('\n'.join(current_entry))
                current_entry = [line]
            else:
                current_entry.append(line)
        
        if current_entry:
            entries.append('\n'.join(current_entry))
        
        return entries
    
    def _looks_like_vendor_header(self, line: str) -> bool:
        """Check if line looks like vendor header."""
        # Look for company name patterns
        patterns = [
            r'^[A-Z][a-zA-Z\s&]+(?:Aviation|Airlines|Services|Corp|Inc|LLC)',
            r'^[A-Z]{2,}\s+[A-Z][a-zA-Z\s]+',  # ALL CAPS followed by title case
            r'^\*\*[^*]+\*\*',  # Markdown bold
            r'^#{1,3}\s+',      # Markdown headers
        ]
        
        return any(re.match(pattern, line) for pattern in patterns)
    
    def _parse_vendor_metadata(self, text: str) -> Dict[str, Any]:
        """Parse metadata from vendor entry."""
        metadata = {}
        
        # Extract ICAO codes
        icao_matches = re.findall(r'\b([A-Z]{4})\b', text)
        if icao_matches:
            metadata['icao'] = icao_matches[0]  # First one
            metadata['airports_served'] = icao_matches
        
        # Extract contact info
        email_match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
        if email_match:
            metadata['email'] = email_match.group(0)
        
        phone_match = re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', text)
        if phone_match:
            metadata['phone'] = phone_match.group(0)
        
        # Determine vendor type
        if any(word in text.lower() for word in ['fuel', 'avfuel', 'jet-a']):
            metadata['vendor_kind'] = 'fuel'
        elif any(word in text.lower() for word in ['ground', 'handling', 'ramp']):
            metadata['vendor_kind'] = 'ground_handling'
        elif any(word in text.lower() for word in ['catering', 'food', 'beverage']):
            metadata['vendor_kind'] = 'catering'
        elif any(word in text.lower() for word in ['hangar', 'storage']):
            metadata['vendor_kind'] = 'hangar'
        else:
            metadata['vendor_kind'] = 'general'
        
        return metadata


def get_chunker(source: str) -> BaseChunker:
    """Get appropriate chunker for document source."""
    chunkers = {
        'sop': SOPChunker(chunk_size=1000, overlap=150),
        'policy': SOPChunker(chunk_size=800, overlap=100),
        'notam': NOTAMChunker(chunk_size=500, overlap=50),
        'weather': WeatherChunker(chunk_size=600, overlap=75),
        'vendor': VendorChunker(chunk_size=800, overlap=100),
        'audit': SOPChunker(chunk_size=1200, overlap=200),
        'trip_pack': SOPChunker(chunk_size=1000, overlap=150),
    }
    
    return chunkers.get(source, BaseChunker(chunk_size=1000, overlap=150))
