"""
Impact Meter: Live social impact quantification
Tracks ₹ saved, ETA reduction, generic adoption, CO₂ saved
"""
from typing import Dict, Optional
from datetime import datetime, date


def update_impact(db, event_type: str, event_data: Dict):
    """
    Update impact metrics based on events
    Event types: substitute_selected, price_verified, eta_upgraded, pharmacy_selected
    """
    today = date.today()
    
    # Get or create today's impact record
    impact_collection = db.db.impact_daily
    today_record = impact_collection.find_one({'date': today.isoformat()})
    
    if not today_record:
        today_record = {
            'date': today.isoformat(),
            'rupees_saved': 0.0,
            'eta_reduction_minutes': 0.0,
            'generic_choices': 0,
            'total_choices': 0,
            'carbon_saved_g': 0.0,
            'updated_at': datetime.now()
        }
        impact_collection.insert_one(today_record)
        today_record = impact_collection.find_one({'date': today.isoformat()})
    
    updates = {}
    
    if event_type == 'substitute_selected':
        # User chose a generic substitute
        savings = event_data.get('savings', 0)
        updates['$inc'] = {
            'rupees_saved': savings,
            'generic_choices': 1,
            'total_choices': 1
        }
    
    elif event_type == 'pharmacy_selected':
        # User selected a pharmacy (could be cheaper/faster)
        baseline_price = event_data.get('baseline_price', 0)
        chosen_price = event_data.get('chosen_price', 0)
        savings = max(0, baseline_price - chosen_price)
        
        baseline_eta = event_data.get('baseline_eta_minutes', 0)
        chosen_eta = event_data.get('chosen_eta_minutes', 0)
        eta_reduction = max(0, baseline_eta - chosen_eta)
        
        updates['$inc'] = {
            'rupees_saved': savings,
            'eta_reduction_minutes': eta_reduction,
            'total_choices': 1
        }
        
        # Calculate CO₂ saved (if distance reduced)
        km_saved = event_data.get('km_saved', 0)
        if km_saved > 0:
            # 120g CO₂ per km for two-wheeler (configurable)
            co2_saved = km_saved * 120
            updates['$inc']['carbon_saved_g'] = co2_saved
    
    elif event_type == 'eta_upgraded':
        # ETA was upgraded from local to route-based
        eta_reduction = event_data.get('eta_reduction_minutes', 0)
        updates['$inc'] = {
            'eta_reduction_minutes': eta_reduction
        }
    
    if updates:
        updates['$set'] = {'updated_at': datetime.now()}
        impact_collection.update_one(
            {'date': today.isoformat()},
            updates
        )


def get_today_impact(db) -> Dict:
    """Get today's impact metrics"""
    today = date.today()
    impact_collection = db.db.impact_daily
    
    record = impact_collection.find_one({'date': today.isoformat()})
    
    if not record:
        return {
            'date': today.isoformat(),
            'rupees_saved': 0.0,
            'eta_reduction_minutes': 0.0,
            'generic_choices': 0,
            'total_choices': 0,
            'generic_adoption_percent': 0.0,
            'carbon_saved_kg': 0.0
        }
    
    generic_adoption = (record.get('generic_choices', 0) / record.get('total_choices', 1)) * 100 if record.get('total_choices', 0) > 0 else 0.0
    
    return {
        'date': record.get('date'),
        'rupees_saved': round(record.get('rupees_saved', 0.0), 2),
        'eta_reduction_minutes': round(record.get('eta_reduction_minutes', 0.0), 1),
        'generic_choices': record.get('generic_choices', 0),
        'total_choices': record.get('total_choices', 0),
        'generic_adoption_percent': round(generic_adoption, 1),
        'carbon_saved_kg': round(record.get('carbon_saved_g', 0.0) / 1000, 2)
    }


def get_impact_timeseries(db, metric: str, window_days: int = 7) -> Dict:
    """
    Get time series data for a specific metric
    Metrics: rupees_saved, eta_reduction, generic_adoption, carbon_saved
    """
    from datetime import timedelta
    
    impact_collection = db.db.impact_daily
    end_date = date.today()
    start_date = end_date - timedelta(days=window_days - 1)
    
    records = list(impact_collection.find({
        'date': {
            '$gte': start_date.isoformat(),
            '$lte': end_date.isoformat()
        }
    }).sort('date', 1))
    
    data_points = []
    for record in records:
        if metric == 'rupees_saved':
            value = record.get('rupees_saved', 0)
        elif metric == 'eta_reduction':
            value = record.get('eta_reduction_minutes', 0)
        elif metric == 'generic_adoption':
            total = record.get('total_choices', 1)
            generic = record.get('generic_choices', 0)
            value = (generic / total * 100) if total > 0 else 0
        elif metric == 'carbon_saved':
            value = record.get('carbon_saved_g', 0) / 1000  # Convert to kg
        else:
            value = 0
        
        data_points.append({
            'date': record.get('date'),
            'value': round(value, 2)
        })
    
    return {
        'metric': metric,
        'window_days': window_days,
        'data': data_points
    }

