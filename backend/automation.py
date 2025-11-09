"""
Automation: UiPath hooks for PDF generation
Generates reports for stock, fairness, forecast
"""
from typing import Dict, Optional
from datetime import datetime, timedelta
from pathlib import Path
import json

# Reports directory
REPORTS_DIR = Path(__file__).parent.parent / 'reports'
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def generate_stock_report(db, pharmacy_id: str = None) -> Dict:
    """
    Generate stock report (would trigger UiPath in production)
    For now, creates JSON report
    """
    if not hasattr(db, 'get_all_medicines'):
        medicines = []
    else:
        medicines = db.get_all_medicines() if not pharmacy_id else db.get_pharmacy_medicines(pharmacy_id)
    
    # Filter low stock items
    low_stock = [m for m in medicines if m.get('stock', 0) < 10]
    
    report = {
        'type': 'stock_report',
        'generated_at': datetime.now().isoformat(),
        'pharmacy_id': pharmacy_id,
        'total_medicines': len(medicines),
        'low_stock_count': len(low_stock),
        'low_stock_items': low_stock[:20],  # Top 20
        'summary': {
            'total_value': sum(m.get('price', 0) * m.get('stock', 0) for m in medicines),
            'out_of_stock': len([m for m in medicines if m.get('stock', 0) == 0])
        }
    }
    
    # Save to file
    report_file = REPORTS_DIR / f'stock_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    return {
        'success': True,
        'report_path': str(report_file),
        'report': report
    }


def generate_fairness_report(db) -> Dict:
    """
    Generate fairness report showing price variance
    """
    if not hasattr(db, 'get_all_medicines'):
        return {'success': False, 'error': 'Invalid DB instance'}
    
    medicines = db.get_all_medicines()
    
    # Group by drug name
    drug_groups = {}
    for med in medicines:
        drug_name = med.get('drug_name', '')
        if drug_name:
            if drug_name not in drug_groups:
                drug_groups[drug_name] = []
            drug_groups[drug_name].append(med)
    
    # Calculate fairness for each drug
    fairness_data = []
    for drug_name, meds in drug_groups.items():
        prices = [m.get('price', 0) for m in meds if m.get('price', 0) > 0]
        if prices:
            avg_price = sum(prices) / len(prices)
            min_price = min(prices)
            max_price = max(prices)
            variance = max_price - min_price
            variance_percent = (variance / avg_price * 100) if avg_price > 0 else 0
            
            fairness_data.append({
                'drug_name': drug_name,
                'pharmacy_count': len(meds),
                'avg_price': round(avg_price, 2),
                'min_price': round(min_price, 2),
                'max_price': round(max_price, 2),
                'variance': round(variance, 2),
                'variance_percent': round(variance_percent, 1),
                'fairness_status': 'fair' if variance_percent < 20 else 'warning' if variance_percent < 50 else 'unfair'
            })
    
    # Sort by variance (highest first)
    fairness_data.sort(key=lambda x: x['variance_percent'], reverse=True)
    
    report = {
        'type': 'fairness_report',
        'generated_at': datetime.now().isoformat(),
        'total_drugs': len(fairness_data),
        'unfair_drugs': len([d for d in fairness_data if d['fairness_status'] == 'unfair']),
        'drugs': fairness_data[:50]  # Top 50
    }
    
    # Save to file
    report_file = REPORTS_DIR / f'fairness_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    return {
        'success': True,
        'report_path': str(report_file),
        'report': report
    }


def generate_forecast_report(db, drug_name: str = None) -> Dict:
    """
    Generate forecast report for price trends
    """
    from .forecast import forecast_price
    
    if not hasattr(db, 'get_all_medicines'):
        return {'success': False, 'error': 'Invalid DB instance'}
    
    # Get historical data (simplified - would need actual time-series data)
    medicines = db.get_all_medicines()
    
    if drug_name:
        medicines = [m for m in medicines if drug_name.lower() in m.get('drug_name', '').lower()]
    
    # Group by drug
    drug_groups = {}
    for med in medicines:
        drug = med.get('drug_name', '')
        if drug:
            if drug not in drug_groups:
                drug_groups[drug] = []
            drug_groups[drug].append(med)
    
    forecasts = []
    for drug, meds in list(drug_groups.items())[:20]:  # Top 20 drugs
        # Create mock historical data
        historical = [
            {'date': (datetime.now() - timedelta(days=i)).isoformat(),
             'price': meds[0].get('price', 0)}
            for i in range(7, 0, -1)
        ]
        
        forecast_result = forecast_price(drug, 'all', historical, days=7)
        forecasts.append({
            'drug_name': drug,
            'current_price': meds[0].get('price', 0),
            'forecast': forecast_result
        })
    
    report = {
        'type': 'forecast_report',
        'generated_at': datetime.now().isoformat(),
        'drugs_forecasted': len(forecasts),
        'forecasts': forecasts
    }
    
    # Save to file
    report_file = REPORTS_DIR / f'forecast_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    return {
        'success': True,
        'report_path': str(report_file),
        'report': report
    }


def trigger_uipath_workflow(workflow_name: str, report_path: str) -> Dict:
    """
    Trigger UiPath workflow (placeholder - would call UiPath API in production)
    """
    # In production, this would:
    # 1. Call UiPath Orchestrator API
    # 2. Pass report_path as parameter
    # 3. Wait for workflow completion
    
    return {
        'success': True,
        'workflow': workflow_name,
        'report_path': report_path,
        'status': 'triggered',
        'message': 'UiPath workflow triggered (simulated)'
    }

