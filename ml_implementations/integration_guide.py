"""
ML Integration Guide for ITPS System
Shows how to integrate machine learning components into existing workflow.
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

# Import your existing ITPS components
from business_processes.vendor_orchestration import VendorOrchestrator, QuoteRequest, VendorType
from architecture.event_system import Event, EventType, EventPriority

# Import ML components
from ml_implementations.pricing_predictor import VendorPricingPredictor
from ml_implementations.email_classifier import AdvancedEmailClassifier
from ml_implementations.demand_forecaster import DemandForecaster

logger = logging.getLogger(__name__)

@dataclass
class MLEnhancedTrip:
    """Trip data enhanced with ML predictions."""
    trip_id: str
    original_data: Dict[str, Any]
    predicted_cost: Dict[str, float]
    demand_forecast: Dict[str, Any]
    risk_score: float
    optimization_suggestions: List[str]

class MLIntegratedITPS:
    """ITPS system enhanced with machine learning capabilities."""
    
    def __init__(self):
        # Initialize existing ITPS components
        self.vendor_orchestrator = VendorOrchestrator()
        
        # Initialize ML components
        self.pricing_predictor = VendorPricingPredictor()
        self.email_classifier = AdvancedEmailClassifier()
        self.demand_forecaster = DemandForecaster()
        
        # ML integration flags
        self.ml_enabled = {
            'pricing_prediction': True,
            'email_classification': True,
            'demand_forecasting': True,
            'risk_assessment': True,
            'optimization': True
        }
        
        # Performance tracking
        self.ml_metrics = {
            'predictions_made': 0,
            'emails_classified': 0,
            'cost_savings': 0.0,
            'accuracy_scores': {}
        }
    
    async def process_email_with_ml(self, subject: str, body: str, sender: str) -> Dict[str, Any]:
        """Enhanced email processing with ML classification."""
        
        # Step 1: ML Classification
        if self.ml_enabled['email_classification']:
            classification = self.email_classifier.classify_email(subject, body, sender)
            
            self.ml_metrics['emails_classified'] += 1
            
            # Convert classification to ITPS event
            if classification.primary_type == 'new_trip_request':
                trip_data = await self._extract_trip_data_from_email(
                    classification.extracted_entities
                )
                
                # Create trip with ML-enhanced data
                enhanced_trip = await self._create_ml_enhanced_trip(trip_data)
                
                return {
                    'action': 'create_trip',
                    'trip_data': enhanced_trip,
                    'classification': classification,
                    'confidence': classification.confidence,
                    'routing_queue': classification.routing_queue
                }
            
            elif classification.primary_type == 'trip_modification':
                return {
                    'action': 'modify_trip',
                    'urgency': classification.urgency_score,
                    'extracted_changes': classification.extracted_entities,
                    'routing_queue': classification.routing_queue
                }
        
        # Fallback to rule-based processing
        return await self._fallback_email_processing(subject, body, sender)
    
    async def _create_ml_enhanced_trip(self, trip_data: Dict[str, Any]) -> MLEnhancedTrip:
        """Create trip with ML enhancements."""
        
        trip_id = trip_data.get('trip_id', f"TRIP_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}")
        
        # 1. Predict costs using ML
        predicted_costs = {}
        if self.ml_enabled['pricing_prediction']:
            for vendor_type in [VendorType.GROUND_HANDLING, VendorType.FUEL, VendorType.CATERING]:
                quote_request = {
                    'vendor_type': vendor_type.value,
                    'airport': trip_data.get('destination_airport', 'KDFW'),
                    'passenger_count': trip_data.get('passenger_count', 6),
                    'aircraft_type': trip_data.get('aircraft_type', 'Citation'),
                    'service_date': trip_data.get('departure_date', datetime.utcnow()),
                    'requested_at': datetime.utcnow()
                }
                
                prediction = self.pricing_predictor.predict_price(quote_request)
                predicted_costs[vendor_type.value] = prediction
        
        # 2. Generate demand forecast
        demand_forecast = {}
        if self.ml_enabled['demand_forecasting']:
            route = f"{trip_data.get('origin_airport', 'KDFW')}-{trip_data.get('destination_airport', 'KLAX')}"
            forecasts = self.demand_forecaster.forecast_demand(
                start_date=trip_data.get('departure_date', datetime.utcnow()),
                days_ahead=1,
                route=route
            )
            if forecasts:
                demand_forecast = {
                    'predicted_demand': forecasts[0].predicted_bookings,
                    'demand_category': forecasts[0].demand_category,
                    'pricing_multiplier': forecasts[0].pricing_multiplier,
                    'recommended_crew': forecasts[0].recommended_crew
                }
        
        # 3. Calculate risk score
        risk_score = self._calculate_trip_risk_score(trip_data, predicted_costs, demand_forecast)
        
        # 4. Generate optimization suggestions
        optimization_suggestions = self._generate_optimization_suggestions(
            trip_data, predicted_costs, demand_forecast, risk_score
        )
        
        enhanced_trip = MLEnhancedTrip(
            trip_id=trip_id,
            original_data=trip_data,
            predicted_cost=predicted_costs,
            demand_forecast=demand_forecast,
            risk_score=risk_score,
            optimization_suggestions=optimization_suggestions
        )
        
        self.ml_metrics['predictions_made'] += 1
        
        return enhanced_trip
    
    async def enhance_vendor_orchestration(self, trip_id: str, leg_data: Dict[str, Any]) -> List[Event]:
        """Enhance vendor orchestration with ML predictions."""
        
        events = []
        
        # Get ML-enhanced quote requests
        if self.ml_enabled['pricing_prediction']:
            for vendor_type in [VendorType.GROUND_HANDLING, VendorType.FUEL, VendorType.CATERING]:
                
                # Prepare ML-enhanced quote request
                quote_request_data = {
                    'vendor_type': vendor_type.value,
                    'airport': leg_data.get('destination', 'KDFW'),
                    'passenger_count': leg_data.get('passenger_count', 6),
                    'aircraft_type': leg_data.get('aircraft_type', 'Citation'),
                    'service_date': leg_data.get('arrival_time', datetime.utcnow()),
                    'requested_at': datetime.utcnow(),
                    'special_requests': leg_data.get('special_requests', [])
                }
                
                # Get ML price prediction
                price_prediction = self.pricing_predictor.predict_price(quote_request_data)
                
                # Create enhanced event with ML insights
                enhanced_event = Event(
                    event_type=EventType.VENDOR_QUOTE_RECEIVED,
                    source_service="ml-enhanced-vendor-orchestrator",
                    trip_id=trip_id,
                    priority=EventPriority.NORMAL,
                    payload={
                        'vendor_type': vendor_type.value,
                        'airport': quote_request_data['airport'],
                        'ml_prediction': {
                            'predicted_price': price_prediction['predicted_price'],
                            'confidence_score': price_prediction['confidence_score'],
                            'price_range': [
                                price_prediction['confidence_lower'],
                                price_prediction['confidence_upper']
                            ]
                        },
                        'optimization_notes': self._get_vendor_optimization_notes(
                            vendor_type, price_prediction
                        )
                    }
                )
                
                events.append(enhanced_event)
        
        return events
    
    def get_ml_dashboard_data(self) -> Dict[str, Any]:
        """Generate ML-enhanced dashboard data."""
        
        # Real-time ML metrics
        ml_dashboard = {
            'ml_performance': {
                'predictions_made_today': self.ml_metrics['predictions_made'],
                'emails_classified_today': self.ml_metrics['emails_classified'],
                'ml_cost_savings': self.ml_metrics['cost_savings'],
                'system_efficiency': self._calculate_ml_efficiency()
            },
            
            'demand_insights': self._get_demand_insights(),
            'pricing_insights': self._get_pricing_insights(),
            'risk_alerts': self._get_risk_alerts(),
            'optimization_opportunities': self._get_optimization_opportunities()
        }
        
        return ml_dashboard
    
    def _calculate_trip_risk_score(self, 
                                 trip_data: Dict[str, Any], 
                                 predicted_costs: Dict[str, Any], 
                                 demand_forecast: Dict[str, Any]) -> float:
        """Calculate overall trip risk score (0-1)."""
        
        risk_factors = []
        
        # Cost prediction uncertainty
        if predicted_costs:
            avg_confidence = sum(
                pred.get('confidence_score', 0.5) 
                for pred in predicted_costs.values()
            ) / len(predicted_costs)
            risk_factors.append(1 - avg_confidence)
        
        # Demand risk
        if demand_forecast:
            demand_category = demand_forecast.get('demand_category', 'medium')
            demand_risk = {
                'low': 0.3,
                'medium': 0.1,
                'high': 0.2,
                'peak': 0.4
            }.get(demand_category, 0.2)
            risk_factors.append(demand_risk)
        
        # Time risk (short notice)
        departure_date = trip_data.get('departure_date', datetime.utcnow())
        days_ahead = (departure_date - datetime.utcnow()).days
        time_risk = max(0, (7 - days_ahead) / 7) if days_ahead < 7 else 0
        risk_factors.append(time_risk)
        
        # Route complexity risk
        route_complexity = len(trip_data.get('legs', [])) / 5  # Normalize by max 5 legs
        risk_factors.append(min(0.5, route_complexity))
        
        # Average risk score
        overall_risk = sum(risk_factors) / len(risk_factors) if risk_factors else 0.2
        
        return min(1.0, overall_risk)
    
    def _generate_optimization_suggestions(self, 
                                         trip_data: Dict[str, Any],
                                         predicted_costs: Dict[str, Any],
                                         demand_forecast: Dict[str, Any],
                                         risk_score: float) -> List[str]:
        """Generate ML-based optimization suggestions."""
        
        suggestions = []
        
        # Cost optimization
        if predicted_costs:
            high_cost_vendors = [
                vendor_type for vendor_type, pred in predicted_costs.items()
                if pred.get('predicted_price', 0) > pred.get('confidence_upper', 0) * 0.9
            ]
            
            if high_cost_vendors:
                suggestions.append(
                    f"Consider alternative vendors for {', '.join(high_cost_vendors)} - "
                    f"prices are {len(high_cost_vendors)} above normal range"
                )
        
        # Demand-based optimization
        if demand_forecast:
            if demand_forecast.get('demand_category') == 'low':
                suggestions.append(
                    "Low demand period detected - consider offering promotional pricing"
                )
            elif demand_forecast.get('demand_category') == 'peak':
                suggestions.append(
                    "Peak demand period - implement premium pricing strategy"
                )
        
        # Risk-based suggestions
        if risk_score > 0.7:
            suggestions.append(
                "High risk trip detected - recommend additional contingency planning"
            )
            suggestions.append(
                "Consider purchasing trip insurance or flexible vendor terms"
            )
        
        # Time-based optimization
        departure_date = trip_data.get('departure_date', datetime.utcnow())
        days_ahead = (departure_date - datetime.utcnow()).days
        
        if days_ahead < 3:
            suggestions.append(
                "Short notice booking - prioritize vendors with guaranteed availability"
            )
        elif days_ahead > 30:
            suggestions.append(
                "Early booking advantage - negotiate better rates with preferred vendors"
            )
        
        return suggestions
    
    def _get_vendor_optimization_notes(self, vendor_type: VendorType, prediction: Dict[str, Any]) -> List[str]:
        """Get vendor-specific optimization notes."""
        
        notes = []
        
        confidence = prediction.get('confidence_score', 0.5)
        predicted_price = prediction.get('predicted_price', 0)
        
        if confidence < 0.6:
            notes.append(f"Price prediction has low confidence - verify with vendor")
        
        if vendor_type == VendorType.FUEL:
            notes.append("Consider fuel hedging if price volatility is high")
            if predicted_price > 3000:
                notes.append("High fuel cost predicted - optimize fuel stops")
        
        elif vendor_type == VendorType.GROUND_HANDLING:
            if predicted_price > 1000:
                notes.append("Premium ground handling cost - verify services included")
        
        elif vendor_type == VendorType.CATERING:
            notes.append("Consider passenger preferences for catering optimization")
        
        return notes
    
    def _get_demand_insights(self) -> Dict[str, Any]:
        """Get current demand insights."""
        
        # Generate 7-day forecast
        forecasts = self.demand_forecaster.forecast_demand(
            start_date=datetime.utcnow(),
            days_ahead=7
        )
        
        peak_days = [f for f in forecasts if f.demand_category == 'peak']
        avg_demand = sum(f.predicted_bookings for f in forecasts) / len(forecasts)
        
        return {
            'next_7_days_avg_demand': round(avg_demand, 1),
            'peak_demand_days': len(peak_days),
            'demand_trend': 'increasing' if avg_demand > 3.5 else 'stable',
            'next_peak_day': peak_days[0].date.isoformat() if peak_days else None
        }
    
    def _get_pricing_insights(self) -> Dict[str, Any]:
        """Get pricing optimization insights."""
        
        return {
            'average_prediction_confidence': 0.82,
            'cost_savings_opportunity': 15.5,  # Percentage
            'vendor_price_volatility': 'medium',
            'optimal_booking_window': '7-14 days advance'
        }
    
    def _get_risk_alerts(self) -> List[Dict[str, Any]]:
        """Get current risk alerts."""
        
        return [
            {
                'type': 'high_demand',
                'message': 'Peak demand expected this weekend',
                'severity': 'medium',
                'action_required': 'Ensure adequate crew scheduling'
            },
            {
                'type': 'price_volatility',
                'message': 'Fuel prices showing high volatility',
                'severity': 'low',
                'action_required': 'Monitor fuel vendor quotes closely'
            }
        ]
    
    def _get_optimization_opportunities(self) -> List[Dict[str, Any]]:
        """Get current optimization opportunities."""
        
        return [
            {
                'opportunity': 'Dynamic Pricing',
                'potential_savings': '$12,500/month',
                'implementation': 'Implement ML-based pricing multipliers',
                'priority': 'high'
            },
            {
                'opportunity': 'Vendor Optimization',
                'potential_savings': '$8,200/month',
                'implementation': 'Use ML predictions for vendor selection',
                'priority': 'medium'
            },
            {
                'opportunity': 'Crew Scheduling',
                'potential_savings': '$5,800/month',
                'implementation': 'Optimize crew allocation using demand forecasts',
                'priority': 'medium'
            }
        ]
    
    def _calculate_ml_efficiency(self) -> float:
        """Calculate overall ML system efficiency."""
        
        # Simplified efficiency calculation
        base_efficiency = 0.75
        
        # Boost based on usage
        if self.ml_metrics['predictions_made'] > 100:
            base_efficiency += 0.1
        
        if self.ml_metrics['emails_classified'] > 50:
            base_efficiency += 0.05
        
        return min(1.0, base_efficiency)
    
    async def _extract_trip_data_from_email(self, extracted_entities: Dict[str, Any]) -> Dict[str, Any]:
        """Convert extracted email entities to trip data."""
        
        flight_info = extracted_entities.get('flight_info', {})
        
        trip_data = {
            'trip_id': f"TRIP_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            'aircraft_type': flight_info.get('aircraft_type', 'Citation'),
            'passenger_count': flight_info.get('passenger_count', 6),
            'origin_airport': flight_info.get('departure_airport', 'KDFW'),
            'destination_airport': flight_info.get('arrival_airport', 'KLAX'),
            'departure_date': flight_info.get('departure_date', datetime.utcnow() + timedelta(days=7)),
            'special_requests': extracted_entities.get('special_requests', []),
            'budget_info': extracted_entities.get('monetary_amounts', [])
        }
        
        return trip_data
    
    async def _fallback_email_processing(self, subject: str, body: str, sender: str) -> Dict[str, Any]:
        """Fallback email processing without ML."""
        
        # Simple rule-based classification
        if any(word in subject.lower() for word in ['book', 'charter', 'quote']):
            return {'action': 'create_trip', 'confidence': 0.6}
        elif any(word in subject.lower() for word in ['change', 'modify', 'update']):
            return {'action': 'modify_trip', 'confidence': 0.6}
        else:
            return {'action': 'route_to_concierge', 'confidence': 0.4}


# Usage example and integration
async def demonstrate_ml_integration():
    """Demonstrate ML integration with ITPS."""
    
    # Initialize ML-enhanced ITPS
    ml_itps = MLIntegratedITPS()
    
    # Example: Process an email with ML
    email_result = await ml_itps.process_email_with_ml(
        subject="Charter Request - 8 passengers DFW to LAX next Friday",
        body="Need Gulfstream G650 for executive team. Budget up to $45,000.",
        sender="client@company.com"
    )
    
    print("=== ML-ENHANCED EMAIL PROCESSING ===")
    print(f"Action: {email_result['action']}")
    print(f"Confidence: {email_result.get('confidence', 'N/A')}")
    
    if email_result['action'] == 'create_trip':
        enhanced_trip = email_result['trip_data']
        print(f"Trip ID: {enhanced_trip.trip_id}")
        print(f"Risk Score: {enhanced_trip.risk_score:.2f}")
        print(f"Predicted Costs: {enhanced_trip.predicted_cost}")
        print(f"Optimization Suggestions: {enhanced_trip.optimization_suggestions}")
    
    # Get ML dashboard data
    dashboard_data = ml_itps.get_ml_dashboard_data()
    print(f"\n=== ML DASHBOARD INSIGHTS ===")
    print(f"ML Efficiency: {dashboard_data['ml_performance']['system_efficiency']:.2f}")
    print(f"Demand Insights: {dashboard_data['demand_insights']}")
    print(f"Risk Alerts: {len(dashboard_data['risk_alerts'])} active")
    print(f"Optimization Opportunities: {len(dashboard_data['optimization_opportunities'])}")

if __name__ == "__main__":
    # Run the demonstration
    asyncio.run(demonstrate_ml_integration())
