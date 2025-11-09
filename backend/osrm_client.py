"""
Dual ETA Engine: Local (Haversine) + OSRM (Route-based)
"""
import requests
from .utils.helpers import haversine_distance, calculate_local_eta


def get_route(lat1: float, lon1: float, lat2: float, lon2: float, mode: str = "driving") -> dict:
    """
    Return distance in meters and duration in seconds from OSRM public API.
    Mode: driving, walking, cycling
    """
    base = 'http://router.project-osrm.org/route/v1'
    profile = mode if mode in ['driving', 'walking', 'cycling'] else 'driving'
    coords = f"{lon1},{lat1};{lon2},{lat2}"
    url = f"{base}/{profile}/{coords}"
    params = {'overview': 'false'}
    
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        out = {'distance_m': None, 'duration_s': None, 'source': 'osrm'}
        if data.get('routes'):
            rt = data['routes'][0]
            out['distance_m'] = rt.get('distance')
            out['duration_s'] = rt.get('duration')
        return out
    except Exception as e:
        # Fallback to local ETA
        return get_local_eta(lat1, lon1, lat2, lon2, mode)


def get_local_eta(lat1: float, lon1: float, lat2: float, lon2: float, mode: str = "two-wheeler") -> dict:
    """
    Calculate local ETA using Haversine distance and mode speeds
    Returns distance in meters and duration in minutes
    """
    distance_m = haversine_distance(lat1, lon1, lat2, lon2)
    eta_minutes = calculate_local_eta(distance_m, mode)
    
    return {
        'distance_m': distance_m,
        'duration_s': eta_minutes * 60,
        'eta_minutes': eta_minutes,
        'source': 'local'
    }


def get_dual_eta(lat1: float, lon1: float, lat2: float, lon2: float, mode: str = "two-wheeler") -> dict:
    """
    Get both local and OSRM ETA
    Returns local ETA immediately, then upgrades to route ETA if available
    """
    # Always return local ETA first (instant)
    local_result = get_local_eta(lat1, lon1, lat2, lon2, mode)
    
    # Try to get OSRM route ETA (may take longer)
    osrm_result = None
    try:
        osrm_mode = "driving" if mode == "car" else "walking" if mode == "walk" else "driving"
        osrm_result = get_route(lat1, lon1, lat2, lon2, osrm_mode)
        if osrm_result.get('duration_s'):
            osrm_result['eta_minutes'] = osrm_result['duration_s'] / 60
    except Exception:
        pass
    
    return {
        'local': local_result,
        'osrm': osrm_result,
        'using': 'osrm' if osrm_result and osrm_result.get('duration_s') else 'local'
    }
