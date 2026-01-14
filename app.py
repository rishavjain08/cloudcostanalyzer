"""
Main Flask application for Cloud Cost Analyzer
"""
from flask import Flask, jsonify
import logging
import os

from config import config
from api.routes import api_bp

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_app(config_name=None):
    """
    Create and configure Flask application
    
    Args:
        config_name: Configuration environment name (development, production, testing)
    
    Returns:
        Flask application instance
    """
    app = Flask(__name__)
    
    # Load configuration
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'default')
    
    app.config.from_object(config[config_name])
    
    # Register blueprints
    app.register_blueprint(api_bp)
    
    # Root endpoint
    @app.route('/')
    def index():
        return jsonify({
            'name': 'Cloud Cost Analyzer',
            'version': '1.0.0',
            'status': 'running',
            'endpoints': {
                'health': '/api/v1/health',
                'costs': '/api/v1/costs',
                'costs_by_service': '/api/v1/costs/by-service',
                'costs_by_account': '/api/v1/costs/by-account',
                'anomalies': '/api/v1/anomalies',
                'forecast': '/api/v1/forecast',
                'metrics': '/api/v1/metrics',
                'send_alert': '/api/v1/alerts/send',
                'anomaly_alert': '/api/v1/alerts/anomaly'
            }
        })
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'success': False,
            'error': 'Endpoint not found'
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500
    
    logger.info(f"Application created with config: {config_name}")
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(
        host=os.getenv('HOST', '0.0.0.0'),
        port=int(os.getenv('PORT', 5002)),
        debug=app.config['DEBUG']
    )

