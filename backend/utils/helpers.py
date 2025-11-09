"""
Helper utilities
"""
from typing import List, Dict, Optional
import math


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points on Earth (in meters)
    """
    R = 6371000  # Earth radius in meters
    
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi / 2) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


def calculate_local_eta(distance_m: float, mode: str = "two-wheeler") -> float:
    """
    Calculate local ETA based on distance and mode (in minutes)
    Mode speeds: walk=4.5, two-wheeler=22, car=24 km/h
    """
    speeds_kmh = {
        "walk": 4.5,
        "two-wheeler": 22,
        "car": 24
    }
    
    speed_kmh = speeds_kmh.get(mode, 22)
    speed_ms = speed_kmh / 3.6  # Convert to m/s
    time_seconds = distance_m / speed_ms
    return time_seconds / 60  # Convert to minutes


def grid_key(lat: float, lon: float, grid_size_m: int = 200) -> str:
    """
    Generate a grid key for caching (200m grid)
    """
    # Round to nearest grid cell
    lat_grid = round(lat * (111000 / grid_size_m)) / (111000 / grid_size_m)
    lon_grid = round(lon * (111000 * math.cos(math.radians(lat)) / grid_size_m)) / (111000 * math.cos(math.radians(lat)) / grid_size_m)
    return f"{lat_grid:.4f},{lon_grid:.4f}"


def normalize_score(value: float, min_val: float, max_val: float) -> float:
    """Normalize a value to 0-1 range"""
    if max_val == min_val:
        return 0.5
    return (value - min_val) / (max_val - min_val)


def clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp value between min and max"""
    return max(min_val, min(max_val, value))

