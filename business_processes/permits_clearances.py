"""
Permits & Clearances Automation System for ITPS.
Rules engine for required permits by country pair, lead-time tracking, and SLA management.
"""
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json
import yaml
import asyncio

from architecture.event_system import Event, EventType, EventHandler, EventPriority


class PermitType(Enum):
    """Types of aviation permits and clearances."""
    OVERFLIGHT = "overflight"
    LANDING = "landing"
    DIPLOMATIC = "diplomatic"
    CUSTOMS = "customs"
    IMMIGRATION = "immigration"
    QUARANTINE = "quarantine"
    SLOT_COORDINATION = "slot_coordination"
    NOISE_ABATEMENT = "noise_abatement"
    SECURITY = "security"
    FUEL_RELEASE = "fuel_release"


class PermitStatus(Enum):
    """Permit processing status."""
    NOT_REQUIRED = "not_required"
    REQUIRED = "required"
    SUBMITTED = "submitted"
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    EXPIRED = "expired"
    SLA_BREACH_WARNING = "sla_breach_warning"
    SLA_BREACHED = "sla_breached"


class UrgencyLevel(Enum):
    """Urgency levels for permit processing."""
    ROUTINE = "routine"
    EXPEDITED = "expedited"
    URGENT = "urgent"
    EMERGENCY = "emergency"


@dataclass
class PermitRequirement:
    """Permit requirement definition."""
    permit_type: PermitType
    country_code: str
    authority_name: str
    
    # Requirements
    required_for_overflight: bool = False
    required_for_landing: bool = False
    required_documents: List[str] = field(default_factory=list)
    
    # Lead times (in hours)
    minimum_lead_time_hours: int = 24
    recommended_lead_time_hours: int = 72
    expedited_lead_time_hours: int = 12
    
    # Processing information
    typical_processing_time_hours: int = 48
    cost_usd: Optional[float] = None
    validity_days: int = 30
    
    # Authority contact
    contact_email: str = ""
    contact_phone: str = ""
    submission_method: str = "email"  # email, online_portal, fax
    
    # SLA and tracking
    sla_hours: int = 72
    auto_reminder_hours: int = 24
    
    # Special conditions
    restricted_aircraft_types: List[str] = field(default_factory=list)
    restricted_cargo_types: List[str] = field(default_factory=list)
    seasonal_restrictions: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PermitApplication:
    """Individual permit application."""
    application_id: str
    trip_id: str
    permit_type: PermitType
    country_code: str
    
    # Flight details
    aircraft_registration: str
    aircraft_type: str
    
    # Timing
    planned_entry_time: datetime
    
    flight_number: str = ""
    
    # Route information
    entry_point: str = ""
    exit_point: str = ""
    alternate_airports: List[str] = field(default_factory=list)
    planned_exit_time: Optional[datetime] = None
    
    # Application status
    status: PermitStatus = PermitStatus.REQUIRED
    urgency_level: UrgencyLevel = UrgencyLevel.ROUTINE
    
    # Submission tracking
    submitted_at: Optional[datetime] = None
    reference_number: str = ""
    authority_contact: str = ""
    
    # Documents
    required_documents: List[str] = field(default_factory=list)
    submitted_documents: List[str] = field(default_factory=list)
    missing_documents: List[str] = field(default_factory=list)
    
    # SLA tracking
    sla_due_date: Optional[datetime] = None
    reminder_sent_at: Optional[datetime] = None
    reminder_count: int = 0
    
    # Resolution
    approved_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    denial_reason: str = ""
    
    # Notes and history
    notes: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class CountryPairRule:
    """Rules for country pair routing."""
    origin_country: str
    destination_country: str
    transit_countries: List[str] = field(default_factory=list)
    
    # Required permits
    required_permits: List[PermitType] = field(default_factory=list)
    
    # Special requirements
    diplomatic_clearance_required: bool = False
    prior_permission_required: bool = False
    restricted_airspace: bool = False
    
    # Lead time requirements
    minimum_notice_hours: int = 72
    recommended_notice_hours: int = 168  # 1 week
    
    # Documentation
    required_crew_documents: List[str] = field(default_factory=list)
    required_aircraft_documents: List[str] = field(default_factory=list)
    
    # Restrictions
    prohibited_aircraft_types: List[str] = field(default_factory=list)
    prohibited_cargo: List[str] = field(default_factory=list)
    
    # Seasonal or time-based restrictions
    time_restrictions: Dict[str, Any] = field(default_factory=dict)


class PermitsClearancesEngine:
    """Main permits and clearances automation engine."""
    
    def __init__(self):
        self.permit_requirements = self._load_permit_requirements()
        self.country_pair_rules = self._load_country_pair_rules()
        self.applications: Dict[str, PermitApplication] = {}
        
        # Configuration
        self.default_reminder_hours = 24
        self.sla_warning_hours = 12
        self.auto_submit_enabled = False  # Safety: require manual review
        
        # Metrics
        self.permits_processed = 0
        self.sla_breaches = 0
        self.average_processing_time = 0.0
    
    async def handle_trip_event(self, event: Event) -> List[Event]:
        """Handle trip events and manage permit requirements."""
        if event.event_type == EventType.TRIP_CREATED:
            return await self._analyze_permit_requirements(event)
        elif event.event_type == EventType.TRIP_UPDATED:
            return await self._update_permit_requirements(event)
        elif event.event_type == EventType.PERMITS_SLA_CHECK:
            return await self._check_permit_slas(event)
        
        return []
    
    async def _analyze_permit_requirements(self, event: Event) -> List[Event]:
        """Analyze trip and determine required permits."""
        trip_data = event.payload
        trip_id = event.trip_id
        
        print(f"📋 Analyzing permit requirements for {trip_id}")
        
        # Extract route information
        legs = trip_data.get('legs', [])
        if not legs:
            return []
        
        # Determine countries involved
        countries_visited = set()
        transit_countries = set()
        
        for leg in legs:
            origin_country = self._get_country_from_icao(leg.get('origin', ''))
            dest_country = self._get_country_from_icao(leg.get('destination', ''))
            
            countries_visited.add(origin_country)
            countries_visited.add(dest_country)
            
            # Check for transit countries (simplified)
            route_countries = self._get_transit_countries(leg.get('origin', ''), leg.get('destination', ''))
            transit_countries.update(route_countries)
        
        # Remove home country (USA) from requirements
        countries_visited.discard('US')
        transit_countries.discard('US')
        
        # Generate permit applications
        applications = []
        
        for country in countries_visited.union(transit_countries):
            country_permits = await self._get_required_permits_for_country(
                country=country,
                is_landing=country in countries_visited,
                is_transit=country in transit_countries,
                trip_data=trip_data
            )
            
            for permit_req in country_permits:
                application = await self._create_permit_application(
                    trip_id=trip_id,
                    permit_requirement=permit_req,
                    trip_data=trip_data,
                    legs=legs
                )
                applications.append(application)
        
        # Create permit analysis event
        permits_event = Event(
            event_type=EventType.AUDIT_LOG,
            source_service="permits-clearances",
            trip_id=trip_id,
            priority=EventPriority.NORMAL,
            payload={
                'permits_analysis_completed': True,
                'countries_visited': list(countries_visited),
                'transit_countries': list(transit_countries),
                'applications_created': len(applications),
                'permits_required': [app.permit_type.value for app in applications],
                'earliest_sla_due': min([app.sla_due_date for app in applications if app.sla_due_date], default=None),
                'urgent_permits': len([app for app in applications if app.urgency_level == UrgencyLevel.URGENT])
            },
            correlation_id=event.correlation_id,
            causation_id=event.event_id
        )
        
        print(f"   🌍 Countries: {', '.join(countries_visited)}")
        print(f"   ✈️  Transit: {', '.join(transit_countries)}")
        print(f"   📋 Applications: {len(applications)}")
        
        for app in applications:
            print(f"      • {app.permit_type.value} ({app.country_code}) - Due: {app.sla_due_date}")
        
        return [permits_event]
    
    async def _get_required_permits_for_country(
        self,
        country: str,
        is_landing: bool,
        is_transit: bool,
        trip_data: Dict[str, Any]
    ) -> List[PermitRequirement]:
        """Get required permits for a specific country."""
        
        required_permits = []
        
        # Get country-specific requirements
        country_requirements = [
            req for req in self.permit_requirements.values()
            if req.country_code == country
        ]
        
        for req in country_requirements:
            # Check if permit is required based on operation type
            if is_landing and req.required_for_landing:
                required_permits.append(req)
            elif is_transit and req.required_for_overflight:
                required_permits.append(req)
        
        # Special handling for high-risk countries
        high_risk_countries = ['CN', 'RU', 'IR', 'KP', 'SY']
        if country in high_risk_countries:
            # Add diplomatic clearance requirement
            diplomatic_req = PermitRequirement(
                permit_type=PermitType.DIPLOMATIC,
                country_code=country,
                authority_name=f"{country} Ministry of Foreign Affairs",
                required_for_landing=is_landing,
                required_for_overflight=is_transit,
                minimum_lead_time_hours=168,  # 1 week
                recommended_lead_time_hours=336,  # 2 weeks
                sla_hours=240,  # 10 days
                required_documents=['diplomatic_note', 'crew_list', 'passenger_manifest']
            )
            required_permits.append(diplomatic_req)
        
        return required_permits
    
    async def _create_permit_application(
        self,
        trip_id: str,
        permit_requirement: PermitRequirement,
        trip_data: Dict[str, Any],
        legs: List[Dict[str, Any]]
    ) -> PermitApplication:
        """Create permit application from requirement."""
        
        # Find relevant leg for this country
        relevant_leg = None
        for leg in legs:
            leg_countries = [
                self._get_country_from_icao(leg.get('origin', '')),
                self._get_country_from_icao(leg.get('destination', ''))
            ]
            if permit_requirement.country_code in leg_countries:
                relevant_leg = leg
                break
        
        if not relevant_leg:
            relevant_leg = legs[0]  # Fallback to first leg
        
        # Calculate entry time
        entry_time = datetime.fromisoformat(relevant_leg['scheduled_departure'].replace('Z', '+00:00'))
        
        # Determine urgency based on lead time
        time_until_flight = (entry_time - datetime.utcnow()).total_seconds() / 3600
        
        if time_until_flight < permit_requirement.minimum_lead_time_hours:
            urgency = UrgencyLevel.URGENT
        elif time_until_flight < permit_requirement.recommended_lead_time_hours:
            urgency = UrgencyLevel.EXPEDITED
        else:
            urgency = UrgencyLevel.ROUTINE
        
        # Create application
        application_id = f"PERMIT_{trip_id}_{permit_requirement.permit_type.value.upper()}_{permit_requirement.country_code}"
        
        application = PermitApplication(
            application_id=application_id,
            trip_id=trip_id,
            permit_type=permit_requirement.permit_type,
            country_code=permit_requirement.country_code,
            aircraft_registration=trip_data.get('aircraft_registration', 'N123AB'),
            aircraft_type=trip_data.get('aircraft_type', 'Citation CJ3'),
            planned_entry_time=entry_time,
            urgency_level=urgency,
            required_documents=permit_requirement.required_documents.copy(),
            sla_due_date=entry_time - timedelta(hours=permit_requirement.minimum_lead_time_hours),
            authority_contact=permit_requirement.contact_email
        )
        
        # Store application
        self.applications[application_id] = application
        
        return application
    
    async def submit_permit_application(self, application_id: str, documents: List[str] = None) -> bool:
        """Submit permit application to authority."""
        if application_id not in self.applications:
            return False
        
        application = self.applications[application_id]
        
        # Check if all required documents are provided
        if documents:
            application.submitted_documents = documents
            application.missing_documents = [
                doc for doc in application.required_documents 
                if doc not in documents
            ]
        
        if application.missing_documents:
            print(f"❌ Cannot submit {application_id} - missing documents:")
            for doc in application.missing_documents:
                print(f"   • {doc}")
            return False
        
        # Simulate submission
        application.status = PermitStatus.SUBMITTED
        application.submitted_at = datetime.utcnow()
        application.reference_number = f"REF_{application.country_code}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        # Add submission note
        application.notes.append({
            'timestamp': datetime.utcnow().isoformat(),
            'type': 'submission',
            'message': f'Application submitted to {application.authority_contact}',
            'reference': application.reference_number
        })
        
        self.permits_processed += 1
        
        print(f"📨 Submitted permit application: {application_id}")
        print(f"   Reference: {application.reference_number}")
        print(f"   Authority: {application.authority_contact}")
        print(f"   Documents: {', '.join(application.submitted_documents)}")
        
        # Simulate processing time
        import asyncio
        asyncio.create_task(self._simulate_permit_processing(application))
        
        return True
    
    async def _simulate_permit_processing(self, application: PermitApplication) -> None:
        """Simulate permit authority processing."""
        # Simulate processing delay (shortened for demo)
        processing_time = 0.1  # 0.1 seconds instead of hours
        await asyncio.sleep(processing_time)
        
        # Simulate approval (90% success rate)
        import random
        if random.random() < 0.9:
            application.status = PermitStatus.APPROVED
            application.approved_at = datetime.utcnow()
            application.expires_at = datetime.utcnow() + timedelta(days=30)
            
            application.notes.append({
                'timestamp': datetime.utcnow().isoformat(),
                'type': 'approval',
                'message': 'Permit approved by authority',
                'expires_at': application.expires_at.isoformat()
            })
            
            print(f"✅ Permit approved: {application.application_id}")
            print(f"   Expires: {application.expires_at.strftime('%Y-%m-%d')}")
        else:
            application.status = PermitStatus.DENIED
            application.denial_reason = "Incomplete documentation - missing crew medical certificates"
            
            application.notes.append({
                'timestamp': datetime.utcnow().isoformat(),
                'type': 'denial',
                'message': application.denial_reason
            })
            
            print(f"❌ Permit denied: {application.application_id}")
            print(f"   Reason: {application.denial_reason}")
    
    async def check_sla_status(self) -> List[str]:
        """Check SLA status for all active applications."""
        current_time = datetime.utcnow()
        sla_warnings = []
        
        for app_id, application in self.applications.items():
            if application.status in [PermitStatus.REQUIRED, PermitStatus.SUBMITTED, PermitStatus.PENDING]:
                if application.sla_due_date and current_time > application.sla_due_date:
                    # SLA breached
                    if application.status != PermitStatus.SLA_BREACHED:
                        application.status = PermitStatus.SLA_BREACHED
                        self.sla_breaches += 1
                        sla_warnings.append(f"SLA BREACHED: {app_id}")
                        
                elif application.sla_due_date:
                    time_to_sla = (application.sla_due_date - current_time).total_seconds() / 3600
                    
                    if time_to_sla <= self.sla_warning_hours:
                        # SLA warning
                        if application.status != PermitStatus.SLA_BREACH_WARNING:
                            application.status = PermitStatus.SLA_BREACH_WARNING
                            sla_warnings.append(f"SLA WARNING: {app_id} (Due in {time_to_sla:.1f}h)")
        
        if sla_warnings:
            print(f"⚠️  SLA Status Updates:")
            for warning in sla_warnings:
                print(f"   {warning}")
        
        return sla_warnings
    
    async def send_reminder(self, application_id: str) -> bool:
        """Send reminder to authority for pending application."""
        if application_id not in self.applications:
            return False
        
        application = self.applications[application_id]
        
        if application.status not in [PermitStatus.SUBMITTED, PermitStatus.PENDING]:
            return False
        
        # Update reminder tracking
        application.reminder_sent_at = datetime.utcnow()
        application.reminder_count += 1
        
        application.notes.append({
            'timestamp': datetime.utcnow().isoformat(),
            'type': 'reminder',
            'message': f'Reminder #{application.reminder_count} sent to authority',
            'contact': application.authority_contact
        })
        
        print(f"📢 Sent reminder #{application.reminder_count} for {application_id}")
        print(f"   To: {application.authority_contact}")
        print(f"   Reference: {application.reference_number}")
        
        return True
    
    def _get_country_from_icao(self, icao_code: str) -> str:
        """Get country code from ICAO airport code."""
        # Simplified mapping based on ICAO prefixes
        country_mapping = {
            'K': 'US',  # United States
            'C': 'CA',  # Canada
            'EG': 'GB', # United Kingdom
            'ED': 'DE', # Germany
            'LF': 'FR', # France
            'LI': 'IT', # Italy
            'LE': 'ES', # Spain
            'EH': 'NL', # Netherlands
            'EB': 'BE', # Belgium
            'EK': 'DK', # Denmark
            'ES': 'SE', # Sweden
            'EN': 'NO', # Norway
            'EF': 'FI', # Finland
            'ZB': 'CN', # China
            'RJ': 'JP', # Japan
            'RK': 'KR', # South Korea
            'VT': 'IN', # India
            'VH': 'AU', # Australia
            'NZ': 'NZ', # New Zealand
            'SB': 'BR', # Brazil
            'SA': 'AR', # Argentina
            'SC': 'CL', # Chile
            'HE': 'EG', # Egypt
            'HT': 'TZ', # Tanzania
            'FA': 'ZA', # South Africa
            'UR': 'RU', # Russia
            'OI': 'IR', # Iran
            'ZK': 'KP'  # North Korea
        }
        
        if not icao_code or len(icao_code) < 2:
            return 'US'  # Default
        
        # Try 2-letter prefix first
        prefix_2 = icao_code[:2]
        if prefix_2 in country_mapping:
            return country_mapping[prefix_2]
        
        # Try 1-letter prefix
        prefix_1 = icao_code[:1]
        if prefix_1 in country_mapping:
            return country_mapping[prefix_1]
        
        return 'US'  # Default to US
    
    def _get_transit_countries(self, origin_icao: str, dest_icao: str) -> List[str]:
        """Get transit countries for route (simplified)."""
        # Simplified logic - in reality would use great circle route analysis
        origin_country = self._get_country_from_icao(origin_icao)
        dest_country = self._get_country_from_icao(dest_icao)
        
        # Common transit routes (simplified)
        transit_routes = {
            ('US', 'CN'): ['RU'],  # Often via Russian airspace
            ('US', 'IN'): ['GB', 'DE'],  # Via Europe
            ('US', 'AU'): [],  # Direct over Pacific
            ('US', 'JP'): [],  # Direct over Pacific
            ('US', 'BR'): [],  # Direct or via Caribbean
            ('US', 'ZA'): ['GB', 'DE'],  # Via Europe
        }
        
        route_key = (origin_country, dest_country)
        return transit_routes.get(route_key, [])
    
    def _load_permit_requirements(self) -> Dict[str, PermitRequirement]:
        """Load permit requirements database."""
        requirements = {}
        
        # China - Complex requirements
        requirements['CN_OVERFLIGHT'] = PermitRequirement(
            permit_type=PermitType.OVERFLIGHT,
            country_code='CN',
            authority_name='Civil Aviation Administration of China (CAAC)',
            required_for_overflight=True,
            required_for_landing=False,
            minimum_lead_time_hours=168,  # 7 days
            recommended_lead_time_hours=336,  # 14 days
            sla_hours=240,  # 10 days
            cost_usd=500.0,
            contact_email='permits@caac.gov.cn',
            required_documents=['flight_plan', 'aircraft_registration', 'insurance_certificate']
        )
        
        requirements['CN_LANDING'] = PermitRequirement(
            permit_type=PermitType.LANDING,
            country_code='CN',
            authority_name='Civil Aviation Administration of China (CAAC)',
            required_for_landing=True,
            minimum_lead_time_hours=240,  # 10 days
            recommended_lead_time_hours=480,  # 20 days
            sla_hours=360,  # 15 days
            cost_usd=1200.0,
            contact_email='permits@caac.gov.cn',
            required_documents=['flight_plan', 'aircraft_registration', 'insurance_certificate', 'crew_list', 'passenger_manifest']
        )
        
        # Russia - Overflight permits
        requirements['RU_OVERFLIGHT'] = PermitRequirement(
            permit_type=PermitType.OVERFLIGHT,
            country_code='RU',
            authority_name='Federal Air Transport Agency (Rosaviatsia)',
            required_for_overflight=True,
            minimum_lead_time_hours=120,  # 5 days
            recommended_lead_time_hours=240,  # 10 days
            sla_hours=168,  # 7 days
            cost_usd=300.0,
            contact_email='permits@favt.gov.ru',
            required_documents=['flight_plan', 'aircraft_registration', 'insurance_certificate']
        )
        
        # European Union - Slot coordination
        requirements['GB_SLOTS'] = PermitRequirement(
            permit_type=PermitType.SLOT_COORDINATION,
            country_code='GB',
            authority_name='Airport Coordination Limited (ACL)',
            required_for_landing=True,
            minimum_lead_time_hours=48,
            recommended_lead_time_hours=168,
            sla_hours=72,
            cost_usd=150.0,
            contact_email='slots@acl-uk.org',
            required_documents=['flight_plan', 'slot_request_form']
        )
        
        # India - Multiple permits required
        requirements['IN_OVERFLIGHT'] = PermitRequirement(
            permit_type=PermitType.OVERFLIGHT,
            country_code='IN',
            authority_name='Directorate General of Civil Aviation (DGCA)',
            required_for_overflight=True,
            minimum_lead_time_hours=72,
            recommended_lead_time_hours=168,
            sla_hours=120,
            cost_usd=200.0,
            contact_email='permits@dgca.nic.in',
            required_documents=['flight_plan', 'aircraft_registration']
        )
        
        requirements['IN_LANDING'] = PermitRequirement(
            permit_type=PermitType.LANDING,
            country_code='IN',
            authority_name='Directorate General of Civil Aviation (DGCA)',
            required_for_landing=True,
            minimum_lead_time_hours=168,  # 7 days
            recommended_lead_time_hours=336,  # 14 days
            sla_hours=240,  # 10 days
            cost_usd=800.0,
            contact_email='permits@dgca.nic.in',
            required_documents=['flight_plan', 'aircraft_registration', 'insurance_certificate', 'crew_list', 'passenger_manifest']
        )
        
        return requirements
    
    def _load_country_pair_rules(self) -> Dict[str, CountryPairRule]:
        """Load country pair routing rules."""
        rules = {}
        
        # US to China
        rules['US_CN'] = CountryPairRule(
            origin_country='US',
            destination_country='CN',
            transit_countries=['RU'],
            required_permits=[PermitType.OVERFLIGHT, PermitType.LANDING, PermitType.DIPLOMATIC],
            diplomatic_clearance_required=True,
            minimum_notice_hours=240,  # 10 days
            recommended_notice_hours=480,  # 20 days
            required_crew_documents=['passport', 'visa', 'medical_certificate'],
            required_aircraft_documents=['registration', 'airworthiness', 'insurance', 'radio_license']
        )
        
        # US to India
        rules['US_IN'] = CountryPairRule(
            origin_country='US',
            destination_country='IN',
            transit_countries=['GB', 'DE'],
            required_permits=[PermitType.OVERFLIGHT, PermitType.LANDING],
            minimum_notice_hours=168,  # 7 days
            recommended_notice_hours=336,  # 14 days
            required_crew_documents=['passport', 'visa'],
            required_aircraft_documents=['registration', 'airworthiness', 'insurance']
        )
        
        return rules
    
    def get_permits_metrics(self) -> Dict[str, Any]:
        """Get permits system metrics."""
        total_applications = len(self.applications)
        approved_permits = len([app for app in self.applications.values() if app.status == PermitStatus.APPROVED])
        pending_permits = len([app for app in self.applications.values() if app.status in [PermitStatus.REQUIRED, PermitStatus.SUBMITTED, PermitStatus.PENDING]])
        sla_warnings = len([app for app in self.applications.values() if app.status == PermitStatus.SLA_BREACH_WARNING])
        
        return {
            'total_applications': total_applications,
            'approved_permits': approved_permits,
            'pending_permits': pending_permits,
            'sla_breaches': self.sla_breaches,
            'sla_warnings': sla_warnings,
            'permits_processed': self.permits_processed,
            'average_processing_time_hours': self.average_processing_time,
            'countries_supported': len(set(req.country_code for req in self.permit_requirements.values()))
        }


def create_sample_permit_scenarios() -> List[Dict[str, Any]]:
    """Create sample permit scenarios."""
    return [
        {
            'scenario': 'us_to_china_complex',
            'description': 'US to China requiring multiple permits and diplomatic clearance',
            'route': ['KDFW', 'ZBAA'],  # Dallas to Beijing
            'expected_permits': ['overflight_ru', 'landing_cn', 'diplomatic_cn'],
            'lead_time_required': '20 days',
            'complexity': 'high'
        },
        {
            'scenario': 'us_to_europe_routine',
            'description': 'US to Europe with standard slot coordination',
            'route': ['KJFK', 'EGLL'],  # JFK to Heathrow
            'expected_permits': ['slot_coordination_gb'],
            'lead_time_required': '7 days',
            'complexity': 'low'
        },
        {
            'scenario': 'sla_breach_warning',
            'description': 'Permit application approaching SLA deadline',
            'permit_type': 'landing_permit',
            'time_to_deadline': '12 hours',
            'action_required': 'send_reminder'
        },
        {
            'scenario': 'urgent_permit_request',
            'description': 'Last-minute trip requiring expedited processing',
            'urgency_level': 'urgent',
            'time_to_departure': '24 hours',
            'additional_cost': '$500 expedite fee'
        }
    ]
