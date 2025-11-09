"""
Government API Gateway: Jan Aushadhi/CDSCO MRP verification
Uses CSV cache for offline operation
"""
from typing import Dict, Optional, List
import os
import csv
from pathlib import Path

# Cache file path
CACHE_FILE = Path(__file__).parent.parent / 'data' / 'gov_mrp_cache.csv'


def load_mrp_cache() -> Dict[str, Dict]:
    """Load MRP cache from CSV file"""
    cache = {}
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    drug_name = row.get('drug_name', '').lower()
                    if drug_name:
                        cache[drug_name] = {
                            'mrp_min': float(row.get('mrp_min', 0)),
                            'mrp_max': float(row.get('mrp_max', 0)),
                            'verified': row.get('verified', 'false').lower() == 'true',
                            'source': row.get('source', 'jan_aushadhi')
                        }
        except Exception as e:
            print(f"Error loading MRP cache: {e}")
    return cache


def verify_price(drug_name: str) -> Dict:
    """
    Verify price against government MRP
    Returns MRP range and verification status
    """
    cache = load_mrp_cache()
    drug_lower = drug_name.lower()
    
    # Try exact match first
    if drug_lower in cache:
        return cache[drug_lower]
    
    # Try partial match
    for cached_drug, mrp_data in cache.items():
        if cached_drug in drug_lower or drug_lower in cached_drug:
            return mrp_data
    
    # Not found in cache
    return {
        'mrp_min': None,
        'mrp_max': None,
        'verified': False,
        'source': 'not_found',
        'message': 'Drug not found in government database'
    }


def check_price_against_mrp(price: float, drug_name: str) -> Dict:
    """
    Check if a price is within government MRP range
    """
    mrp_data = verify_price(drug_name)
    
    if not mrp_data.get('verified'):
        return {
            'within_mrp': None,
            'status': 'unknown',
            'message': 'MRP data not available'
        }
    
    mrp_max = mrp_data.get('mrp_max')
    if mrp_max is None:
        return {
            'within_mrp': None,
            'status': 'unknown',
            'message': 'MRP max not available'
        }
    
    if price <= mrp_max:
        return {
            'within_mrp': True,
            'status': 'verified',
            'message': f'Price {price:.2f} is within MRP {mrp_max:.2f}',
            'mrp_max': mrp_max
        }
    else:
        excess = price - mrp_max
        excess_percent = (excess / mrp_max) * 100
        return {
            'within_mrp': False,
            'status': 'exceeds_mrp',
            'message': f'Price {price:.2f} exceeds MRP {mrp_max:.2f} by {excess:.2f} ({excess_percent:.1f}%)',
            'mrp_max': mrp_max,
            'excess': excess,
            'excess_percent': excess_percent
        }


def add_to_cache(drug_name: str, mrp_min: float, mrp_max: float, 
                 verified: bool = True, source: str = 'jan_aushadhi'):
    """Add/update MRP data in cache"""
    cache = load_mrp_cache()
    cache[drug_name.lower()] = {
        'mrp_min': mrp_min,
        'mrp_max': mrp_max,
        'verified': verified,
        'source': source
    }
    
    # Write back to CSV
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    fieldnames = ['drug_name', 'mrp_min', 'mrp_max', 'verified', 'source']
    with open(CACHE_FILE, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for drug, data in cache.items():
            writer.writerow({
                'drug_name': drug,
                'mrp_min': data['mrp_min'],
                'mrp_max': data['mrp_max'],
                'verified': str(data['verified']).lower(),
                'source': data['source']
            })


def search_government_database(drug_name: str) -> List[Dict]:
    """
    Search government database (Jan Aushadhi)
    In production, this would call the actual API
    For now, returns cached results
    """
    cache = load_mrp_cache()
    drug_lower = drug_name.lower()
    
    results = []
    for cached_drug, mrp_data in cache.items():
        if drug_lower in cached_drug or cached_drug in drug_lower:
            results.append({
                'drug_name': cached_drug,
                **mrp_data
            })
    
    return results

