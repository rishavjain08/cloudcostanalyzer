"""
Configuration settings for Cloud Cost Analyzer
"""
import os
from datetime import datetime, timedelta

# Load environment variables from .env file if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv is optional

class Config:
    """Base configuration"""
    # AWS Credentials - Must be provided by user input, not environment variables
    AWS_ACCESS_KEY_ID = ''  # User must provide via UI/API
    AWS_SECRET_ACCESS_KEY = ''  # User must provide via UI/API
    AWS_REGION = 'us-east-1'  # Default region, can be overridden by user
    
    # AWS Service Endpoints
    COST_EXPLORER_REGION = os.getenv('COST_EXPLORER_REGION', 'us-east-1')
    
    # SES Configuration
    SES_SENDER_EMAIL = os.getenv('SES_SENDER_EMAIL', '')
    SES_RECIPIENT_EMAIL = os.getenv('SES_RECIPIENT_EMAIL', '')
    
    # Application Settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # Cost Analysis Settings
    DEFAULT_START_DATE = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
    DEFAULT_END_DATE = datetime.now().strftime('%Y-%m-%d')
    
    # Anomaly Detection Settings
    ANOMALY_THRESHOLD = float(os.getenv('ANOMALY_THRESHOLD', '2.0'))  # Standard deviations
    ANOMALY_LOOKBACK_DAYS = int(os.getenv('ANOMALY_LOOKBACK_DAYS', '90'))
    
    # Forecasting Settings
    FORECAST_HORIZON_DAYS = int(os.getenv('FORECAST_HORIZON_DAYS', '30'))
    FORECAST_TRAINING_DAYS = int(os.getenv('FORECAST_TRAINING_DAYS', '90'))
    
    # CloudWatch Settings
    CLOUDWATCH_METRIC_NAMESPACE = 'AWS/Billing'
    CLOUDWATCH_METRIC_NAME = 'EstimatedCharges'
    
    # API Settings
    API_PREFIX = '/api/v1'
    MAX_RESULTS_PER_PAGE = 100

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False

class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    DEBUG = True

# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

