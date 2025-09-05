"""
Database models for the ITPS Flight Plan Validation system.
"""
from sqlalchemy import Column, String, Float, Integer, ForeignKey
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class Airport(Base):
    """Airport model with basic information and runway data."""
    __tablename__ = "airports"
    
    icao = Column(String(4), primary_key=True)
    name = Column(String(255), nullable=False)
    country = Column(String(2), nullable=False)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    longest_runway_ft = Column(Integer, nullable=False)
    runway_idents = Column(String(500), nullable=False)  # comma-separated runway identifiers
    
    # Relationship to runways
    runways = relationship("Runway", back_populates="airport")
    
    def __repr__(self):
        return f"<Airport(icao='{self.icao}', name='{self.name}')>"


class Runway(Base):
    """Runway model with detailed runway information."""
    __tablename__ = "runways"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    airport_icao = Column(String(4), ForeignKey("airports.icao"), nullable=False)
    ident = Column(String(10), nullable=False)
    length_ft = Column(Integer, nullable=False)
    heading_deg = Column(Integer, nullable=False)
    
    # Relationship to airport
    airport = relationship("Airport", back_populates="runways")
    
    def __repr__(self):
        return f"<Runway(ident='{self.ident}', airport='{self.airport_icao}', length={self.length_ft}ft)>"
