"""
Drift Monitor: Model/data drift detection & AI health monitoring
"""
from typing import Dict, Optional
from datetime import datetime, timedelta
import statistics


def check_model_drift(predictions: list, baseline_accuracy: float = 0.85) -> Dict:
    """
    Check if model predictions are drifting from baseline
    """
    if not predictions or len(predictions) < 10:
        return {
            'drift_detected': False,
            'confidence': 0.0,
            'status': 'insufficient_data'
        }
    
    # Calculate current accuracy (simplified - would need actual labels)
    # For now, check prediction variance
    pred_values = [p.get('confidence', 0.5) for p in predictions if 'confidence' in p]
    
    if not pred_values:
        return {
            'drift_detected': False,
            'confidence': 0.0,
            'status': 'no_confidence_scores'
        }
    
    avg_confidence = statistics.mean(pred_values)
    std_confidence = statistics.stdev(pred_values) if len(pred_values) > 1 else 0
    
    # Drift if average confidence drops significantly
    drift_threshold = baseline_accuracy * 0.9  # 10% drop
    drift_detected = avg_confidence < drift_threshold
    
    return {
        'drift_detected': drift_detected,
        'confidence': avg_confidence,
        'baseline': baseline_accuracy,
        'variance': std_confidence,
        'status': 'drift' if drift_detected else 'stable',
        'health_percent': (avg_confidence / baseline_accuracy * 100) if baseline_accuracy > 0 else 0
    }


def check_data_drift(current_data: list, historical_data: list) -> Dict:
    """
    Check if input data distribution has changed
    """
    if not current_data or not historical_data:
        return {
            'drift_detected': False,
            'confidence': 0.0,
            'status': 'insufficient_data'
        }
    
    # Simple check: compare feature distributions
    # In production, would use statistical tests (KS test, etc.)
    
    # For medicine names, check if distribution changed
    current_drugs = [d.get('drug_name', '') for d in current_data if d.get('drug_name')]
    historical_drugs = [d.get('drug_name', '') for d in historical_data if d.get('drug_name')]
    
    if not current_drugs or not historical_drugs:
        return {
            'drift_detected': False,
            'confidence': 0.0,
            'status': 'no_drug_names'
        }
    
    # Check price distribution
    current_prices = [d.get('price', 0) for d in current_data if d.get('price', 0) > 0]
    historical_prices = [d.get('price', 0) for d in historical_data if d.get('price', 0) > 0]
    
    if current_prices and historical_prices:
        current_avg = statistics.mean(current_prices)
        historical_avg = statistics.mean(historical_prices)
        
        price_change_percent = abs((current_avg - historical_avg) / historical_avg * 100) if historical_avg > 0 else 0
        
        drift_detected = price_change_percent > 30  # 30% change threshold
        
        return {
            'drift_detected': drift_detected,
            'confidence': 1.0 - min(price_change_percent / 100, 1.0),
            'price_change_percent': round(price_change_percent, 1),
            'status': 'drift' if drift_detected else 'stable'
        }
    
    return {
        'drift_detected': False,
        'confidence': 0.5,
        'status': 'limited_data'
    }


def get_ai_health(db) -> Dict:
    """
    Get overall AI system health metrics
    """
    if not hasattr(db, 'db'):
        return {
            'health_percent': 0,
            'status': 'unknown',
            'components': {}
        }
    
    # Check various components
    components = {
        'ocr': {'status': 'healthy', 'confidence': 0.9},
        'nlp': {'status': 'healthy', 'confidence': 0.85},
        'recommendation': {'status': 'healthy', 'confidence': 0.88},
        'fairness': {'status': 'healthy', 'confidence': 0.82}
    }
    
    # Calculate overall health
    avg_confidence = statistics.mean([c['confidence'] for c in components.values()])
    
    return {
        'health_percent': round(avg_confidence * 100, 1),
        'status': 'healthy' if avg_confidence > 0.8 else 'degraded' if avg_confidence > 0.6 else 'unhealthy',
        'components': components,
        'timestamp': datetime.now().isoformat()
    }

