"""
Dummy data generator for Cloud Cost Analyzer (v1)
Generates realistic dummy data that matches AWS API response formats
"""
import random
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict
import pandas as pd

# Common AWS service names
AWS_SERVICES = [
    'Amazon Elastic Compute Cloud - Compute',
    'Amazon Simple Storage Service',
    'Amazon Relational Database Service',
    'Amazon CloudFront',
    'AWS Data Transfer',
    'Amazon Elasticsearch Service',
    'Amazon Elastic Load Balancing',
    'Amazon EC2 Container Service (ECS)',
    'AWS Lambda',
    'Amazon API Gateway',
    'Amazon CloudWatch',
    'Amazon Simple Notification Service',
    'Amazon Simple Queue Service',
    'AWS Key Management Service',
    'Amazon Route 53'
]


class DummyDataGenerator:
    """Generate dummy data matching AWS API formats"""
    
    def __init__(self, seed: int = 42):
        """Initialize with optional seed for reproducibility"""
        random.seed(seed)
        np.random.seed(seed)
    
    def generate_daily_costs(self, start_date: str, end_date: str) -> List[Dict]:
        """
        Generate dummy daily cost data
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
        
        Returns:
            List of dictionaries with date, cost, and currency
        """
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        
        # Generate trend with some randomness and weekly patterns
        days = (end - start).days + 1
        base_cost = 500.0  # Base daily cost
        
        costs = []
        for i in range(days):
            current_date = start + timedelta(days=i)
            
            # Add weekly pattern (higher on weekdays)
            day_of_week = current_date.weekday()
            weekly_factor = 1.2 if day_of_week < 5 else 0.8
            
            # Add some trend (gradually increasing with noise)
            trend = 1 + (i / days) * 0.3  # 30% increase over period
            
            # Add random spikes
            spike = 1.5 if random.random() < 0.05 else 1.0  # 5% chance of spike
            
            # Calculate cost with some noise
            cost = base_cost * weekly_factor * trend * spike * (1 + random.uniform(-0.15, 0.15))
            cost = max(0, cost)  # Ensure non-negative
            
            costs.append({
                'date': current_date.strftime('%Y-%m-%d'),
                'cost': round(cost, 2),
                'currency': 'USD'
            })
        
        return costs
    
    def generate_cost_by_service(self, start_date: str, end_date: str) -> List[Dict]:
        """
        Generate dummy cost data by service
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
        
        Returns:
            List of dictionaries with service, cost, currency, and date
        """
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        days = (end - start).days + 1
        
        # Service cost weights (some services cost more)
        service_weights = {
            'Amazon Elastic Compute Cloud - Compute': 0.35,
            'Amazon Simple Storage Service': 0.15,
            'Amazon Relational Database Service': 0.12,
            'Amazon CloudFront': 0.08,
            'AWS Data Transfer': 0.06,
            'Amazon Elasticsearch Service': 0.05,
            'Amazon Elastic Load Balancing': 0.04,
            'Amazon EC2 Container Service (ECS)': 0.03,
            'AWS Lambda': 0.03,
            'Amazon API Gateway': 0.02,
            'Amazon CloudWatch': 0.02,
            'Amazon Simple Notification Service': 0.02,
            'Amazon Simple Queue Service': 0.01,
            'AWS Key Management Service': 0.01,
            'Amazon Route 53': 0.01
        }
        
        results = []
        total_daily_cost = 500.0  # Average daily cost
        
        for i in range(days):
            current_date = start + timedelta(days=i)
            date_str = current_date.strftime('%Y-%m-%d')
            
            # Vary total cost slightly per day
            daily_total = total_daily_cost * (1 + random.uniform(-0.2, 0.2))
            
            # Distribute costs across services
            remaining = daily_total
            services_list = list(service_weights.items())
            random.shuffle(services_list)
            
            for service, weight in services_list[:-1]:  # All but last
                service_cost = daily_total * weight * (1 + random.uniform(-0.3, 0.3))
                service_cost = max(0, service_cost)
                remaining -= service_cost
                
                results.append({
                    'service': service,
                    'cost': round(service_cost, 2),
                    'currency': 'USD',
                    'date': date_str
                })
            
            # Last service gets remaining amount
            last_service, last_weight = services_list[-1]
            results.append({
                'service': last_service,
                'cost': round(max(0, remaining), 2),
                'currency': 'USD',
                'date': date_str
            })
        
        return results
    
    def generate_cost_by_account(self, start_date: str, end_date: str) -> List[Dict]:
        """
        Generate dummy cost data by account
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
        
        Returns:
            List of dictionaries with account_id, cost, currency, and date
        """
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        days = (end - start).days + 1
        
        # Generate 3-5 dummy account IDs
        num_accounts = random.randint(3, 5)
        account_ids = [f"{random.randint(100000000000, 999999999999)}" for _ in range(num_accounts)]
        
        # Account cost weights
        account_weights = {acc: random.uniform(0.1, 0.5) for acc in account_ids}
        total_weight = sum(account_weights.values())
        account_weights = {k: v / total_weight for k, v in account_weights.items()}
        
        results = []
        total_daily_cost = 500.0
        
        for i in range(days):
            current_date = start + timedelta(days=i)
            date_str = current_date.strftime('%Y-%m-%d')
            
            daily_total = total_daily_cost * (1 + random.uniform(-0.2, 0.2))
            
            remaining = daily_total
            accounts_list = list(account_weights.items())
            
            for account_id, weight in accounts_list[:-1]:
                account_cost = daily_total * weight * (1 + random.uniform(-0.2, 0.2))
                account_cost = max(0, account_cost)
                remaining -= account_cost
                
                results.append({
                    'account_id': account_id,
                    'cost': round(account_cost, 2),
                    'currency': 'USD',
                    'date': date_str
                })
            
            # Last account gets remaining
            last_account, last_weight = accounts_list[-1]
            results.append({
                'account_id': last_account,
                'cost': round(max(0, remaining), 2),
                'currency': 'USD',
                'date': date_str
            })
        
        return results
    
    def generate_cloudwatch_metrics(self, start_time: datetime, end_time: datetime,
                                   period: int = 86400) -> List[Dict]:
        """
        Generate dummy CloudWatch billing metrics
        
        Args:
            start_time: Start datetime
            end_time: End datetime
            period: Period in seconds
        
        Returns:
            List of dictionaries with timestamp, maximum, and average
        """
        delta = end_time - start_time
        num_points = int(delta.total_seconds() / period)
        
        base_cost = 500.0
        metrics = []
        
        for i in range(num_points):
            timestamp = start_time + timedelta(seconds=i * period)
            
            # Generate metrics with some variation
            max_cost = base_cost * (1 + random.uniform(-0.1, 0.3))
            avg_cost = base_cost * (1 + random.uniform(-0.15, 0.15))
            
            metrics.append({
                'timestamp': timestamp.isoformat(),
                'maximum': round(max_cost, 2),
                'average': round(avg_cost, 2)
            })
        
        return metrics


class DummyCostExplorer:
    """Dummy Cost Explorer that returns generated data instead of calling AWS"""
    
    def __init__(self):
        self.generator = DummyDataGenerator()
    
    def get_daily_costs(self, start_date: str, end_date: str) -> List[Dict]:
        """Get dummy daily cost data"""
        return self.generator.generate_daily_costs(start_date, end_date)
    
    def get_cost_by_service(self, start_date: str, end_date: str) -> List[Dict]:
        """Get dummy cost data by service"""
        return self.generator.generate_cost_by_service(start_date, end_date)
    
    def get_cost_by_account(self, start_date: str, end_date: str) -> List[Dict]:
        """Get dummy cost data by account"""
        return self.generator.generate_cost_by_account(start_date, end_date)
    
    def get_cost_forecast(self, start_date: str, end_date: str) -> Dict:
        """Get dummy cost forecast (not used in current implementation)"""
        return {}


class DummyCloudWatch:
    """Dummy CloudWatch that returns generated data instead of calling AWS"""
    
    def __init__(self):
        self.generator = DummyDataGenerator()
    
    def get_billing_metrics(self, start_time: datetime = None, end_time: datetime = None,
                           period: int = 86400) -> List[Dict]:
        """Get dummy billing metrics"""
        if start_time is None:
            start_time = datetime.utcnow() - timedelta(days=30)
        if end_time is None:
            end_time = datetime.utcnow()
        
        return self.generator.generate_cloudwatch_metrics(start_time, end_time, period)


class DummySES:
    """Dummy SES that simulates email sending"""
    
    def send_cost_alert(self, recipient: str, cost_data: Dict, threshold: float = None,
                       sender: str = None) -> Dict:
        """Simulate sending cost alert (returns success without actually sending)"""
        return {
            'message_id': f'dummy-{random.randint(100000, 999999)}',
            'status': 'success',
            'simulated': True
        }
    
    def send_anomaly_alert(self, recipient: str, anomaly_data: Dict, sender: str = None) -> Dict:
        """Simulate sending anomaly alert (returns success without actually sending)"""
        return {
            'message_id': f'dummy-{random.randint(100000, 999999)}',
            'status': 'success',
            'simulated': True
        }

