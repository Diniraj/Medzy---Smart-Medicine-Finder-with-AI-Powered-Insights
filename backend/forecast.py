"""
7-day price and availability forecasting using Prophet/LSTM
"""
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import statistics
import os
import logging

# Suppress Prophet's plotly import warning
logging.getLogger('prophet.plot').setLevel(logging.ERROR)

# Suppress TensorFlow oneDNN warnings
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'

try:
    import pandas as pd
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    pd = None

try:
    import tensorflow as tf
    from tensorflow import keras
    LSTM_AVAILABLE = True
except ImportError:
    LSTM_AVAILABLE = False


def forecast_price(drug_name: str, area: str, historical_data: List[Dict], days: int = 7) -> Dict:
    """
    Forecast price for next 7 days
    historical_data: List of {date, price, area}
    """
    if not historical_data or len(historical_data) < 3:
        # Not enough data, return simple average
        if historical_data:
            avg_price = statistics.mean([d.get('price', 0) for d in historical_data])
            return {
                'forecast': [{'date': (datetime.now() + timedelta(days=i)).isoformat(), 
                             'price': avg_price} for i in range(1, days + 1)],
                'method': 'average',
                'trend': 'stable'
            }
        return {
            'forecast': [],
            'method': 'insufficient_data',
            'trend': 'unknown'
        }
    
    # Try Prophet if available
    if PROPHET_AVAILABLE and len(historical_data) >= 7:
        try:
            return _forecast_with_prophet(historical_data, days)
        except Exception:
            pass
    
    # Try LSTM if available
    if LSTM_AVAILABLE and len(historical_data) >= 10:
        try:
            return _forecast_with_lstm(historical_data, days)
        except Exception:
            pass
    
    # Fallback: simple moving average with trend
    return _forecast_simple(historical_data, days)


def _forecast_with_prophet(historical_data: List[Dict], days: int) -> Dict:
    """Forecast using Facebook Prophet"""
    
    df = pd.DataFrame([
        {'ds': datetime.fromisoformat(d['date']) if isinstance(d['date'], str) else d['date'],
         'y': d['price']}
        for d in historical_data
    ])
    
    model = Prophet(daily_seasonality=True, weekly_seasonality=True)
    model.fit(df)
    
    future = model.make_future_dataframe(periods=days)
    forecast = model.predict(future)
    
    # Get last 'days' predictions
    predictions = forecast.tail(days)
    
    forecast_data = [
        {'date': row['ds'].isoformat(), 'price': float(row['yhat'])}
        for _, row in predictions.iterrows()
    ]
    
    # Determine trend
    first_price = forecast_data[0]['price']
    last_price = forecast_data[-1]['price']
    trend = 'increasing' if last_price > first_price * 1.05 else 'decreasing' if last_price < first_price * 0.95 else 'stable'
    
    return {
        'forecast': forecast_data,
        'method': 'prophet',
        'trend': trend
    }


def _forecast_with_lstm(historical_data: List[Dict], days: int) -> Dict:
    """Forecast using LSTM (simplified)"""
    import numpy as np
    
    prices = [d['price'] for d in historical_data]
    
    # Simple LSTM would require more setup, so use a simplified version
    # For now, return moving average with trend
    return _forecast_simple(historical_data, days)


def _forecast_simple(historical_data: List[Dict], days: int) -> Dict:
    """Simple moving average forecast with trend"""
    prices = [d['price'] for d in historical_data]
    
    # Calculate trend
    if len(prices) >= 2:
        recent_avg = statistics.mean(prices[-3:]) if len(prices) >= 3 else prices[-1]
        older_avg = statistics.mean(prices[:3]) if len(prices) >= 3 else prices[0]
        trend_factor = (recent_avg - older_avg) / older_avg if older_avg > 0 else 0
    else:
        trend_factor = 0
    
    base_price = statistics.mean(prices)
    
    forecast_data = []
    for i in range(1, days + 1):
        # Apply trend
        forecast_price = base_price * (1 + trend_factor * (i / days))
        forecast_data.append({
            'date': (datetime.now() + timedelta(days=i)).isoformat(),
            'price': round(forecast_price, 2)
        })
    
    trend = 'increasing' if trend_factor > 0.05 else 'decreasing' if trend_factor < -0.05 else 'stable'
    
    return {
        'forecast': forecast_data,
        'method': 'moving_average',
        'trend': trend
    }


def forecast_availability(drug_name: str, pharmacy_id: str, historical_stock: List[Dict], days: int = 7) -> Dict:
    """Forecast stock availability"""
    if not historical_stock or len(historical_stock) < 3:
        return {
            'forecast': [],
            'method': 'insufficient_data',
            'likely_out_of_stock': False
        }
    
    stocks = [d.get('stock', 0) for d in historical_stock]
    avg_stock = statistics.mean(stocks)
    current_stock = stocks[-1] if stocks else 0
    
    # Simple forecast: if current stock is low and decreasing, likely to run out
    trend = (stocks[-1] - stocks[0]) / len(stocks) if len(stocks) > 1 else 0
    days_until_out = current_stock / abs(trend) if trend < 0 and current_stock > 0 else 999
    
    return {
        'forecast': [
            {'date': (datetime.now() + timedelta(days=i)).isoformat(),
             'stock': max(0, int(current_stock + trend * i))}
            for i in range(1, days + 1)
        ],
        'method': 'linear_trend',
        'likely_out_of_stock': days_until_out < days and trend < 0,
        'days_until_out': int(days_until_out) if days_until_out < 999 else None
    }

