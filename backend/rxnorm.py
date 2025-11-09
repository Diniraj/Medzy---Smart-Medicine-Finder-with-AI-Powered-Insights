import requests
import logging
from typing import List, Dict

RXNAV_BASE = 'https://rxnav.nlm.nih.gov/REST'

# Common medicine substitutions (brand names -> generic names)
# This helps when RxNorm API doesn't return results
COMMON_SUBSTITUTES = {
    'paracetamol': ['dolo', 'calpol', 'crocin', 'tylenol', 'acetaminophen', 'sumo', 'pcm'],
    'acetaminophen': ['paracetamol', 'dolo', 'calpol', 'crocin', 'tylenol', 'sumo', 'pcm'],
    'dolo': ['paracetamol', 'calpol', 'crocin', 'acetaminophen', 'sumo', 'pcm'],
    'calpol': ['paracetamol', 'dolo', 'crocin', 'acetaminophen', 'sumo', 'pcm'],
    'crocin': ['paracetamol', 'dolo', 'calpol', 'acetaminophen', 'sumo', 'pcm'],
    'ibuprofen': ['brufen', 'advil', 'nurofen', 'ibugesic'],
    'brufen': ['ibuprofen', 'advil', 'nurofen', 'ibugesic'],
    'amoxicillin': ['amox', 'mox', 'amoxycillin'],
    'amox': ['amoxicillin', 'mox', 'amoxycillin'],
    'azithromycin': ['azithro', 'azee', 'zithromax'],
    'omeprazole': ['omep', 'prilosec', 'losec'],
    'ranitidine': ['rantac', 'zantac'],
    'cetirizine': ['cetrizine', 'zyrtec', 'alercet'],
    'levocetirizine': ['xyzal', 'levocet', 'levocetrizine'],
    'loratadine': ['lorat', 'claritin', 'clarityne'],
    'augmentin': ['amoxicillin', 'amox', 'mox', 'amoxycillin'],
    'enzoflam': ['diclofenac', 'voveran', 'voltaren'],
    'pand': ['pantoprazole', 'pantop', 'protonix'], 
    'diclofenac': ['enzoflam', 'voveran', 'voltaren', 'volini'],
    'pantoprazole': ['pand', 'pantop', 'protonix'],
    'hexigel': ['chlorhexidine', 'hexidine'],
    'chlorhexidine': ['hexigel', 'hexidine'],
    'metformin': ['glucophage', 'met', 'metlong'],
    'atorvastatin': ['atorva', 'lipitor', 'torvast'],
    'amlodipine': ['amlo', 'norvasc', 'amlodac'],
    'montelukast': ['montair', 'monteluk', 'singulair'],
    'salbutamol': ['ventolin', 'asthma', 'salbutamol'],
    'budesonide': ['budeson', 'pulmicort', 'budez'],
    'glimepiride': ['glimep', 'amaryl', 'glimep'],
    'combiflam': ['ibuprofen', 'paracetamol', 'brufen', 'dolo'],
    'aspirin': ['disprin', 'ecospirin', 'aspro'],
    'calcium': ['calcium carbonate', 'calcirol', 'calcium d3'],
    'vitamin d': ['cholecalciferol', 'vit d3', 'calcirol'],
    'iron': ['ferrous sulfate', 'iron supplements', 'ferrous fumarate'],
}


def normalize_name(name: str) -> dict:
    """Return a normalized name and rxcui for a medicine name using RxNav.

    Returns dict {rxcui, name, original}
    """
    params = {'name': name}
    url = f"{RXNAV_BASE}/rxcui.json"
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        out = {'original': name}
        try:
            rxcui = data.get('idGroup', {}).get('rxnormId', [None])[0]
            out['rxcui'] = rxcui
            if rxcui:
                # fetch properties
                try:
                    p = requests.get(f"{RXNAV_BASE}/rxcui/{rxcui}/properties.json", timeout=10)
                    p.raise_for_status()
                    p_data = p.json()
                    out['name'] = p_data.get('properties', {}).get('name')
                except Exception:
                    pass
        except Exception:
            pass
        return out
    except Exception as e:
        logging.debug(f"RxNorm API error for {name}: {e}")
        return {'original': name}


def get_substitutes(name: str) -> dict:
    """Given a name, find related RxNorm concepts (forms/generics) as substitutes.
    
    Also includes common brand name substitutions.
    Returns dict with 'original', 'normalized', 'substitutes' list, and 'related'
    """
    normalized = normalize_name(name)
    rxcui = normalized.get('rxcui')
    out = {'original': name, 'normalized': normalized, 'substitutes': []}
    related = {}
    
    # Get substitutes from RxNorm API
    if rxcui:
        try:
            url = f"{RXNAV_BASE}/rxcui/{rxcui}/related.json"
            r = requests.get(url, timeout=10)
            r.raise_for_status()
            data = r.json()
            related = data.get('relatedGroup', {})
            
            # Extract substitute names from related concepts
            for rel_type, concepts in related.items():
                if isinstance(concepts, dict) and 'conceptGroup' in concepts:
                    for concept_group in concepts['conceptGroup']:
                        if 'conceptProperties' in concept_group:
                            for prop in concept_group['conceptProperties']:
                                substitute_name = prop.get('name', '').strip()
                                if substitute_name and substitute_name.lower() != name.lower():
                                    out['substitutes'].append(substitute_name)
        except Exception as e:
            logging.debug(f"RxNorm API error for {name}: {e}")
    
    # Add common brand name substitutions (this is the main fallback)
    name_lower = name.lower().strip()
    
    # Direct lookup: if name is in COMMON_SUBSTITUTES, add all its substitutes
    if name_lower in COMMON_SUBSTITUTES:
        for substitute in COMMON_SUBSTITUTES[name_lower]:
            substitute_lower = substitute.lower()
            if substitute_lower not in [s.lower() for s in out['substitutes']]:
                out['substitutes'].append(substitute)
    
    # Reverse lookup: if name is a brand name, find its generic
    for generic, brands in COMMON_SUBSTITUTES.items():
        if name_lower in brands:
            generic_lower = generic.lower()
            if generic_lower not in [s.lower() for s in out['substitutes']]:
                out['substitutes'].append(generic)
    
    # Also check if any part of the name matches (for cases like "Dolo 650" -> "dolo")
    name_parts = name_lower.split()
    for part in name_parts:
        if len(part) > 3:  # Only check meaningful parts
            if part in COMMON_SUBSTITUTES:
                for substitute in COMMON_SUBSTITUTES[part]:
                    substitute_lower = substitute.lower()
                    if substitute_lower not in [s.lower() for s in out['substitutes']]:
                        out['substitutes'].append(substitute)
            # Also reverse check
            for generic, brands in COMMON_SUBSTITUTES.items():
                if part in brands:
                    if generic.lower() not in [s.lower() for s in out['substitutes']]:
                        out['substitutes'].append(generic)
    
    # Remove duplicates while preserving order
    seen = set()
    unique_substitutes = []
    for sub in out['substitutes']:
        sub_lower = sub.lower()
        if sub_lower not in seen and sub_lower != name_lower:
            seen.add(sub_lower)
            unique_substitutes.append(sub)
    
    out['substitutes'] = unique_substitutes
    out['related'] = related
    return out


def get_best_substitute(medicine_name: str, lat: float, lon: float, radius_m: int = 5000, db=None) -> dict:
    """Get the best substitute medicine based on availability in nearby pharmacies.
    
    Args:
        medicine_name: Original medicine name to find substitutes for
        lat, lon: User location
        radius_m: Search radius in meters
        db: Database instance (optional, for checking availability)
    
    Returns:
        dict with best substitute and availability info
    """
    # Get all possible substitutes
    substitute_data = get_substitutes(medicine_name)
    substitutes = substitute_data.get('substitutes', [])
    
    if not substitutes:
        return {
            'original': medicine_name,
            'substitutes': [],
            'best_substitute': None,
            'message': 'No substitutes found for this medicine'
        }
    
    # If db is provided, check availability of substitutes
    available_substitutes = []
    if db:
        try:
            for sub in substitutes[:10]:  # Check top 10 substitutes
                # Search for pharmacies with this substitute
                candidates = db.find_pharmacies_with_medicines(
                    [sub], lat, lon, radius_m, include_all=False
                )
                if candidates:
                    # Get the best available substitute (first one with stock)
                    best_match = None
                    best_price = float('inf')
                    for c in candidates:
                        if c.get('inventory') and len(c['inventory']) > 0:
                            med = c['inventory'][0]
                            price = med.get('price', float('inf'))
                            stock = med.get('stock', 0)
                            if stock > 0 and price < best_price:
                                best_price = price
                                best_match = {
                                    'name': sub,
                                    'pharmacy': c['name'],
                                    'price': price,
                                    'stock': stock,
                                    'distance_m': c.get('distance_m'),
                                    'pharmacy_id': c.get('id')
                                }
                    if best_match:
                        available_substitutes.append(best_match)
        except Exception as e:
            logging.warning(f"Error checking substitute availability: {e}")
    
    # Sort available substitutes by price (cheapest first)
    if available_substitutes:
        available_substitutes.sort(key=lambda x: x.get('price', float('inf')))
        best_substitute = available_substitutes[0]
    else:
        # If no availability check, return first substitute
        best_substitute = {
            'name': substitutes[0],
            'message': 'This substitute may be available. Check with nearby pharmacies.'
        }
    
    return {
        'original': medicine_name,
        'substitutes': substitutes,
        'available_substitutes': available_substitutes,
        'best_substitute': best_substitute,
        'message': f'Found {len(substitutes)} possible substitutes. Best option: {best_substitute.get("name", "N/A")}'
    }
