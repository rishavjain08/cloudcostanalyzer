"""
API routes for Cloud Cost Analyzer
"""
from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
import logging

from aws.cost_explorer import CostExplorer
from aws.cloudwatch import CloudWatch
from aws.ses import SES
from models.anomaly_detection import AnomalyDetector
from models.cost_forecasting import CostForecaster
from config import Config

logger = logging.getLogger(__name__)

# Create blueprint
api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

# Initialize models (don't require AWS credentials)
anomaly_detector = AnomalyDetector(threshold=Config.ANOMALY_THRESHOLD)
cost_forecaster = CostForecaster(forecast_horizon=Config.FORECAST_HORIZON_DAYS)


def get_aws_credentials():
    """
    Extract AWS credentials from request headers, query parameters, or request body.
    Credentials must be provided by the user, not from environment variables.
    
    Returns:
        tuple: (access_key_id, secret_access_key, region) or (None, None, None) if missing
    """
    # Try to get from headers first (more secure), then query params, then request body
    access_key = (request.headers.get('X-AWS-Access-Key-Id') or 
                  request.args.get('aws_access_key_id'))
    secret_key = (request.headers.get('X-AWS-Secret-Access-Key') or 
                  request.args.get('aws_secret_access_key'))
    region = (request.headers.get('X-AWS-Region') or 
              request.args.get('aws_region'))
    
    # For POST requests, also check request body
    if request.is_json:
        data = request.get_json() or {}
        access_key = access_key or data.get('aws_access_key_id')
        secret_key = secret_key or data.get('aws_secret_access_key')
        region = region or data.get('aws_region')
    
    # Default region if not provided
    if not region:
        region = Config.AWS_REGION
    
    return access_key, secret_key, region


def get_aws_clients():
    """
    Create AWS client instances from request credentials.
    
    Returns:
        tuple: (cost_explorer, cloudwatch, ses) or None if credentials missing
    """
    access_key, secret_key, region = get_aws_credentials()
    
    if not access_key or not secret_key:
        return None, None, None
    
    cost_explorer = CostExplorer(
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=region
    )
    
    cloudwatch = CloudWatch(
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=region
    )
    
    ses = SES(
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=region
    )
    
    return cost_explorer, cloudwatch, ses


@api_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat()
    })


@api_bp.route('/costs', methods=['GET'])
def get_costs():
    """
    Get cost data for a date range
    
    Query parameters:
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        granularity: DAILY, MONTHLY, or HOURLY (default: DAILY)
        aws_access_key_id: AWS Access Key ID (required)
        aws_secret_access_key: AWS Secret Access Key (required)
        aws_region: AWS Region (optional, default: us-east-1)
    
    Headers (alternative to query params):
        X-AWS-Access-Key-Id: AWS Access Key ID
        X-AWS-Secret-Access-Key: AWS Secret Access Key
        X-AWS-Region: AWS Region
    """
    try:
        cost_explorer, _, _ = get_aws_clients()
        if not cost_explorer:
            return jsonify({
                'success': False,
                'error': 'AWS credentials required. Provide aws_access_key_id and aws_secret_access_key as query parameters or headers.'
            }), 400
        
        start_date = request.args.get('start_date', Config.DEFAULT_START_DATE)
        end_date = request.args.get('end_date', Config.DEFAULT_END_DATE)
        granularity = request.args.get('granularity', 'DAILY')
        
        costs = cost_explorer.get_daily_costs(start_date, end_date)
        
        return jsonify({
            'success': True,
            'data': costs,
            'start_date': start_date,
            'end_date': end_date,
            'granularity': granularity,
            'total_cost': sum(c['cost'] for c in costs)
        })
    except Exception as e:
        logger.error(f"Error getting costs: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/costs/by-service', methods=['GET'])
def get_costs_by_service():
    """
    Get cost breakdown by AWS service
    
    Query parameters:
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        aws_access_key_id: AWS Access Key ID (required)
        aws_secret_access_key: AWS Secret Access Key (required)
        aws_region: AWS Region (optional, default: us-east-1)
    """
    try:
        cost_explorer, _, _ = get_aws_clients()
        if not cost_explorer:
            return jsonify({
                'success': False,
                'error': 'AWS credentials required. Provide aws_access_key_id and aws_secret_access_key as query parameters or headers.'
            }), 400
        
        start_date = request.args.get('start_date', Config.DEFAULT_START_DATE)
        end_date = request.args.get('end_date', Config.DEFAULT_END_DATE)
        
        costs = cost_explorer.get_cost_by_service(start_date, end_date)
        
        # Aggregate by service
        service_totals = {}
        for cost in costs:
            service = cost['service']
            if service not in service_totals:
                service_totals[service] = 0
            service_totals[service] += cost['cost']
        
        # Sort by cost
        sorted_services = sorted(
            service_totals.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return jsonify({
            'success': True,
            'data': [
                {'service': service, 'cost': cost}
                for service, cost in sorted_services
            ],
            'start_date': start_date,
            'end_date': end_date
        })
    except Exception as e:
        logger.error(f"Error getting costs by service: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/costs/by-account', methods=['GET'])
def get_costs_by_account():
    """
    Get cost breakdown by AWS account
    
    Query parameters:
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        aws_access_key_id: AWS Access Key ID (required)
        aws_secret_access_key: AWS Secret Access Key (required)
        aws_region: AWS Region (optional, default: us-east-1)
    """
    try:
        cost_explorer, _, _ = get_aws_clients()
        if not cost_explorer:
            return jsonify({
                'success': False,
                'error': 'AWS credentials required. Provide aws_access_key_id and aws_secret_access_key as query parameters or headers.'
            }), 400
        
        start_date = request.args.get('start_date', Config.DEFAULT_START_DATE)
        end_date = request.args.get('end_date', Config.DEFAULT_END_DATE)
        
        costs = cost_explorer.get_cost_by_account(start_date, end_date)
        
        return jsonify({
            'success': True,
            'data': costs,
            'start_date': start_date,
            'end_date': end_date
        })
    except Exception as e:
        logger.error(f"Error getting costs by account: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/anomalies', methods=['GET'])
def detect_anomalies():
    """
    Detect cost anomalies
    
    Query parameters:
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        method: zscore, moving_average, or isolation_forest (default: zscore)
        aws_access_key_id: AWS Access Key ID (required)
        aws_secret_access_key: AWS Secret Access Key (required)
        aws_region: AWS Region (optional, default: us-east-1)
    """
    try:
        cost_explorer, _, _ = get_aws_clients()
        if not cost_explorer:
            return jsonify({
                'success': False,
                'error': 'AWS credentials required. Provide aws_access_key_id and aws_secret_access_key as query parameters or headers.'
            }), 400
        
        start_date = request.args.get('start_date', Config.DEFAULT_START_DATE)
        end_date = request.args.get('end_date', Config.DEFAULT_END_DATE)
        method = request.args.get('method', 'zscore')
        
        # Get cost data
        cost_data = cost_explorer.get_daily_costs(start_date, end_date)
        
        if not cost_data:
            return jsonify({
                'success': True,
                'data': [],
                'summary': {}
            })
        
        # Detect anomalies based on method
        if method == 'moving_average':
            anomalies = anomaly_detector.detect_anomalies_moving_average(cost_data)
        elif method == 'isolation_forest':
            anomalies = anomaly_detector.detect_anomalies_isolation_forest(cost_data)
        else:
            anomalies = anomaly_detector.detect_anomalies_zscore(cost_data)
        
        # Get summary
        summary = anomaly_detector.get_anomaly_summary(anomalies)
        
        return jsonify({
            'success': True,
            'data': anomalies,
            'summary': summary,
            'method': method
        })
    except Exception as e:
        logger.error(f"Error detecting anomalies: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/forecast', methods=['GET'])
def forecast_costs():
    """
    Forecast future costs
    
    Query parameters:
        start_date: Start date for training data (YYYY-MM-DD)
        end_date: End date for training data (YYYY-MM-DD)
        method: linear_trend, moving_average, exponential_smoothing, arima, or seasonal (default: linear_trend)
        horizon: Number of days to forecast (default: 30)
        aws_access_key_id: AWS Access Key ID (required)
        aws_secret_access_key: AWS Secret Access Key (required)
        aws_region: AWS Region (optional, default: us-east-1)
    """
    try:
        cost_explorer, _, _ = get_aws_clients()
        if not cost_explorer:
            return jsonify({
                'success': False,
                'error': 'AWS credentials required. Provide aws_access_key_id and aws_secret_access_key as query parameters or headers.'
            }), 400
        
        start_date = request.args.get('start_date', Config.DEFAULT_START_DATE)
        end_date = request.args.get('end_date', Config.DEFAULT_END_DATE)
        method = request.args.get('method', 'linear_trend')
        horizon = int(request.args.get('horizon', Config.FORECAST_HORIZON_DAYS))
        
        # Update forecaster horizon
        cost_forecaster.forecast_horizon = horizon
        
        # Get historical cost data
        cost_data = cost_explorer.get_daily_costs(start_date, end_date)
        
        if not cost_data:
            return jsonify({
                'success': False,
                'error': 'No historical data available'
            }), 400
        
        # Generate forecast based on method
        if method == 'moving_average':
            forecasts = cost_forecaster.forecast_moving_average(cost_data)
        elif method == 'exponential_smoothing':
            forecasts = cost_forecaster.forecast_exponential_smoothing(cost_data)
        elif method == 'arima':
            forecasts = cost_forecaster.forecast_arima(cost_data)
        elif method == 'seasonal':
            forecasts = cost_forecaster.forecast_with_seasonality(cost_data)
        else:
            forecasts = cost_forecaster.forecast_linear_trend(cost_data)
        
        # Get summary
        summary = cost_forecaster.get_forecast_summary(forecasts)
        
        return jsonify({
            'success': True,
            'data': forecasts,
            'summary': summary,
            'method': method,
            'training_period': {
                'start_date': start_date,
                'end_date': end_date
            }
        })
    except Exception as e:
        logger.error(f"Error forecasting costs: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/metrics', methods=['GET'])
def get_metrics():
    """
    Get CloudWatch billing metrics
    
    Query parameters:
        days: Number of days to retrieve (default: 30)
        aws_access_key_id: AWS Access Key ID (required)
        aws_secret_access_key: AWS Secret Access Key (required)
        aws_region: AWS Region (optional, default: us-east-1)
    """
    try:
        _, cloudwatch, _ = get_aws_clients()
        if not cloudwatch:
            return jsonify({
                'success': False,
                'error': 'AWS credentials required. Provide aws_access_key_id and aws_secret_access_key as query parameters or headers.'
            }), 400
        
        days = int(request.args.get('days', 30))
        start_time = datetime.utcnow() - timedelta(days=days)
        end_time = datetime.utcnow()
        
        metrics = cloudwatch.get_billing_metrics(start_time, end_time)
        
        return jsonify({
            'success': True,
            'data': metrics,
            'period_days': days
        })
    except Exception as e:
        logger.error(f"Error getting metrics: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/alerts/send', methods=['POST'])
def send_alert():
    """
    Send cost alert email
    
    Request body:
        recipient: Email address (required)
        cost_data: Cost data dictionary
        threshold: Optional threshold value
        aws_access_key_id: AWS Access Key ID (required)
        aws_secret_access_key: AWS Secret Access Key (required)
        aws_region: AWS Region (optional, default: us-east-1)
        ses_sender_email: SES sender email (required)
    """
    try:
        _, _, ses = get_aws_clients()
        if not ses:
            return jsonify({
                'success': False,
                'error': 'AWS credentials required. Provide aws_access_key_id and aws_secret_access_key in request body or headers.'
            }), 400
        
        data = request.get_json()
        recipient = data.get('recipient')
        cost_data = data.get('cost_data', {})
        threshold = data.get('threshold')
        sender = data.get('ses_sender_email', Config.SES_SENDER_EMAIL)
        
        if not recipient:
            return jsonify({
                'success': False,
                'error': 'Recipient email address required'
            }), 400
        
        if not sender:
            return jsonify({
                'success': False,
                'error': 'SES sender email address required (ses_sender_email)'
            }), 400
        
        result = ses.send_cost_alert(
            recipient=recipient,
            cost_data=cost_data,
            threshold=threshold,
            sender=sender
        )
        
        return jsonify({
            'success': True,
            'message_id': result['message_id']
        })
    except Exception as e:
        logger.error(f"Error sending alert: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_bp.route('/alerts/anomaly', methods=['POST'])
def send_anomaly_alert():
    """
    Send anomaly detection alert email
    
    Request body:
        recipient: Email address (required)
        anomaly_data: Anomaly data dictionary
        aws_access_key_id: AWS Access Key ID (required)
        aws_secret_access_key: AWS Secret Access Key (required)
        aws_region: AWS Region (optional, default: us-east-1)
        ses_sender_email: SES sender email (required)
    """
    try:
        _, _, ses = get_aws_clients()
        if not ses:
            return jsonify({
                'success': False,
                'error': 'AWS credentials required. Provide aws_access_key_id and aws_secret_access_key in request body or headers.'
            }), 400
        
        data = request.get_json()
        recipient = data.get('recipient')
        anomaly_data = data.get('anomaly_data', {})
        sender = data.get('ses_sender_email', Config.SES_SENDER_EMAIL)
        
        if not recipient:
            return jsonify({
                'success': False,
                'error': 'Recipient email address required'
            }), 400
        
        if not sender:
            return jsonify({
                'success': False,
                'error': 'SES sender email address required (ses_sender_email)'
            }), 400
        
        result = ses.send_anomaly_alert(
            recipient=recipient,
            anomaly_data=anomaly_data,
            sender=sender
        )
        
        return jsonify({
            'success': True,
            'message_id': result['message_id']
        })
    except Exception as e:
        logger.error(f"Error sending anomaly alert: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

