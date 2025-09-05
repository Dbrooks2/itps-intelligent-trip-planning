"""
Crew scheduling database models for ITPS.
"""
from sqlalchemy import Column, String, Integer, Float, DateTime, Boolean, ForeignKey, Text, Date
from sqlalchemy.orm import relationship
from datetime import datetime, timedelta
from app.db.models import Base


class CrewMember(Base):
    """Individual crew member with qualifications and availability."""
    __tablename__ = "crew_members"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    employee_id = Column(String(20), unique=True, nullable=False)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    phone = Column(String(20))
    
    # Position and qualifications
    position = Column(String(20), nullable=False)  # PIC, SIC, FA, etc.
    license_number = Column(String(50))
    license_type = Column(String(20))  # ATP, CPL, PPL
    medical_class = Column(Integer)  # 1, 2, 3
    medical_expiry = Column(Date)
    
    # Type ratings (comma-separated)
    type_ratings = Column(Text)  # "C560,G550,C25B"
    
    # Experience
    total_hours = Column(Float, default=0.0)
    pic_hours = Column(Float, default=0.0)
    sic_hours = Column(Float, default=0.0)
    
    # Availability and status
    active = Column(Boolean, default=True)
    base_airport = Column(String(4))  # ICAO code
    timezone = Column(String(50), default='UTC')
    
    # Duty time tracking
    current_duty_start = Column(DateTime)
    last_rest_start = Column(DateTime)
    
    # Relationships
    assignments = relationship("CrewAssignment", back_populates="crew_member")
    availability = relationship("CrewAvailability", back_populates="crew_member")
    
    def __repr__(self):
        return f"<CrewMember(id={self.employee_id}, name='{self.first_name} {self.last_name}', position='{self.position}')>"
    
    def get_type_ratings_list(self):
        """Get type ratings as a list."""
        if not self.type_ratings:
            return []
        return [rating.strip() for rating in self.type_ratings.split(',')]
    
    def is_qualified_for_aircraft(self, aircraft_type):
        """Check if crew member is qualified for specific aircraft type."""
        ratings = self.get_type_ratings_list()
        return aircraft_type.upper() in [r.upper() for r in ratings]


class CrewAvailability(Base):
    """Crew member availability windows."""
    __tablename__ = "crew_availability"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    crew_member_id = Column(Integer, ForeignKey("crew_members.id"), nullable=False)
    
    start_datetime = Column(DateTime, nullable=False)
    end_datetime = Column(DateTime, nullable=False)
    availability_type = Column(String(20), nullable=False)  # AVAILABLE, UNAVAILABLE, TRAINING, VACATION
    notes = Column(Text)
    
    crew_member = relationship("CrewMember", back_populates="availability")
    
    def __repr__(self):
        return f"<CrewAvailability(crew_id={self.crew_member_id}, type='{self.availability_type}')>"


class Flight(Base):
    """Flight information for crew scheduling."""
    __tablename__ = "flights"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    flight_number = Column(String(20), nullable=False)
    
    # Flight details
    origin_icao = Column(String(4), nullable=False)
    destination_icao = Column(String(4), nullable=False)
    aircraft_type = Column(String(20), nullable=False)
    
    # Schedule
    scheduled_departure = Column(DateTime, nullable=False)
    scheduled_arrival = Column(DateTime, nullable=False)
    actual_departure = Column(DateTime)
    actual_arrival = Column(DateTime)
    
    # Status
    status = Column(String(20), default='SCHEDULED')  # SCHEDULED, DEPARTED, ARRIVED, CANCELLED
    
    # Crew requirements
    pic_required = Column(Boolean, default=True)
    sic_required = Column(Boolean, default=False)
    fa_required = Column(Boolean, default=False)
    
    # Relationships
    crew_assignments = relationship("CrewAssignment", back_populates="flight")
    
    def __repr__(self):
        return f"<Flight(number='{self.flight_number}', route='{self.origin_icao}-{self.destination_icao}')>"


class CrewAssignment(Base):
    """Assignment of crew members to flights."""
    __tablename__ = "crew_assignments"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    flight_id = Column(Integer, ForeignKey("flights.id"), nullable=False)
    crew_member_id = Column(Integer, ForeignKey("crew_members.id"), nullable=False)
    
    # Assignment details
    position = Column(String(20), nullable=False)  # PIC, SIC, FA
    assigned_datetime = Column(DateTime, default=datetime.utcnow)
    status = Column(String(20), default='ASSIGNED')  # ASSIGNED, CONFIRMED, COMPLETED, CANCELLED
    
    # Duty time tracking
    duty_start = Column(DateTime)
    duty_end = Column(DateTime)
    flight_time = Column(Float)  # Hours
    
    notes = Column(Text)
    
    # Relationships
    flight = relationship("Flight", back_populates="crew_assignments")
    crew_member = relationship("CrewMember", back_populates="assignments")
    
    def __repr__(self):
        return f"<CrewAssignment(flight_id={self.flight_id}, crew_id={self.crew_member_id}, position='{self.position}')>"


class DutyPeriod(Base):
    """Track duty periods for regulatory compliance."""
    __tablename__ = "duty_periods"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    crew_member_id = Column(Integer, ForeignKey("crew_members.id"), nullable=False)
    
    # Duty period
    duty_start = Column(DateTime, nullable=False)
    duty_end = Column(DateTime)
    duty_hours = Column(Float)
    
    # Flight time within duty period
    flight_time = Column(Float, default=0.0)
    
    # Rest period after duty
    rest_start = Column(DateTime)
    rest_end = Column(DateTime)
    rest_hours = Column(Float)
    
    # Regulatory compliance
    regulation_type = Column(String(20), default='FAR_117')  # FAR_117, FAR_135, etc.
    compliant = Column(Boolean, default=True)
    compliance_notes = Column(Text)
    
    crew_member = relationship("CrewMember")
    
    def __repr__(self):
        return f"<DutyPeriod(crew_id={self.crew_member_id}, duty_hours={self.duty_hours})>"
