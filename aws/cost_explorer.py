"""
AWS Cost Explorer integration for retrieving cost and usage data
"""
import boto3
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from botocore.exceptions import ClientError
import logging

logger = logging.getLogger(__name__)

class CostExplorer:
    """Wrapper for AWS Cost Explorer API"""
    
    def __init__(self, aws_access_key_id: str = None, aws_secret_access_key: str = None, 
                 region_name: str = 'us-east-1'):
        """
        Initialize Cost Explorer client
        
        Args:
            aws_access_key_id: AWS access key ID
            aws_secret_access_key: AWS secret access key
            region_name: AWS region
        """
        self.client = boto3.client(
            'ce',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=region_name
        )
    
    def get_cost_and_usage(self, start_date: str, end_date: str, 
                          granularity: str = 'DAILY',
                          metrics: List[str] = None,
                          group_by: List[Dict] = None) -> Dict:
        """
        Get cost and usage data for a date range
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            granularity: DAILY, MONTHLY, or HOURLY
            metrics: List of metrics to retrieve (e.g., ['BlendedCost', 'UnblendedCost'])
            group_by: List of group by dimensions (e.g., [{'Type': 'DIMENSION', 'Key': 'SERVICE'}])
        
        Returns:
            Dictionary containing cost and usage data
        """
        if metrics is None:
            metrics = ['BlendedCost', 'UnblendedCost', 'UsageQuantity']
        
        try:
            params = {
                'TimePeriod': {
                    'Start': start_date,
                    'End': end_date
                },
                'Granularity': granularity,
                'Metrics': metrics
            }
            
            if group_by:
                params['GroupBy'] = group_by
            
            response = self.client.get_cost_and_usage(**params)
            return response
            
        except ClientError as e:
            logger.error(f"Error retrieving cost and usage data: {e}")
            raise
    
    def get_cost_by_service(self, start_date: str, end_date: str) -> List[Dict]:
        """
        Get cost breakdown by AWS service
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
        
        Returns:
            List of dictionaries with service name and cost
        """
        group_by = [{'Type': 'DIMENSION', 'Key': 'SERVICE'}]
        response = self.get_cost_and_usage(
            start_date=start_date,
            end_date=end_date,
            group_by=group_by
        )
        
        results = []
        for result in response.get('ResultsByTime', []):
            for group in result.get('Groups', []):
                service_name = group['Keys'][0] if group['Keys'] else 'Unknown'
                cost = float(group['Metrics']['BlendedCost']['Amount'])
                results.append({
                    'service': service_name,
                    'cost': cost,
                    'currency': group['Metrics']['BlendedCost']['Unit'],
                    'date': result['TimePeriod']['Start']
                })
        
        return results
    
    def get_cost_by_account(self, start_date: str, end_date: str) -> List[Dict]:
        """
        Get cost breakdown by AWS account (for multi-account setups)
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
        
        Returns:
            List of dictionaries with account ID and cost
        """
        group_by = [{'Type': 'DIMENSION', 'Key': 'LINKED_ACCOUNT'}]
        response = self.get_cost_and_usage(
            start_date=start_date,
            end_date=end_date,
            group_by=group_by
        )
        
        results = []
        for result in response.get('ResultsByTime', []):
            for group in result.get('Groups', []):
                account_id = group['Keys'][0] if group['Keys'] else 'Unknown'
                cost = float(group['Metrics']['BlendedCost']['Amount'])
                results.append({
                    'account_id': account_id,
                    'cost': cost,
                    'currency': group['Metrics']['BlendedCost']['Unit'],
                    'date': result['TimePeriod']['Start']
                })
        
        return results
    
    def get_daily_costs(self, start_date: str, end_date: str) -> List[Dict]:
        """
        Get daily cost data
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
        
        Returns:
            List of dictionaries with date and total cost
        """
        response = self.get_cost_and_usage(
            start_date=start_date,
            end_date=end_date,
            granularity='DAILY'
        )
        
        results = []
        for result in response.get('ResultsByTime', []):
            total_cost = float(result['Total']['BlendedCost']['Amount'])
            results.append({
                'date': result['TimePeriod']['Start'],
                'cost': total_cost,
                'currency': result['Total']['BlendedCost']['Unit']
            })
        
        return results
    
    def get_cost_forecast(self, start_date: str, end_date: str) -> Dict:
        """
        Get cost forecast from AWS
        
        Args:
            start_date: Start date for forecast in YYYY-MM-DD format
            end_date: End date for forecast in YYYY-MM-DD format
        
        Returns:
            Dictionary containing forecast data
        """
        try:
            response = self.client.get_cost_forecast(
                TimePeriod={
                    'Start': start_date,
                    'End': end_date
                },
                Metric='BLENDED_COST',
                Granularity='DAILY'
            )
            return response
        except ClientError as e:
            logger.error(f"Error retrieving cost forecast: {e}")
            raise

