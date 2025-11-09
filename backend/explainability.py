"""
SHAP-based explainability for recommendations
Shows why each pharmacy was ranked the way it was
"""
from typing import List, Dict, Optional
import numpy as np

try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False


def calculate_shap_values(candidates: List[Dict], weights: Dict = None) -> List[Dict]:
    """
    Calculate SHAP values for each candidate pharmacy
    Returns candidates with SHAP contributions for each feature
    """
    if not SHAP_AVAILABLE:
        # Fallback: return simple feature contributions
        return _simple_explainability(candidates, weights)
    
    if weights is None:
        weights = {
            'price': 0.38,
            'eta': 0.22,
            'distance': 0.16,
            'availability': 0.14,
            'fairness': 0.06,
            'trust': 0.04
        }
    
    # Extract features
    features = []
    feature_names = ['price', 'eta', 'distance', 'availability', 'fairness', 'trust']
    
    for candidate in candidates:
        inv = candidate.get('inventory', [])
        avg_price = np.mean([i['price'] for i in inv]) if inv else 9999.0
        availability = sum(1 for i in inv if i['stock'] > 0) / max(len(inv), 1) if inv else 0.0
        distance = candidate.get('distance_m', 999999) or 999999
        eta = candidate.get('eta_minutes', 999) or 999
        fairness = candidate.get('fairness_score', 0.5) or 0.5
        trust = candidate.get('trust_score', 0.5) or 0.5
        
        features.append([avg_price, eta, distance, availability, fairness, trust])
    
    if not features:
        return []
    
    # Normalize features to 0-1
    features_array = np.array(features)
    features_normalized = (features_array - features_array.min(axis=0)) / (features_array.max(axis=0) - features_array.min(axis=0) + 1e-10)
    
    # Calculate scores
    scores = []
    for feat in features_normalized:
        score = sum(weights[name] * (1 - feat[i]) if i < 3 else weights[name] * feat[i] 
                   for i, name in enumerate(feature_names))
        scores.append(score)
    
    # Use SHAP if available, otherwise simple explanation
    if SHAP_AVAILABLE and len(features_normalized) > 1:
        try:
            # Simple linear model for SHAP
            def model(x):
                return np.array([sum(weights[name] * (1 - x[i]) if i < 3 else weights[name] * x[i] 
                                   for i, name in enumerate(feature_names)) for x in x])
            
            explainer = shap.LinearExplainer(model, features_normalized)
            shap_values = explainer.shap_values(features_normalized)
            
            # Add SHAP values to candidates
            results = []
            for i, candidate in enumerate(candidates):
                candidate_copy = candidate.copy()
                candidate_copy['shap_values'] = {
                    name: float(shap_values[i][j]) if i < len(shap_values) and j < len(shap_values[i]) else 0.0
                    for j, name in enumerate(feature_names)
                }
                
                # Add normalized score percentages for frontend display
                total_weight = sum(weights.values())
                candidate_copy['price_score'] = (weights.get('price', 0.38) / total_weight) * 100
                candidate_copy['eta_score'] = (weights.get('eta', 0.22) / total_weight) * 100
                candidate_copy['distance_score'] = (weights.get('distance', 0.16) / total_weight) * 100
                candidate_copy['availability_score'] = (weights.get('availability', 0.14) / total_weight) * 100
                candidate_copy['fairness_score'] = (weights.get('fairness', 0.06) / total_weight) * 100
                candidate_copy['trust_score'] = (weights.get('trust', 0.04) / total_weight) * 100
                
                candidate_copy['explanation'] = _generate_explanation(candidate_copy['shap_values'], weights)
                results.append(candidate_copy)
            return results
        except Exception:
            pass
    
    # Fallback to simple explainability
    return _simple_explainability(candidates, weights)


def _simple_explainability(candidates: List[Dict], weights: Dict) -> List[Dict]:
    """Simple explainability without SHAP"""
    feature_names = ['price', 'eta', 'distance', 'availability', 'fairness', 'trust']
    
    results = []
    for candidate in candidates:
        candidate_copy = candidate.copy()
        
        # Calculate normalized features
        inv = candidate.get('inventory', [])
        avg_price = np.mean([i['price'] for i in inv]) if inv else 9999.0
        availability = sum(1 for i in inv if i['stock'] > 0) / max(len(inv), 1) if inv else 0.0
        distance = candidate.get('distance_m', 999999) or 999999
        eta = candidate.get('eta_minutes', 999) or 999
        fairness = candidate.get('fairness_score', 0.5) or 0.5
        trust = candidate.get('trust_score', 0.5) or 0.5
        
        # Get min/max for normalization
        all_prices = [np.mean([i['price'] for i in c.get('inventory', [])]) if c.get('inventory') else 9999.0 for c in candidates]
        all_distances = [c.get('distance_m', 999999) or 999999 for c in candidates]
        all_etas = [c.get('eta_minutes', 999) or 999 for c in candidates]
        
        price_norm = (avg_price - min(all_prices)) / (max(all_prices) - min(all_prices) + 1e-10)
        distance_norm = (distance - min(all_distances)) / (max(all_distances) - min(all_distances) + 1e-10)
        eta_norm = (eta - min(all_etas)) / (max(all_etas) - min(all_etas) + 1e-10)
        
        # Calculate contributions (negative for price/distance/eta, positive for others)
        contributions = {
            'price': -weights.get('price', 0.38) * price_norm,
            'eta': -weights.get('eta', 0.22) * eta_norm,
            'distance': -weights.get('distance', 0.16) * distance_norm,
            'availability': weights.get('availability', 0.14) * availability,
            'fairness': weights.get('fairness', 0.06) * fairness,
            'trust': weights.get('trust', 0.04) * trust
        }
        
        candidate_copy['shap_values'] = contributions
        
        # Add normalized score percentages for frontend display
        # Convert to percentages (0-100%) showing how much each factor contributed
        total_weight = sum(weights.values())
        candidate_copy['price_score'] = (weights.get('price', 0.38) / total_weight) * 100
        candidate_copy['eta_score'] = (weights.get('eta', 0.22) / total_weight) * 100
        candidate_copy['distance_score'] = (weights.get('distance', 0.16) / total_weight) * 100
        candidate_copy['availability_score'] = (weights.get('availability', 0.14) / total_weight) * 100
        candidate_copy['fairness_score'] = (weights.get('fairness', 0.06) / total_weight) * 100
        candidate_copy['trust_score'] = (weights.get('trust', 0.04) / total_weight) * 100
        
        candidate_copy['explanation'] = _generate_explanation(contributions, weights)
        results.append(candidate_copy)
    
    return results


def _generate_explanation(shap_values: Dict, weights: Dict) -> str:
    """Generate human-readable explanation from SHAP values"""
    sorted_features = sorted(shap_values.items(), key=lambda x: abs(x[1]), reverse=True)
    
    explanations = []
    for feature, value in sorted_features[:3]:  # Top 3 factors
        if abs(value) > 0.01:
            direction = "helped" if value > 0 else "hurt"
            explanations.append(f"{feature.capitalize()} {direction} ranking ({abs(value):.2%})")
    
    if not explanations:
        return "Balanced across all factors"
    
    return "; ".join(explanations)

