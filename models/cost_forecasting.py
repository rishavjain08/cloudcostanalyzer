"""
Cost forecasting models for predicting future AWS costs
"""
import numpy as np
import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class CostForecaster:
    """Forecast future costs using various time series methods"""
    
    def __init__(self, forecast_horizon: int = 30):
        """
        Initialize cost forecaster
        
        Args:
            forecast_horizon: Number of days to forecast ahead
        """
        self.forecast_horizon = forecast_horizon
    
    def forecast_linear_trend(self, cost_data: List[Dict]) -> List[Dict]:
        """
        Forecast using linear trend extrapolation
        
        Args:
            cost_data: List of dictionaries with 'date' and 'cost' keys
        
        Returns:
            List of forecasted values
        """
        if not cost_data or len(cost_data) < 2:
            return []
        
        # Convert to DataFrame
        df = pd.DataFrame(cost_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Create numeric index
        df['index'] = range(len(df))
        
        # Fit linear regression
        x = df['index'].values
        y = df['cost'].values
        
        # Simple linear regression: y = mx + b
        n = len(x)
        m = (n * np.sum(x * y) - np.sum(x) * np.sum(y)) / (n * np.sum(x**2) - np.sum(x)**2)
        b = np.mean(y) - m * np.mean(x)
        
        # Generate forecast dates
        last_date = df['date'].max()
        forecast_dates = [last_date + timedelta(days=i+1) for i in range(self.forecast_horizon)]
        
        # Generate forecasts
        forecasts = []
        for i, date in enumerate(forecast_dates):
            x_forecast = len(df) + i
            y_forecast = m * x_forecast + b
            forecasts.append({
                'date': date.strftime('%Y-%m-%d'),
                'forecasted_cost': max(0, float(y_forecast)),  # Ensure non-negative
                'method': 'linear_trend'
            })
        
        return forecasts
    
    def forecast_moving_average(self, cost_data: List[Dict], 
                               window: int = 7) -> List[Dict]:
        """
        Forecast using moving average method
        
        Args:
            cost_data: List of dictionaries with 'date' and 'cost' keys
            window: Window size for moving average
        
        Returns:
            List of forecasted values
        """
        if not cost_data or len(cost_data) < window:
            return []
        
        # Convert to DataFrame
        df = pd.DataFrame(cost_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Calculate moving average
        ma = df['cost'].rolling(window=window).mean().iloc[-1]
        
        # Generate forecast dates
        last_date = df['date'].max()
        forecast_dates = [last_date + timedelta(days=i+1) for i in range(self.forecast_horizon)]
        
        # Generate forecasts (simple: use last MA value)
        forecasts = []
        for date in forecast_dates:
            forecasts.append({
                'date': date.strftime('%Y-%m-%d'),
                'forecasted_cost': max(0, float(ma)),
                'method': 'moving_average'
            })
        
        return forecasts
    
    def forecast_exponential_smoothing(self, cost_data: List[Dict],
                                      alpha: float = 0.3) -> List[Dict]:
        """
        Forecast using exponential smoothing
        
        Args:
            cost_data: List of dictionaries with 'date' and 'cost' keys
            alpha: Smoothing parameter (0 < alpha < 1)
        
        Returns:
            List of forecasted values
        """
        if not cost_data or len(cost_data) < 2:
            return []
        
        # Convert to DataFrame
        df = pd.DataFrame(cost_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Apply exponential smoothing
        smoothed = [df['cost'].iloc[0]]
        for i in range(1, len(df)):
            smoothed.append(alpha * df['cost'].iloc[i] + (1 - alpha) * smoothed[i-1])
        
        last_smoothed = smoothed[-1]
        
        # Generate forecast dates
        last_date = df['date'].max()
        forecast_dates = [last_date + timedelta(days=i+1) for i in range(self.forecast_horizon)]
        
        # Generate forecasts
        forecasts = []
        for date in forecast_dates:
            forecasts.append({
                'date': date.strftime('%Y-%m-%d'),
                'forecasted_cost': max(0, float(last_smoothed)),
                'method': 'exponential_smoothing'
            })
        
        return forecasts
    
    def forecast_arima(self, cost_data: List[Dict]) -> List[Dict]:
        """
        Forecast using ARIMA model (requires statsmodels)
        
        Args:
            cost_data: List of dictionaries with 'date' and 'cost' keys
        
        Returns:
            List of forecasted values
        """
        try:
            from statsmodels.tsa.arima.model import ARIMA
        except ImportError:
            logger.warning("statsmodels not available, falling back to linear trend")
            return self.forecast_linear_trend(cost_data)
        
        if not cost_data or len(cost_data) < 10:
            return self.forecast_linear_trend(cost_data)
        
        # Convert to DataFrame
        df = pd.DataFrame(cost_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        df = df.set_index('date')
        
        # Fit ARIMA model (auto-select order)
        try:
            model = ARIMA(df['cost'], order=(1, 1, 1))
            fitted_model = model.fit()
            
            # Generate forecast
            forecast = fitted_model.forecast(steps=self.forecast_horizon)
            
            # Generate forecast dates
            last_date = df.index.max()
            forecast_dates = [last_date + timedelta(days=i+1) for i in range(self.forecast_horizon)]
            
            # Create forecast list
            forecasts = []
            for i, date in enumerate(forecast_dates):
                forecasts.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'forecasted_cost': max(0, float(forecast[i])),
                    'method': 'arima'
                })
            
            return forecasts
            
        except Exception as e:
            logger.warning(f"ARIMA forecast failed: {e}, falling back to linear trend")
            return self.forecast_linear_trend(cost_data)
    
    def forecast_with_seasonality(self, cost_data: List[Dict]) -> List[Dict]:
        """
        Forecast accounting for weekly/monthly seasonality
        
        Args:
            cost_data: List of dictionaries with 'date' and 'cost' keys
        
        Returns:
            List of forecasted values with seasonality adjustments
        """
        if not cost_data or len(cost_data) < 14:
            return self.forecast_linear_trend(cost_data)
        
        # Convert to DataFrame
        df = pd.DataFrame(cost_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Calculate seasonal components
        df['day_of_week'] = df['date'].dt.dayofweek
        df['day_of_month'] = df['date'].dt.day
        
        # Calculate average cost by day of week
        weekly_pattern = df.groupby('day_of_week')['cost'].mean()
        
        # Calculate trend
        df['index'] = range(len(df))
        x = df['index'].values
        y = df['cost'].values
        n = len(x)
        m = (n * np.sum(x * y) - np.sum(x) * np.sum(y)) / (n * np.sum(x**2) - np.sum(x)**2)
        b = np.mean(y) - m * np.mean(x)
        
        # Generate forecast dates
        last_date = df['date'].max()
        forecast_dates = [last_date + timedelta(days=i+1) for i in range(self.forecast_horizon)]
        
        # Generate forecasts with seasonality
        forecasts = []
        for i, date in enumerate(forecast_dates):
            # Base trend
            x_forecast = len(df) + i
            trend_value = m * x_forecast + b
            
            # Seasonal adjustment
            day_of_week = date.weekday()
            seasonal_factor = weekly_pattern.get(day_of_week, np.mean(weekly_pattern))
            seasonal_adjustment = seasonal_factor / np.mean(weekly_pattern)
            
            forecasted_cost = trend_value * seasonal_adjustment
            
            forecasts.append({
                'date': date.strftime('%Y-%m-%d'),
                'forecasted_cost': max(0, float(forecasted_cost)),
                'method': 'seasonal',
                'trend': float(trend_value),
                'seasonal_factor': float(seasonal_adjustment)
            })
        
        return forecasts
    
    def get_forecast_summary(self, forecasts: List[Dict]) -> Dict:
        """
        Get summary statistics of forecasts
        
        Args:
            forecasts: List of forecast dictionaries
        
        Returns:
            Dictionary with summary statistics
        """
        if not forecasts:
            return {
                'total_forecasted_cost': 0,
                'average_daily_cost': 0,
                'min_forecast': 0,
                'max_forecast': 0
            }
        
        df = pd.DataFrame(forecasts)
        
        return {
            'total_forecasted_cost': float(df['forecasted_cost'].sum()),
            'average_daily_cost': float(df['forecasted_cost'].mean()),
            'min_forecast': float(df['forecasted_cost'].min()),
            'max_forecast': float(df['forecasted_cost'].max()),
            'forecast_period_days': len(forecasts),
            'method': forecasts[0].get('method', 'unknown') if forecasts else 'unknown'
        }

