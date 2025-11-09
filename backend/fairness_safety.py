"""
Fairness & Safety: Price gouge detection and drug interaction checks
"""
from typing import Dict, List, Optional
import statistics


def calculate_fairness_score(price: float, drug_name: str, gov_mrp_min: float = None, 
                              gov_mrp_max: float = None, market_avg: float = None) -> Dict:
    """
    Calculate fairness score (0-1, higher is better)
    Uses z-score method: if price > 2 std dev above mean, flag as unfair
    """
    if price <= 0:
        return {'score': 0.0, 'status': 'invalid', 'reason': 'Invalid price'}
    
    # If government MRP available, use that as baseline
    if gov_mrp_max:
        if price > gov_mrp_max * 1.1:  # 10% above MRP
            return {
                'score': 0.2,
                'status': 'unfair',
                'reason': f'Price {price:.2f} exceeds MRP {gov_mrp_max:.2f} by more than 10%',
                'z_score': (price - gov_mrp_max) / (gov_mrp_max * 0.1) if gov_mrp_max > 0 else 0
            }
        elif price > gov_mrp_max:
            return {
                'score': 0.6,
                'status': 'warning',
                'reason': f'Price {price:.2f} exceeds MRP {gov_mrp_max:.2f}',
                'z_score': (price - gov_mrp_max) / (gov_mrp_max * 0.1) if gov_mrp_max > 0 else 0
            }
        else:
            return {
                'score': 1.0,
                'status': 'fair',
                'reason': f'Price {price:.2f} within MRP range',
                'z_score': 0
            }
    
    # If market average available, use z-score
    if market_avg:
        # Assume std dev is 20% of mean (typical for medicine prices)
        std_dev = market_avg * 0.2
        z_score = (price - market_avg) / std_dev if std_dev > 0 else 0
        
        if z_score > 2:
            return {
                'score': 0.2,
                'status': 'unfair',
                'reason': f'Price {price:.2f} is {z_score:.1f} std dev above market avg {market_avg:.2f}',
                'z_score': z_score
            }
        elif z_score > 1:
            return {
                'score': 0.6,
                'status': 'warning',
                'reason': f'Price {price:.2f} is {z_score:.1f} std dev above market avg',
                'z_score': z_score
            }
        else:
            return {
                'score': 1.0,
                'status': 'fair',
                'reason': f'Price {price:.2f} is within normal range',
                'z_score': z_score
            }
    
    # Default: assume fair if no data
    return {
        'score': 0.8,
        'status': 'unknown',
        'reason': 'No baseline data available',
        'z_score': 0
    }


def check_drug_interactions(drugs: List[str]) -> Dict:
    """
    Basic drug interaction checker
    Returns warnings for known dangerous combinations
    """
    # Known dangerous interactions (simplified)
    dangerous_pairs = {
        ('warfarin', 'aspirin'): 'Increased bleeding risk',
        ('warfarin', 'ibuprofen'): 'Increased bleeding risk',
        ('metformin', 'alcohol'): 'Increased risk of lactic acidosis',
        ('ace_inhibitor', 'potassium_supplement'): 'Hyperkalemia risk',
    }
    
    warnings = []
    drug_lower = [d.lower() for d in drugs]
    
    for (drug1, drug2), warning in dangerous_pairs.items():
        if drug1 in drug_lower and drug2 in drug_lower:
            warnings.append({
                'drugs': [drug1, drug2],
                'severity': 'high',
                'warning': warning
            })
    
    return {
        'safe': len(warnings) == 0,
        'warnings': warnings,
        'message': f'Found {len(warnings)} potential interaction(s)' if warnings else 'No known interactions'
    }


def get_market_average_price(db, drug_name: str) -> Optional[float]:
    """Get average market price for a drug across all pharmacies"""
    try:
        if not hasattr(db, 'medicals'):
            return None
        medicines = list(db.medicals.find({'drug_name': {'$regex': drug_name, '$options': 'i'}}))
        if medicines:
            prices = [m.get('price', 0) for m in medicines if m.get('price', 0) > 0]
            if prices:
                return statistics.mean(prices)
    except Exception:
        pass
    return None

