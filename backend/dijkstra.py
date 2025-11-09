import math
from typing import List, Dict, Tuple, Optional
from collections import defaultdict


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great circle distance between two points on Earth in meters."""
    R = 6371000  # Earth radius in meters
    
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi / 2) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


class Graph:
    """Graph representation for Dijkstra's algorithm."""
    
    def __init__(self):
        self.nodes = {}  # node_id -> {'lat': float, 'lon': float, 'name': str}
        self.edges = defaultdict(list)  # node_id -> [(neighbor_id, weight), ...]
    
    def add_node(self, node_id: str, lat: float, lon: float, name: str = ''):
        """Add a node to the graph."""
        self.nodes[node_id] = {'lat': lat, 'lon': lon, 'name': name}
    
    def add_edge(self, node1_id: str, node2_id: str, weight: float = None):
        """Add an edge between two nodes."""
        if node1_id not in self.nodes or node2_id not in self.nodes:
            return
        
        # Calculate weight if not provided (using haversine distance)
        if weight is None:
            n1 = self.nodes[node1_id]
            n2 = self.nodes[node2_id]
            weight = haversine_distance(n1['lat'], n1['lon'], n2['lat'], n2['lon'])
        
        self.edges[node1_id].append((node2_id, weight))
        self.edges[node2_id].append((node1_id, weight))  # Make it undirected
    
    def build_from_pharmacies(self, pharmacies: List[Dict], max_neighbors: int = 5):
        """Build a graph from pharmacy locations, connecting nearest neighbors."""
        # Add all pharmacies as nodes
        for ph in pharmacies:
            ph_id = ph.get('id') or str(ph.get('_id', ''))
            self.add_node(ph_id, ph['lat'], ph['lon'], ph.get('name', ''))
        
        # Connect each pharmacy to its nearest neighbors
        node_ids = list(self.nodes.keys())
        for i, ph1_id in enumerate(node_ids):
            distances = []
            ph1 = self.nodes[ph1_id]
            
            for ph2_id in node_ids:
                if ph1_id != ph2_id:
                    ph2 = self.nodes[ph2_id]
                    dist = haversine_distance(
                        ph1['lat'], ph1['lon'],
                        ph2['lat'], ph2['lon']
                    )
                    distances.append((ph2_id, dist))
            
            # Connect to nearest neighbors
            distances.sort(key=lambda x: x[1])
            for neighbor_id, dist in distances[:max_neighbors]:
                self.add_edge(ph1_id, neighbor_id, dist)


def dijkstra_shortest_path(graph: Graph, start_id: str, end_id: str) -> Tuple[List[str], float]:
    """
    Find shortest path using Dijkstra's algorithm.
    
    Returns:
        Tuple of (path as list of node IDs, total distance in meters)
    """
    if start_id not in graph.nodes or end_id not in graph.nodes:
        return [], float('inf')
    
    if start_id == end_id:
        return [start_id], 0.0
    
    # Initialize distances and previous nodes
    distances = {node_id: float('inf') for node_id in graph.nodes}
    distances[start_id] = 0.0
    previous = {node_id: None for node_id in graph.nodes}
    unvisited = set(graph.nodes.keys())
    
    while unvisited:
        # Find unvisited node with smallest distance
        current = min(unvisited, key=lambda x: distances[x])
        
        if distances[current] == float('inf'):
            break  # No path exists
        
        if current == end_id:
            # Reconstruct path
            path = []
            node = end_id
            while node is not None:
                path.append(node)
                node = previous[node]
            path.reverse()
            return path, distances[end_id]
        
        unvisited.remove(current)
        
        # Update distances to neighbors
        for neighbor_id, weight in graph.edges[current]:
            if neighbor_id in unvisited:
                alt = distances[current] + weight
                if alt < distances[neighbor_id]:
                    distances[neighbor_id] = alt
                    previous[neighbor_id] = current
    
    return [], float('inf')  # No path found


def find_shortest_path_between_pharmacies(pharmacies: List[Dict], start_lat: float, start_lon: float,
                                          end_lat: float, end_lon: float) -> Dict:
    """
    Find shortest path between two locations through pharmacy network.
    
    Returns dict with path details including intermediate pharmacies.
    """
    # Create temporary start and end nodes
    graph = Graph()
    start_id = 'start'
    end_id = 'end'
    
    graph.add_node(start_id, start_lat, start_lon, 'Start')
    graph.add_node(end_id, end_lat, end_lon, 'End')
    
    # Add all pharmacies
    for ph in pharmacies:
        ph_id = ph.get('id') or str(ph.get('_id', ''))
        graph.add_node(ph_id, ph['lat'], ph['lon'], ph.get('name', ''))
    
    # Build connections
    graph.build_from_pharmacies(pharmacies, max_neighbors=5)
    
    # Connect start to nearest pharmacies
    start_distances = []
    for ph in pharmacies:
        ph_id = ph.get('id') or str(ph.get('_id', ''))
        dist = haversine_distance(start_lat, start_lon, ph['lat'], ph['lon'])
        start_distances.append((ph_id, dist))
    
    start_distances.sort(key=lambda x: x[1])
    for ph_id, dist in start_distances[:3]:  # Connect to 3 nearest
        graph.add_edge(start_id, ph_id, dist)
    
    # Connect end to nearest pharmacies
    end_distances = []
    for ph in pharmacies:
        ph_id = ph.get('id') or str(ph.get('_id', ''))
        dist = haversine_distance(end_lat, end_lon, ph['lat'], ph['lon'])
        end_distances.append((ph_id, dist))
    
    end_distances.sort(key=lambda x: x[1])
    for ph_id, dist in end_distances[:3]:  # Connect to 3 nearest
        graph.add_edge(end_id, ph_id, dist)
    
    # Find shortest path
    path_ids, total_distance = dijkstra_shortest_path(graph, start_id, end_id)
    
    # Convert path IDs to pharmacy details
    path_details = []
    for node_id in path_ids:
        if node_id == start_id:
            path_details.append({'id': 'start', 'name': 'Start', 'lat': start_lat, 'lon': start_lon})
        elif node_id == end_id:
            path_details.append({'id': 'end', 'name': 'End', 'lat': end_lat, 'lon': end_lon})
        else:
            # Find pharmacy details
            for ph in pharmacies:
                ph_id = ph.get('id') or str(ph.get('_id', ''))
                if ph_id == node_id:
                    path_details.append({
                        'id': ph_id,
                        'name': ph.get('name', ''),
                        'lat': ph.get('lat'),
                        'lon': ph.get('lon'),
                        'address': ph.get('address', '')
                    })
                    break
    
    return {
        'path': path_details,
        'distance_m': total_distance,
        'waypoints': len(path_details) - 2  # Excluding start and end
    }

