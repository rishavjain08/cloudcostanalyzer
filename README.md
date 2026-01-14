# Cloud Cost Analyzer

A comprehensive AWS cloud cost analysis and monitoring application with a Streamlit frontend that provides cost insights, anomaly detection, forecasting, and alerting capabilities.

## Features

- **Cost Analysis**: Retrieve and analyze AWS costs by service, account, and time period
- **Anomaly Detection**: Identify unusual cost patterns using statistical methods (Z-score, Moving Average, Isolation Forest)
- **Cost Forecasting**: Predict future costs using multiple forecasting models (Linear Trend, Moving Average, Exponential Smoothing, ARIMA, Seasonal)
- **CloudWatch Integration**: Monitor billing metrics and custom metrics
- **Email Alerts**: Send cost alerts and anomaly notifications via AWS SES
- **Interactive Streamlit UI**: Beautiful, interactive dashboard for cost analysis
- **RESTful API** (Optional): Flask API for programmatic access

## Project Structure

```
cloudcostanalyzer/
├── api/
│   └── routes.py          # API endpoints
├── aws/
│   ├── cost_explorer.py   # AWS Cost Explorer integration
│   ├── cloudwatch.py      # CloudWatch metrics integration
│   └── ses.py             # SES email notifications
├── models/
│   ├── anomaly_detection.py  # Anomaly detection models
│   └── cost_forecasting.py  # Cost forecasting models
├── streamlit_app.py       # Streamlit frontend application (v1 & v2)
├── dummy_data.py          # Dummy data generator for v1 (demo mode)
├── app.py                 # Flask API application (optional)
├── config.py              # Configuration settings
└── requirements.txt       # Python dependencies
```

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd cloudcostanalyzer
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_REGION=us-east-1
export SES_SENDER_EMAIL=your-verified-ses-email@example.com
export SES_RECIPIENT_EMAIL=recipient@example.com
```

Or create a `.env` file:
```
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
SES_SENDER_EMAIL=your-verified-ses-email@example.com
SES_RECIPIENT_EMAIL=recipient@example.com
FLASK_ENV=development
```

## Usage

### Running the Streamlit Application

```bash
streamlit run streamlit_app.py
```

The application will start on `http://localhost:8501` and open automatically in your browser.

### Two Versions Available

The application supports two modes:

#### v1 - Demo Mode (Dummy Data)
- **No AWS credentials required**
- Uses realistic dummy data that matches AWS API response formats
- Perfect for testing and demonstration purposes
- All features work with simulated data
- Email alerts are simulated (no actual emails sent)

#### v2 - Real AWS Data
- **Requires valid AWS credentials**
- Connects to your actual AWS account
- Prompts for AWS Access Key ID, Secret Access Key, and Region in the sidebar
- Fetches real cost data from AWS Cost Explorer
- Real CloudWatch metrics
- Actual email alerts via AWS SES (if configured)

### Running the Flask API (Optional)

If you need the REST API:

```bash
python app.py
```

The API will start on `http://localhost:5001`

### Streamlit Dashboard

The Streamlit dashboard provides an interactive interface with the following tabs:

1. **Cost Overview**: View daily costs, trends, and service breakdowns
2. **Anomaly Detection**: Detect and visualize cost anomalies
3. **Cost Forecasting**: Predict future costs with multiple models
4. **CloudWatch Metrics**: View billing metrics from CloudWatch
5. **Alerts**: Send email alerts for cost thresholds and anomalies

### Flask API Endpoints (Optional)

#### Health Check
```bash
GET /api/v1/health
```

#### Get Costs
```bash
GET /api/v1/costs?start_date=2024-01-01&end_date=2024-01-31
```

#### Get Costs by Service
```bash
GET /api/v1/costs/by-service?start_date=2024-01-01&end_date=2024-01-31
```

#### Get Costs by Account
```bash
GET /api/v1/costs/by-account?start_date=2024-01-01&end_date=2024-01-31
```

#### Detect Anomalies
```bash
GET /api/v1/anomalies?start_date=2024-01-01&end_date=2024-01-31&method=zscore
```

Methods: `zscore`, `moving_average`, `isolation_forest`

#### Forecast Costs
```bash
GET /api/v1/forecast?start_date=2024-01-01&end_date=2024-01-31&method=linear_trend&horizon=30
```

Methods: `linear_trend`, `moving_average`, `exponential_smoothing`, `arima`, `seasonal`

#### Get CloudWatch Metrics
```bash
GET /api/v1/metrics?days=30
```

#### Send Cost Alert
```bash
POST /api/v1/alerts/send
Content-Type: application/json

{
  "recipient": "user@example.com",
  "cost_data": {
    "cost": 1000.50,
    "start_date": "2024-01-01",
    "end_date": "2024-01-31",
    "currency": "USD"
  },
  "threshold": 1000.00
}
```

#### Send Anomaly Alert
```bash
POST /api/v1/alerts/anomaly
Content-Type: application/json

{
  "recipient": "user@example.com",
  "anomaly_data": {
    "date": "2024-01-15",
    "cost": 5000.00,
    "expected_min": 1000.00,
    "expected_max": 2000.00,
    "deviation": 3.5
  }
}
```

## AWS Setup

### Required IAM Permissions

The application requires the following AWS permissions:

- **Cost Explorer**: `ce:GetCostAndUsage`, `ce:GetCostForecast`
- **CloudWatch**: `cloudwatch:GetMetricStatistics`, `cloudwatch:ListMetrics`, `cloudwatch:PutMetricData`, `cloudwatch:PutMetricAlarm`
- **SES**: `ses:SendEmail`, `ses:VerifyEmailIdentity`, `ses:GetSendQuota`

### SES Email Verification

Before sending emails, verify your sender email address in AWS SES:

1. Go to AWS SES Console
2. Verify the sender email address
3. If in SES Sandbox, also verify recipient addresses

## Configuration

Edit `config.py` to customize:

- Anomaly detection threshold
- Forecast horizon
- Default date ranges
- API settings

## Development

### Running Tests

```bash
# Add test files and run
pytest
```

### Code Style

Follow PEP 8 guidelines. Consider using:
- `black` for code formatting
- `flake8` for linting
- `mypy` for type checking

## License

MIT License

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.

