from sklearn.preprocessing import MinMaxScaler
import numpy as np


def rank_pharmacies(candidates: list, weights: dict = None) -> list:
    """
    Rank pharmacies using the new formula:
    S = 0.38·P̂ + 0.22·Ê̂ + 0.16·D̂ + 0.14·(1–Â) + 0.06·(1–F̂) + 0.04·(1–T̂)
    Where lower score is better
    """
    if weights is None:
        weights = {
            'price': 0.38,
            'eta': 0.22,
            'distance': 0.16,
            'availability': 0.14,
            'fairness': 0.06,
            'trust': 0.04
        }

    if not candidates:
        return []

    # Build feature vectors
    prices = []
    etas = []
    distances = []
    availability = []
    fairness = []
    trust = []
    
    for c in candidates:
        # Price: average price across requested medicines
        inv = c.get('inventory', [])
        if inv:
            avg_price = np.mean([i['price'] for i in inv])
            avail = sum(1 for i in inv if i['stock'] > 0) / max(len(inv), 1)
        else:
            avg_price = 9999.0
            avail = 0.0
        
        prices.append(avg_price)
        etas.append(c.get('eta_minutes', 999) or 999)
        distances.append(c.get('distance_m') or 999999)
        availability.append(avail)
        fairness.append(c.get('fairness_score', 0.5) or 0.5)
        trust.append(c.get('trust_score', 0.5) or 0.5)

    # Normalize features to 0-1
    X = np.vstack([prices, etas, distances, availability, fairness, trust]).T
    scaler = MinMaxScaler()
    Xn = scaler.fit_transform(X)

    scored = []
    for i, c in enumerate(candidates):
        P_hat = Xn[i, 0]  # Normalized price
        E_hat = Xn[i, 1]  # Normalized ETA
        D_hat = Xn[i, 2]  # Normalized distance
        A = Xn[i, 3]      # Normalized availability
        F_hat = Xn[i, 4]  # Normalized fairness
        T_hat = Xn[i, 5]  # Normalized trust
        
        # Score formula (lower is better)
        score = (weights['price'] * P_hat +
                weights['eta'] * E_hat +
                weights['distance'] * D_hat +
                weights['availability'] * (1 - A) +
                weights['fairness'] * (1 - F_hat) +
                weights['trust'] * (1 - T_hat))
        
        out = c.copy()
        out['score'] = float(score)
        out['norm_price'] = float(P_hat)
        out['norm_eta'] = float(E_hat)
        out['norm_distance'] = float(D_hat)
        out['norm_availability'] = float(A)
        out['norm_fairness'] = float(F_hat)
        out['norm_trust'] = float(T_hat)
        
        # Add score percentages for explainability (based on weights)
        # These represent how much each factor contributes to the ranking
        total_weight = sum(weights.values())
        out['price_score'] = (weights['price'] / total_weight) * 100
        out['eta_score'] = (weights['eta'] / total_weight) * 100
        out['distance_score'] = (weights['distance'] / total_weight) * 100
        out['availability_score'] = (weights['availability'] / total_weight) * 100
        out['fairness_score'] = (weights['fairness'] / total_weight) * 100
        out['trust_score'] = (weights['trust'] / total_weight) * 100
        
        scored.append(out)

    # Sort by score (ascending - lower is better)
    scored = sorted(scored, key=lambda x: x['score'])
    return scored
