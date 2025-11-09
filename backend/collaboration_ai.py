"""
Collaboration AI: Restock prediction and peer-to-peer supply coordination
"""
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import statistics


def predict_restock_needs(db, pharmacy_id: str, drug_name: str, 
                         lookback_days: int = 30) -> Dict:
    """
    Predict if a pharmacy needs restocking based on sales patterns
    """
    try:
        # Get historical stock data (simplified - would need actual sales data)
        medicines = list(db.medicals.find({
            'pharmacy_id': pharmacy_id,
            'drug_name': {'$regex': drug_name, '$options': 'i'}
        }))
        
        if not medicines:
            return {
                'needs_restock': False,
                'confidence': 0.0,
                'reason': 'No historical data'
            }
        
        current_medicine = medicines[0]
        current_stock = current_medicine.get('stock', 0)
        
        # Simple heuristic: if stock < 10, needs restock
        if current_stock < 10:
            return {
                'needs_restock': True,
                'confidence': 0.9,
                'reason': f'Low stock: {current_stock} units',
                'urgency': 'high' if current_stock < 5 else 'medium'
            }
        
        # Check if stock is decreasing (would need time-series data)
        # For now, return based on current stock level
        if current_stock < 20:
            return {
                'needs_restock': True,
                'confidence': 0.6,
                'reason': f'Stock getting low: {current_stock} units',
                'urgency': 'medium'
            }
        
        return {
            'needs_restock': False,
            'confidence': 0.8,
            'reason': f'Stock adequate: {current_stock} units'
        }
    except Exception as e:
        return {
            'needs_restock': False,
            'confidence': 0.0,
            'reason': f'Error: {str(e)}'
        }


def find_peer_suppliers(db, drug_name: str, required_quantity: int,
                       exclude_pharmacy_id: str = None, radius_km: int = 10) -> List[Dict]:
    """
    Find nearby pharmacies that have excess stock and could supply
    """
    try:
        # Find pharmacies with the drug in stock
        medicines = list(db.medicals.find({
            'drug_name': {'$regex': drug_name, '$options': 'i'},
            'stock': {'$gte': required_quantity}
        }))
        
        if exclude_pharmacy_id:
            medicines = [m for m in medicines if m.get('pharmacy_id') != exclude_pharmacy_id]
        
        # Get pharmacy details and calculate distance
        suppliers = []
        for med in medicines:
            pharmacy = db.get_pharmacy_by_id(med.get('pharmacy_id'))
            if pharmacy:
                excess_stock = med.get('stock', 0) - required_quantity
                suppliers.append({
                    'pharmacy_id': med.get('pharmacy_id'),
                    'pharmacy_name': pharmacy.get('name'),
                    'available_stock': med.get('stock', 0),
                    'excess_stock': excess_stock,
                    'price': med.get('price', 0),
                    'lat': pharmacy.get('lat'),
                    'lon': pharmacy.get('lon'),
                    'address': pharmacy.get('address', '')
                })
        
        # Sort by excess stock (most available first)
        suppliers.sort(key=lambda x: x['excess_stock'], reverse=True)
        
        return suppliers[:5]  # Top 5 suppliers
    except Exception as e:
        return []


def suggest_restock_transfer(db, pharmacy_id: str, drug_name: str) -> Optional[Dict]:
    """
    Suggest a restock transfer from a peer pharmacy
    Returns transfer suggestion with route and cost estimate
    """
    restock_prediction = predict_restock_needs(db, pharmacy_id, drug_name)
    
    if not restock_prediction.get('needs_restock'):
        return None
    
    required_quantity = 50  # Default restock quantity
    suppliers = find_peer_suppliers(db, drug_name, required_quantity, exclude_pharmacy_id=pharmacy_id)
    
    if not suppliers:
        return {
            'suggestion': 'no_suppliers',
            'message': 'No nearby pharmacies with sufficient stock'
        }
    
    # Get requesting pharmacy location
    requesting_pharmacy = db.get_pharmacy_by_id(pharmacy_id)
    if not requesting_pharmacy:
        return None
    
    # Find closest supplier
    from .utils.helpers import haversine_distance
    
    best_supplier = None
    min_distance = float('inf')
    
    for supplier in suppliers:
        if supplier.get('lat') and supplier.get('lon'):
            distance = haversine_distance(
                requesting_pharmacy.get('lat'), requesting_pharmacy.get('lon'),
                supplier['lat'], supplier['lon']
            )
            if distance < min_distance:
                min_distance = distance
                best_supplier = supplier
    
    if best_supplier:
        return {
            'suggestion': 'transfer',
            'from_pharmacy': {
                'id': best_supplier['pharmacy_id'],
                'name': best_supplier['pharmacy_name'],
                'address': best_supplier['address']
            },
            'to_pharmacy': {
                'id': pharmacy_id,
                'name': requesting_pharmacy.get('name')
            },
            'drug_name': drug_name,
            'quantity': required_quantity,
            'estimated_cost': best_supplier['price'] * required_quantity,
            'distance_km': round(min_distance / 1000, 2),
            'urgency': restock_prediction.get('urgency', 'medium')
        }
    
    return None

