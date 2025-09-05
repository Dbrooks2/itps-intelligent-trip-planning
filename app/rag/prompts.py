"""
RAG Prompt templates for Q&A and advisory generation.
"""
from typing import Dict, Any, List


def get_qa_template() -> str:
    """Get Q&A prompt template."""
    return """
SYSTEM: You are an aviation operations assistant for ITPS. Answer ONLY with facts found in <context>. If context is insufficient, answer "insufficient context". Always include citations (doc_id and, if present, page numbers). Never invent permits or policies.

USER QUESTION:
{question}

CONTEXT:
{context_chunks}

FORMAT (JSON):
{{"answer": "...", "citations": [{{"doc_id":"...", "title":"...", "page_from":1,"page_to":1}}], "confidence": 0.0}}
"""


def get_advisory_template() -> str:
    """Get advisory prompt template."""
    return """
SYSTEM: You are generating an operational advisory for ITPS flight operations. Use ONLY the provided weather and NOTAM information. Format as a professional aviation advisory with bullet points for key information.

AIRPORT: {icao}
ETA: {eta_utc}
WINDOW: ±{window_minutes} minutes

WEATHER DATA:
{weather_context}

NOTAM DATA:
{notam_context}

FORMAT:
OPERATIONAL ADVISORY - {icao}
ETA: {eta_formatted}

• Winds: [wind information]
• Visibility: [visibility conditions]  
• Ceiling: [ceiling information]
• Weather: [significant weather]
• NOTAMs: [critical notices]
• Risk Level: [LOW/MODERATE/HIGH]

Sources: [list citations]
"""


def get_validator_explanation_template() -> str:
    """Get template for explaining validation failures."""
    return """
SYSTEM: Explain this flight validation issue in clear, non-alarming language. Provide specific fix recommendations.

VALIDATION ISSUE:
Rule: {rule_code}
Severity: {severity}
Flight: {origin} → {destination}
Aircraft: {aircraft_type}

ISSUE DETAILS:
{issue_description}

CONTEXT:
{context_data}

FORMAT:
**Issue:** [Brief explanation]
**Impact:** [What this means for the flight]
**Recommended Action:** [Specific steps to resolve]
**Alternatives:** [If applicable]

Keep tone professional but not alarming. Focus on solutions.
"""


def get_vendor_email_template() -> str:
    """Get template for vendor RFQ emails."""
    return """
Subject: Service Request - {aircraft_type} at {airport} on {date}

Dear {vendor_name},

We are requesting a quote for the following services:

**Flight Details:**
- Aircraft: {aircraft_type} ({registration})
- Date: {service_date}
- Airport: {airport}
- Passengers: {passenger_count}
- Estimated Arrival: {eta}
- Estimated Departure: {etd}

**Services Requested:**
{services_list}

**Special Requirements:**
{special_requirements}

Please provide your quote including all fees and taxes. We would appreciate a response within 4 hours.

Thank you for your prompt attention to this request.

Best regards,
ITPS Operations Team
Phone: +1-555-123-ITPS
Email: ops@itps.com
"""


def get_permits_summary_template() -> str:
    """Get template for permit requirements summary."""
    return """
PERMIT REQUIREMENTS SUMMARY

Route: {origin_country} → {destination_country}
Operation Type: {operation_type}
Aircraft: {aircraft_type}

**Required Permits:**
{permits_list}

**Required Documents:**
{documents_list}

**Lead Times:**
- Minimum: {min_lead_time} days
- Recommended: {recommended_lead_time} days

**Authorities:**
{authorities_list}

**Next Steps:**
1. Prepare required documents
2. Submit applications by {submit_by_date}
3. Track approval status
4. Confirm receipt of permits

**Important Notes:**
{special_notes}

This summary is based on current regulations. Verify requirements with authorities before submission.
"""


def format_qa_prompt(question: str, context_chunks: List[Dict[str, Any]]) -> str:
    """Format Q&A prompt with context."""
    
    context_text = "\n\n".join([
        f"Source {i+1}: {chunk['content']}"
        for i, chunk in enumerate(context_chunks)
    ])
    
    template = get_qa_template()
    return template.format(
        question=question,
        context_chunks=context_text
    )


def format_advisory_prompt(
    icao: str,
    eta_utc: str,
    window_minutes: int,
    weather_context: str,
    notam_context: str
) -> str:
    """Format advisory prompt."""
    
    template = get_advisory_template()
    return template.format(
        icao=icao,
        eta_utc=eta_utc,
        window_minutes=window_minutes,
        weather_context=weather_context,
        notam_context=notam_context,
        eta_formatted=eta_utc  # Would format properly in production
    )
