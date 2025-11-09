import math
import requests


def _bbox_for_radius(lat: float, lon: float, radius_m: float):
    # Approximate degrees per meter conversions
    lat_deg = radius_m / 111320.0
    lon_deg = radius_m / (111320.0 * math.cos(math.radians(lat)) + 1e-9)
    lat_min = lat - lat_deg
    lat_max = lat + lat_deg
    lon_min = lon - lon_deg
    lon_max = lon + lon_deg
    # Nominatim viewbox expects left, top, right, bottom
    return (lon_min, lat_max, lon_max, lat_min)


def search_pharmacies(lat: float, lon: float, radius_m: int = 5000, limit: int = 30):
    """Search for pharmacies using Nominatim with a bounding box approximating the radius.

    Returns list of {name, lat, lon, display_name}
    """
    left, top, right, bottom = _bbox_for_radius(lat, lon, radius_m)
    params = {
        'q': 'pharmacy',
        'format': 'json',
        'limit': limit,
        'viewbox': f"{left},{top},{right},{bottom}",
        'bounded': 1,
    }
    url = 'https://nominatim.openstreetmap.org/search'
    r = requests.get(url, params=params, headers={'User-Agent': 'smart-medicine-locator/1.0'}, timeout=10)
    r.raise_for_status()
    items = []
    for it in r.json():
        # Only add items that have valid lat/lon
        if 'lat' in it and 'lon' in it:
            try:
                items.append({'name': it.get('display_name', 'pharmacy'), 'lat': float(it['lat']), 'lon': float(it['lon']), 'display_name': it.get('display_name')})
            except (ValueError, TypeError):
                # Skip items with invalid lat/lon values
                continue
    return items
