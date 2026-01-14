"""
AWS CloudWatch integration for monitoring and metrics
"""
import boto3
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from botocore.exceptions import ClientError
import logging

logger = logging.getLogger(__name__)

class CloudWatch:
    """Wrapper for AWS CloudWatch API"""
    
    def __init__(self, aws_access_key_id: str = None, aws_secret_access_key: str = None,
                 region_name: str = 'us-east-1'):
        """
        Initialize CloudWatch client
        
        Args:
            aws_access_key_id: AWS access key ID
            aws_secret_access_key: AWS secret access key
            region_name: AWS region
        """
        self.client = boto3.client(
            'cloudwatch',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=region_name
        )
    
    def get_billing_metrics(self, start_time: datetime = None, 
                           end_time: datetime = None,
                           period: int = 86400) -> List[Dict]:
        """
        Get AWS billing metrics from CloudWatch
        
        Args:
            start_time: Start time for metrics (defaults to 30 days ago)
            end_time: End time for metrics (defaults to now)
            period: Period in seconds (default 86400 = 1 day)
        
        Returns:
            List of metric data points
        """
        if start_time is None:
            start_time = datetime.utcnow() - timedelta(days=30)
        if end_time is None:
            end_time = datetime.utcnow()
        
        try:
            response = self.client.get_metric_statistics(
                Namespace='AWS/Billing',
                MetricName='EstimatedCharges',
                Dimensions=[
                    {
                        'Name': 'Currency',
                        'Value': 'USD'
                    }
                ],
                StartTime=start_time,
                EndTime=end_time,
                Period=period,
                Statistics=['Maximum', 'Average']
            )
            
            datapoints = []
            for point in response.get('Datapoints', []):
                datapoints.append({
                    'timestamp': point['Timestamp'].isoformat(),
                    'maximum': point.get('Maximum', 0),
                    'average': point.get('Average', 0)
                })
            
            # Sort by timestamp
            datapoints.sort(key=lambda x: x['timestamp'])
            return datapoints
            
        except ClientError as e:
            logger.error(f"Error retrieving CloudWatch billing metrics: {e}")
            raise
    
    def get_custom_metric(self, namespace: str, metric_name: str,
                         dimensions: List[Dict] = None,
                         start_time: datetime = None,
                         end_time: datetime = None,
                         period: int = 300,
                         statistics: List[str] = None) -> List[Dict]:
        """
        Get custom metric data from CloudWatch
        
        Args:
            namespace: Metric namespace
            metric_name: Name of the metric
            dimensions: List of dimension dictionaries
            start_time: Start time for metrics
            end_time: End time for metrics
            period: Period in seconds
            statistics: List of statistics to retrieve
        
        Returns:
            List of metric data points
        """
        if start_time is None:
            start_time = datetime.utcnow() - timedelta(days=7)
        if end_time is None:
            end_time = datetime.utcnow()
        if statistics is None:
            statistics = ['Average', 'Sum', 'Maximum', 'Minimum']
        
        try:
            params = {
                'Namespace': namespace,
                'MetricName': metric_name,
                'StartTime': start_time,
                'EndTime': end_time,
                'Period': period,
                'Statistics': statistics
            }
            
            if dimensions:
                params['Dimensions'] = dimensions
            
            response = self.client.get_metric_statistics(**params)
            
            datapoints = []
            for point in response.get('Datapoints', []):
                datapoint = {'timestamp': point['Timestamp'].isoformat()}
                for stat in statistics:
                    if stat in point:
                        datapoint[stat.lower()] = point[stat]
                datapoints.append(datapoint)
            
            datapoints.sort(key=lambda x: x['timestamp'])
            return datapoints
            
        except ClientError as e:
            logger.error(f"Error retrieving custom metric: {e}")
            raise
    
    def list_metrics(self, namespace: str = None, metric_name: str = None) -> List[Dict]:
        """
        List available metrics
        
        Args:
            namespace: Filter by namespace
            metric_name: Filter by metric name
        
        Returns:
            List of metric definitions
        """
        try:
            params = {}
            if namespace:
                params['Namespace'] = namespace
            if metric_name:
                params['MetricName'] = metric_name
            
            response = self.client.list_metrics(**params)
            return response.get('Metrics', [])
            
        except ClientError as e:
            logger.error(f"Error listing metrics: {e}")
            raise
    
    def put_metric_data(self, namespace: str, metric_name: str, value: float,
                       unit: str = 'None', dimensions: List[Dict] = None) -> bool:
        """
        Put custom metric data to CloudWatch
        
        Args:
            namespace: Metric namespace
            metric_name: Name of the metric
            value: Metric value
            unit: Unit of measurement
            dimensions: List of dimension dictionaries
        
        Returns:
            True if successful
        """
        try:
            metric_data = {
                'MetricName': metric_name,
                'Value': value,
                'Unit': unit
            }
            
            if dimensions:
                metric_data['Dimensions'] = dimensions
            
            self.client.put_metric_data(
                Namespace=namespace,
                MetricData=[metric_data]
            )
            
            return True
            
        except ClientError as e:
            logger.error(f"Error putting metric data: {e}")
            raise
    
    def create_alarm(self, alarm_name: str, metric_name: str, namespace: str,
                    threshold: float, comparison_operator: str = 'GreaterThanThreshold',
                    evaluation_periods: int = 1, period: int = 300,
                    statistic: str = 'Average', dimensions: List[Dict] = None) -> bool:
        """
        Create a CloudWatch alarm
        
        Args:
            alarm_name: Name of the alarm
            metric_name: Name of the metric to monitor
            namespace: Metric namespace
            threshold: Threshold value
            comparison_operator: Comparison operator
            evaluation_periods: Number of periods to evaluate
            period: Period in seconds
            statistic: Statistic to use
            dimensions: List of dimension dictionaries
        
        Returns:
            True if successful
        """
        try:
            params = {
                'AlarmName': alarm_name,
                'MetricName': metric_name,
                'Namespace': namespace,
                'Statistic': statistic,
                'Period': period,
                'EvaluationPeriods': evaluation_periods,
                'Threshold': threshold,
                'ComparisonOperator': comparison_operator
            }
            
            if dimensions:
                params['Dimensions'] = dimensions
            
            self.client.put_metric_alarm(**params)
            return True
            
        except ClientError as e:
            logger.error(f"Error creating alarm: {e}")
            raise

