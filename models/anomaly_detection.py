"""
Anomaly detection models for identifying unusual cost patterns
"""
import numpy as np
import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class AnomalyDetector:
    """Detect anomalies in cost data using statistical methods"""
    
    def __init__(self, threshold: float = 2.0):
        """
        Initialize anomaly detector
        
        Args:
            threshold: Number of standard deviations to use as threshold
        """
        self.threshold = threshold
    
    def detect_anomalies_zscore(self, cost_data: List[Dict]) -> List[Dict]:
        """
        Detect anomalies using Z-score method
        
        Args:
            cost_data: List of dictionaries with 'date' and 'cost' keys
        
        Returns:
            List of detected anomalies
        """
        if not cost_data or len(cost_data) < 3:
            return []
        
        # Convert to DataFrame
        df = pd.DataFrame(cost_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Calculate Z-scores
        mean = df['cost'].mean()
        std = df['cost'].std()
        
        if std == 0:
            return []
        
        df['zscore'] = (df['cost'] - mean) / std
        df['is_anomaly'] = abs(df['zscore']) > self.threshold
        
        # Extract anomalies
        anomalies = []
        for _, row in df[df['is_anomaly']].iterrows():
            anomalies.append({
                'date': row['date'].strftime('%Y-%m-%d'),
                'cost': float(row['cost']),
                'zscore': float(row['zscore']),
                'deviation': float(row['zscore']),
                'expected_min': float(mean - self.threshold * std),
                'expected_max': float(mean + self.threshold * std),
                'mean': float(mean),
                'std': float(std)
            })
        
        return anomalies
    
    def detect_anomalies_moving_average(self, cost_data: List[Dict], 
                                       window: int = 7) -> List[Dict]:
        """
        Detect anomalies using moving average method
        
        Args:
            cost_data: List of dictionaries with 'date' and 'cost' keys
            window: Window size for moving average
        
        Returns:
            List of detected anomalies
        """
        if not cost_data or len(cost_data) < window + 1:
            return []
        
        # Convert to DataFrame
        df = pd.DataFrame(cost_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Calculate moving average and standard deviation
        df['ma'] = df['cost'].rolling(window=window, center=True).mean()
        df['ma_std'] = df['cost'].rolling(window=window, center=True).std()
        
        # Fill NaN values at the beginning/end
        df['ma'] = df['ma'].fillna(method='bfill').fillna(method='ffill')
        df['ma_std'] = df['ma_std'].fillna(df['cost'].std())
        
        # Detect anomalies
        df['deviation'] = (df['cost'] - df['ma']) / df['ma_std']
        df['is_anomaly'] = abs(df['deviation']) > self.threshold
        
        # Extract anomalies
        anomalies = []
        for _, row in df[df['is_anomaly']].iterrows():
            anomalies.append({
                'date': row['date'].strftime('%Y-%m-%d'),
                'cost': float(row['cost']),
                'deviation': float(row['deviation']),
                'expected_min': float(row['ma'] - self.threshold * row['ma_std']),
                'expected_max': float(row['ma'] + self.threshold * row['ma_std']),
                'moving_average': float(row['ma']),
                'moving_std': float(row['ma_std'])
            })
        
        return anomalies
    
    def detect_anomalies_isolation_forest(self, cost_data: List[Dict],
                                         contamination: float = 0.1) -> List[Dict]:
        """
        Detect anomalies using Isolation Forest algorithm
        
        Args:
            cost_data: List of dictionaries with 'date' and 'cost' keys
            contamination: Expected proportion of anomalies
        
        Returns:
            List of detected anomalies
        """
        try:
            from sklearn.ensemble import IsolationForest
        except ImportError:
            logger.warning("scikit-learn not available, falling back to Z-score method")
            return self.detect_anomalies_zscore(cost_data)
        
        if not cost_data or len(cost_data) < 3:
            return []
        
        # Convert to DataFrame
        df = pd.DataFrame(cost_data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Create features (cost, day of week, day of month)
        df['day_of_week'] = df['date'].dt.dayofweek
        df['day_of_month'] = df['date'].dt.day
        
        # Prepare features
        features = df[['cost', 'day_of_week', 'day_of_month']].values
        
        # Fit Isolation Forest
        iso_forest = IsolationForest(contamination=contamination, random_state=42)
        df['is_anomaly'] = iso_forest.fit_predict(features) == -1
        
        # Calculate statistics for context
        mean = df['cost'].mean()
        std = df['cost'].std()
        
        # Extract anomalies
        anomalies = []
        for _, row in df[df['is_anomaly']].iterrows():
            anomalies.append({
                'date': row['date'].strftime('%Y-%m-%d'),
                'cost': float(row['cost']),
                'deviation': float((row['cost'] - mean) / std) if std > 0 else 0,
                'expected_min': float(mean - self.threshold * std),
                'expected_max': float(mean + self.threshold * std),
                'method': 'isolation_forest'
            })
        
        return anomalies
    
    def detect_service_anomalies(self, service_costs: List[Dict]) -> List[Dict]:
        """
        Detect anomalies in service-level costs
        
        Args:
            service_costs: List of dictionaries with 'service', 'date', and 'cost' keys
        
        Returns:
            List of detected anomalies with service information
        """
        if not service_costs:
            return []
        
        # Group by service
        df = pd.DataFrame(service_costs)
        df['date'] = pd.to_datetime(df['date'])
        
        all_anomalies = []
        
        for service in df['service'].unique():
            service_data = df[df['service'] == service].copy()
            service_data = service_data.sort_values('date')
            
            # Convert to list format
            cost_list = [
                {'date': row['date'].strftime('%Y-%m-%d'), 'cost': row['cost']}
                for _, row in service_data.iterrows()
            ]
            
            # Detect anomalies
            anomalies = self.detect_anomalies_zscore(cost_list)
            
            # Add service information
            for anomaly in anomalies:
                anomaly['service'] = service
                all_anomalies.append(anomaly)
        
        return all_anomalies
    
    def get_anomaly_summary(self, anomalies: List[Dict]) -> Dict:
        """
        Get summary statistics of detected anomalies
        
        Args:
            anomalies: List of anomaly dictionaries
        
        Returns:
            Dictionary with summary statistics
        """
        if not anomalies:
            return {
                'total_anomalies': 0,
                'total_anomaly_cost': 0,
                'average_deviation': 0,
                'max_deviation': 0
            }
        
        df = pd.DataFrame(anomalies)
        
        return {
            'total_anomalies': len(anomalies),
            'total_anomaly_cost': float(df['cost'].sum()),
            'average_deviation': float(df['deviation'].abs().mean()),
            'max_deviation': float(df['deviation'].abs().max()),
            'min_cost': float(df['cost'].min()),
            'max_cost': float(df['cost'].max()),
            'average_cost': float(df['cost'].mean())
        }

