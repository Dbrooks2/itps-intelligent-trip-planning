"""
ML-Powered Vendor Pricing Prediction System for ITPS
Predicts vendor quotes based on historical data and market conditions.
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler, LabelEncoder
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import joblib
import logging

logger = logging.getLogger(__name__)

class VendorPricingPredictor:
    """ML model to predict vendor pricing based on historical quotes."""
    
    def __init__(self):
        self.models = {}  # One model per vendor type
        self.scalers = {}
        self.label_encoders = {}
        self.is_trained = False
        
        # Feature columns
        self.feature_columns = [
            'passenger_count', 'aircraft_size_category', 'airport_tier',
            'advance_notice_hours', 'day_of_week', 'month', 'season',
            'fuel_price_index', 'vendor_utilization', 'market_demand',
            'weather_risk_score', 'special_requirements_count'
        ]
    
    def prepare_features(self, quote_request: Dict) -> pd.DataFrame:
        """Convert quote request to ML features."""
        features = {}
        
        # Basic trip features
        features['passenger_count'] = quote_request.get('passenger_count', 0)
        features['aircraft_size_category'] = self._encode_aircraft_size(
            quote_request.get('aircraft_type', '')
        )
        features['airport_tier'] = self._encode_airport_tier(
            quote_request.get('airport', '')
        )
        
        # Timing features
        service_date = quote_request.get('service_date', datetime.utcnow())
        request_date = quote_request.get('requested_at', datetime.utcnow())
        
        features['advance_notice_hours'] = (service_date - request_date).total_seconds() / 3600
        features['day_of_week'] = service_date.weekday()
        features['month'] = service_date.month
        features['season'] = self._get_season(service_date.month)
        
        # Market features
        features['fuel_price_index'] = self._get_fuel_price_index()
        features['vendor_utilization'] = self._get_vendor_utilization(
            quote_request.get('vendor_id', ''),
            service_date
        )
        features['market_demand'] = self._get_market_demand(
            quote_request.get('airport', ''),
            service_date
        )
        
        # Risk features
        features['weather_risk_score'] = self._get_weather_risk(
            quote_request.get('airport', ''),
            service_date
        )
        features['special_requirements_count'] = len(
            quote_request.get('special_requests', [])
        )
        
        return pd.DataFrame([features])
    
    def train_models(self, historical_quotes: List[Dict]) -> Dict[str, float]:
        """Train pricing models from historical quote data."""
        logger.info(f"Training pricing models on {len(historical_quotes)} historical quotes")
        
        # Convert to DataFrame
        df = pd.DataFrame(historical_quotes)
        
        # Group by vendor type
        vendor_types = df['vendor_type'].unique()
        training_results = {}
        
        for vendor_type in vendor_types:
            logger.info(f"Training model for {vendor_type}")
            
            # Filter data for this vendor type
            vendor_df = df[df['vendor_type'] == vendor_type].copy()
            
            if len(vendor_df) < 50:  # Need minimum data
                logger.warning(f"Insufficient data for {vendor_type}: {len(vendor_df)} samples")
                continue
            
            # Prepare features and target
            X = self.prepare_features_batch(vendor_df)
            y = vendor_df['quote_amount'].values
            
            # Scale features
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            
            # Train model
            model = RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                random_state=42
            )
            model.fit(X_scaled, y)
            
            # Store model and scaler
            self.models[vendor_type] = model
            self.scalers[vendor_type] = scaler
            
            # Calculate accuracy
            train_score = model.score(X_scaled, y)
            training_results[vendor_type] = train_score
            
            logger.info(f"Model trained for {vendor_type}: R² = {train_score:.3f}")
        
        self.is_trained = True
        return training_results
    
    def predict_price(self, quote_request: Dict) -> Dict[str, float]:
        """Predict vendor quote price with confidence interval."""
        vendor_type = quote_request.get('vendor_type')
        
        if not self.is_trained or vendor_type not in self.models:
            # Fallback to rule-based pricing
            return self._fallback_pricing(quote_request)
        
        # Prepare features
        X = self.prepare_features(quote_request)
        X_scaled = self.scalers[vendor_type].transform(X)
        
        # Get prediction
        model = self.models[vendor_type]
        prediction = model.predict(X_scaled)[0]
        
        # Calculate confidence interval using tree predictions
        tree_predictions = np.array([
            tree.predict(X_scaled)[0] for tree in model.estimators_
        ])
        
        confidence_lower = np.percentile(tree_predictions, 25)
        confidence_upper = np.percentile(tree_predictions, 75)
        std_dev = np.std(tree_predictions)
        
        return {
            'predicted_price': float(prediction),
            'confidence_lower': float(confidence_lower),
            'confidence_upper': float(confidence_upper),
            'prediction_std': float(std_dev),
            'confidence_score': self._calculate_confidence_score(std_dev, prediction)
        }
    
    def _encode_aircraft_size(self, aircraft_type: str) -> int:
        """Encode aircraft type to size category."""
        size_mapping = {
            'light_jet': 1, 'midsize_jet': 2, 'super_mid': 3,
            'large_cabin': 4, 'ultra_long': 5, 'turboprop': 1
        }
        # Simple heuristic based on aircraft name
        aircraft_lower = aircraft_type.lower()
        for category, size in size_mapping.items():
            if category.replace('_', '') in aircraft_lower.replace(' ', ''):
                return size
        return 2  # Default to midsize
    
    def _encode_airport_tier(self, airport: str) -> int:
        """Encode airport to tier (1=major hub, 2=regional, 3=small)."""
        major_hubs = ['KDFW', 'KLAX', 'KJFK', 'KORD', 'KATL', 'KDEN', 'KSEA']
        if airport in major_hubs:
            return 1
        elif len(airport) == 4 and airport.startswith('K'):
            return 2
        else:
            return 3
    
    def _get_season(self, month: int) -> int:
        """Get season from month (1=winter, 2=spring, 3=summer, 4=fall)."""
        if month in [12, 1, 2]:
            return 1
        elif month in [3, 4, 5]:
            return 2
        elif month in [6, 7, 8]:
            return 3
        else:
            return 4
    
    def _get_fuel_price_index(self) -> float:
        """Get current fuel price index (normalized)."""
        # In production, this would connect to fuel price APIs
        return 1.0  # Baseline
    
    def _get_vendor_utilization(self, vendor_id: str, service_date: datetime) -> float:
        """Get vendor utilization rate for the service date."""
        # In production, query vendor booking systems
        return 0.7  # 70% utilization
    
    def _get_market_demand(self, airport: str, service_date: datetime) -> float:
        """Get market demand indicator for airport/date."""
        # In production, analyze historical booking patterns
        return 0.8  # High demand
    
    def _get_weather_risk(self, airport: str, service_date: datetime) -> float:
        """Get weather risk score for airport/date."""
        # In production, integrate with weather APIs
        return 0.2  # Low risk
    
    def _calculate_confidence_score(self, std_dev: float, prediction: float) -> float:
        """Calculate confidence score (0-1) based on prediction variance."""
        coefficient_of_variation = std_dev / prediction if prediction > 0 else 1.0
        confidence = max(0, 1 - coefficient_of_variation)
        return min(1.0, confidence)
    
    def _fallback_pricing(self, quote_request: Dict) -> Dict[str, float]:
        """Fallback to rule-based pricing when ML model unavailable."""
        base_prices = {
            'ground_handling': 850.0,
            'fuel': 2400.0,
            'catering': 450.0,
            'hangar': 300.0,
            'transport': 200.0
        }
        
        vendor_type = quote_request.get('vendor_type', 'ground_handling')
        base_price = base_prices.get(vendor_type, 500.0)
        
        # Apply passenger multiplier for catering
        if vendor_type == 'catering':
            passenger_count = quote_request.get('passenger_count', 0)
            base_price += passenger_count * 35.0
        
        return {
            'predicted_price': base_price,
            'confidence_lower': base_price * 0.9,
            'confidence_upper': base_price * 1.1,
            'prediction_std': base_price * 0.05,
            'confidence_score': 0.7  # Medium confidence for rule-based
        }
    
    def save_models(self, filepath: str):
        """Save trained models to disk."""
        model_data = {
            'models': self.models,
            'scalers': self.scalers,
            'label_encoders': self.label_encoders,
            'feature_columns': self.feature_columns,
            'is_trained': self.is_trained
        }
        joblib.dump(model_data, filepath)
        logger.info(f"Models saved to {filepath}")
    
    def load_models(self, filepath: str):
        """Load trained models from disk."""
        try:
            model_data = joblib.load(filepath)
            self.models = model_data['models']
            self.scalers = model_data['scalers']
            self.label_encoders = model_data['label_encoders']
            self.feature_columns = model_data['feature_columns']
            self.is_trained = model_data['is_trained']
            logger.info(f"Models loaded from {filepath}")
        except Exception as e:
            logger.error(f"Failed to load models: {e}")
            self.is_trained = False


# Example usage and integration
def create_sample_training_data() -> List[Dict]:
    """Create sample historical quote data for training."""
    np.random.seed(42)
    
    training_data = []
    vendor_types = ['ground_handling', 'fuel', 'catering', 'hangar', 'transport']
    airports = ['KDFW', 'KLAX', 'KJFK', 'KORD', 'KDEN']
    
    for _ in range(1000):  # Generate 1000 historical quotes
        vendor_type = np.random.choice(vendor_types)
        airport = np.random.choice(airports)
        passenger_count = np.random.randint(1, 20)
        
        # Base pricing with realistic variations
        base_prices = {
            'ground_handling': 850,
            'fuel': 2400,
            'catering': 450 + passenger_count * 35,
            'hangar': 300,
            'transport': 200
        }
        
        base_price = base_prices[vendor_type]
        
        # Add realistic price variations
        price_variation = np.random.normal(1.0, 0.15)  # ±15% variation
        final_price = base_price * price_variation
        
        # Add seasonal effects
        month = np.random.randint(1, 13)
        if month in [6, 7, 8, 12]:  # Peak seasons
            final_price *= 1.1
        
        # Add airport tier effects
        if airport in ['KJFK', 'KLAX']:  # Premium airports
            final_price *= 1.2
        
        training_data.append({
            'vendor_type': vendor_type,
            'airport': airport,
            'passenger_count': passenger_count,
            'quote_amount': max(50, final_price),  # Minimum price
            'service_date': datetime.utcnow() + timedelta(days=np.random.randint(1, 365)),
            'requested_at': datetime.utcnow() - timedelta(days=np.random.randint(1, 30))
        })
    
    return training_data


if __name__ == "__main__":
    # Example: Train and test the pricing predictor
    predictor = VendorPricingPredictor()
    
    # Generate training data
    training_data = create_sample_training_data()
    
    # Train models
    results = predictor.train_models(training_data)
    print("Training Results:", results)
    
    # Test prediction
    test_request = {
        'vendor_type': 'ground_handling',
        'airport': 'KDFW',
        'passenger_count': 8,
        'aircraft_type': 'Gulfstream G650',
        'service_date': datetime.utcnow() + timedelta(days=7),
        'requested_at': datetime.utcnow(),
        'special_requests': ['customs_support']
    }
    
    prediction = predictor.predict_price(test_request)
    print(f"Predicted price: ${prediction['predicted_price']:.2f}")
    print(f"Confidence: {prediction['confidence_score']:.2f}")
    print(f"Range: ${prediction['confidence_lower']:.2f} - ${prediction['confidence_upper']:.2f}")
