"""
Streamlit frontend for Cloud Cost Analyzer
Supports v1 (dummy data) and v2 (real AWS data)
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import logging

from aws.cost_explorer import CostExplorer
from aws.cloudwatch import CloudWatch
from aws.ses import SES
from models.anomaly_detection import AnomalyDetector
from models.cost_forecasting import CostForecaster
from config import Config
from dummy_data import DummyCostExplorer, DummyCloudWatch, DummySES

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="Cloud Cost Analyzer",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'cost_explorer' not in st.session_state:
    st.session_state.cost_explorer = None
if 'cloudwatch' not in st.session_state:
    st.session_state.cloudwatch = None
if 'ses' not in st.session_state:
    st.session_state.ses = None
if 'app_version' not in st.session_state:
    st.session_state.app_version = 'v1'
if 'aws_credentials_set' not in st.session_state:
    st.session_state.aws_credentials_set = False

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .version-badge {
        padding: 0.5rem 1rem;
        border-radius: 0.5rem;
        display: inline-block;
        margin-bottom: 1rem;
    }
    .v1-badge {
        background-color: #e3f2fd;
        color: #1976d2;
    }
    .v2-badge {
        background-color: #fff3e0;
        color: #f57c00;
    }
    </style>
""", unsafe_allow_html=True)


def initialize_dummy_clients():
    """Initialize dummy clients for v1 (demo mode)"""
    st.session_state.cost_explorer = DummyCostExplorer()
    st.session_state.cloudwatch = DummyCloudWatch()
    st.session_state.ses = DummySES()
    st.session_state.app_version = 'v1'
    st.session_state.aws_credentials_set = True

def clear_clients():
    """Clear all clients (used when switching to v2)"""
    st.session_state.cost_explorer = None
    st.session_state.cloudwatch = None
    st.session_state.ses = None
    st.session_state.aws_credentials_set = False


def initialize_aws_clients(access_key: str, secret_key: str, region: str):
    """Initialize real AWS clients for v2"""
    try:
        st.session_state.cost_explorer = CostExplorer(
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region
        )
        
        st.session_state.cloudwatch = CloudWatch(
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region
        )
        
        st.session_state.ses = SES(
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region
        )
        
        st.session_state.app_version = 'v2'
        st.session_state.aws_credentials_set = True
        return True
    except Exception as e:
        st.error(f"Error initializing AWS clients: {e}")
        return False


def render_cost_overview_tab(start_date, end_date):
    """Render cost overview tab"""
    st.header("Cost Overview")
    
    try:
        with st.spinner("Fetching cost data..."):
            start_str = start_date.strftime('%Y-%m-%d')
            end_str = end_date.strftime('%Y-%m-%d')
            
            # Get daily costs
            daily_costs = st.session_state.cost_explorer.get_daily_costs(start_str, end_str)
            
            if daily_costs:
                df_costs = pd.DataFrame(daily_costs)
                df_costs['date'] = pd.to_datetime(df_costs['date'])
                
                # Metrics
                col1, col2, col3, col4 = st.columns(4)
                total_cost = df_costs['cost'].sum()
                avg_daily = df_costs['cost'].mean()
                max_daily = df_costs['cost'].max()
                min_daily = df_costs['cost'].min()
                
                with col1:
                    st.metric("Total Cost", f"${total_cost:,.2f}")
                with col2:
                    st.metric("Average Daily", f"${avg_daily:,.2f}")
                with col3:
                    st.metric("Max Daily", f"${max_daily:,.2f}")
                with col4:
                    st.metric("Min Daily", f"${min_daily:,.2f}")
                
                # Cost trend chart
                fig = px.line(
                    df_costs,
                    x='date',
                    y='cost',
                    title='Daily Cost Trend',
                    labels={'cost': 'Cost ($)', 'date': 'Date'}
                )
                fig.update_traces(line_color='#1f77b4', line_width=2)
                st.plotly_chart(fig, use_container_width=True)
                
                # Cost by service
                st.subheader("Cost by Service")
                with st.spinner("Fetching service costs..."):
                    service_costs = st.session_state.cost_explorer.get_cost_by_service(start_str, end_str)
                    
                    if service_costs:
                        # Aggregate by service
                        service_df = pd.DataFrame(service_costs)
                        service_totals = service_df.groupby('service')['cost'].sum().sort_values(ascending=False)
                        
                        # Top services chart
                        top_n = st.slider("Show top N services", 5, 20, 10, key='service_slider')
                        top_services = service_totals.head(top_n)
                        
                        fig_bar = px.bar(
                            x=top_services.values,
                            y=top_services.index,
                            orientation='h',
                            title=f'Top {top_n} Services by Cost',
                            labels={'x': 'Cost ($)', 'y': 'Service'}
                        )
                        fig_bar.update_layout(yaxis={'categoryorder': 'total ascending'})
                        st.plotly_chart(fig_bar, use_container_width=True)
                        
                        # Service breakdown table
                        st.subheader("Service Breakdown")
                        service_table = pd.DataFrame({
                            'Service': top_services.index,
                            'Total Cost': top_services.values,
                            'Percentage': (top_services.values / total_cost * 100).round(2)
                        })
                        st.dataframe(service_table, use_container_width=True)
            else:
                st.info("No cost data available for the selected date range.")
                
    except Exception as e:
        st.error(f"Error fetching cost data: {e}")
        logger.error(f"Error in cost overview: {e}", exc_info=True)


def render_anomaly_detection_tab(start_date, end_date, anomaly_threshold, anomaly_method):
    """Render anomaly detection tab"""
    st.header("Anomaly Detection")
    
    try:
        with st.spinner("Detecting anomalies..."):
            start_str = start_date.strftime('%Y-%m-%d')
            end_str = end_date.strftime('%Y-%m-%d')
            
            # Get cost data
            cost_data = st.session_state.cost_explorer.get_daily_costs(start_str, end_str)
            
            if cost_data:
                # Initialize detector
                detector = AnomalyDetector(threshold=anomaly_threshold)
                
                # Detect anomalies
                if anomaly_method == "moving_average":
                    anomalies = detector.detect_anomalies_moving_average(cost_data)
                elif anomaly_method == "isolation_forest":
                    anomalies = detector.detect_anomalies_isolation_forest(cost_data)
                else:
                    anomalies = detector.detect_anomalies_zscore(cost_data)
                
                # Display summary
                summary = detector.get_anomaly_summary(anomalies)
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Anomalies", summary['total_anomalies'])
                with col2:
                    st.metric("Total Anomaly Cost", f"${summary['total_anomaly_cost']:,.2f}")
                with col3:
                    st.metric("Avg Deviation", f"{summary['average_deviation']:.2f}σ")
                
                if anomalies:
                    # Anomalies chart
                    df_all = pd.DataFrame(cost_data)
                    df_all['date'] = pd.to_datetime(df_all['date'])
                    df_anomalies = pd.DataFrame(anomalies)
                    df_anomalies['date'] = pd.to_datetime(df_anomalies['date'])
                    
                    fig = go.Figure()
                    
                    # Normal costs
                    fig.add_trace(go.Scatter(
                        x=df_all['date'],
                        y=df_all['cost'],
                        mode='lines',
                        name='Normal Costs',
                        line=dict(color='#1f77b4', width=2)
                    ))
                    
                    # Anomalies
                    fig.add_trace(go.Scatter(
                        x=df_anomalies['date'],
                        y=df_anomalies['cost'],
                        mode='markers',
                        name='Anomalies',
                        marker=dict(color='red', size=10, symbol='x')
                    ))
                    
                    fig.update_layout(
                        title='Cost Trend with Anomalies',
                        xaxis_title='Date',
                        yaxis_title='Cost ($)',
                        hovermode='x unified'
                    )
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Anomalies table
                    st.subheader("Detected Anomalies")
                    anomalies_df = pd.DataFrame(anomalies)
                    st.dataframe(anomalies_df[['date', 'cost', 'deviation', 'expected_min', 'expected_max']], use_container_width=True)
                    
                    # Send alert button (only for v2)
                    if st.session_state.app_version == 'v2':
                        if st.button("📧 Send Anomaly Alert", type="primary", key='anomaly_alert'):
                            if Config.SES_SENDER_EMAIL and Config.SES_RECIPIENT_EMAIL:
                                try:
                                    for anomaly in anomalies[:5]:
                                        st.session_state.ses.send_anomaly_alert(
                                            recipient=Config.SES_RECIPIENT_EMAIL,
                                            anomaly_data=anomaly,
                                            sender=Config.SES_SENDER_EMAIL
                                        )
                                    st.success(f"✅ Alert sent for {min(len(anomalies), 5)} anomalies!")
                                except Exception as e:
                                    st.error(f"Error sending alert: {e}")
                            else:
                                st.warning("SES email not configured")
                    else:
                        if st.button("📧 Simulate Anomaly Alert", type="secondary", key='sim_anomaly_alert'):
                            result = st.session_state.ses.send_anomaly_alert(
                                recipient="demo@example.com",
                                anomaly_data=anomalies[0],
                                sender="demo@example.com"
                            )
                            st.info(f"ℹ️ Demo mode: Alert simulated (Message ID: {result['message_id']})")
                else:
                    st.success("✅ No anomalies detected!")
            else:
                st.info("No cost data available for anomaly detection.")
                
    except Exception as e:
        st.error(f"Error detecting anomalies: {e}")
        logger.error(f"Error in anomaly detection: {e}", exc_info=True)


def render_forecasting_tab(start_date, end_date, forecast_horizon, forecast_method):
    """Render cost forecasting tab"""
    st.header("Cost Forecasting")
    
    try:
        with st.spinner("Generating forecast..."):
            start_str = start_date.strftime('%Y-%m-%d')
            end_str = end_date.strftime('%Y-%m-%d')
            
            # Get historical data
            cost_data = st.session_state.cost_explorer.get_daily_costs(start_str, end_str)
            
            if cost_data:
                # Initialize forecaster
                forecaster = CostForecaster(forecast_horizon=forecast_horizon)
                
                # Generate forecast
                if forecast_method == "moving_average":
                    forecasts = forecaster.forecast_moving_average(cost_data)
                elif forecast_method == "exponential_smoothing":
                    forecasts = forecaster.forecast_exponential_smoothing(cost_data)
                elif forecast_method == "arima":
                    forecasts = forecaster.forecast_arima(cost_data)
                elif forecast_method == "seasonal":
                    forecasts = forecaster.forecast_with_seasonality(cost_data)
                else:
                    forecasts = forecaster.forecast_linear_trend(cost_data)
                
                # Get summary
                summary = forecaster.get_forecast_summary(forecasts)
                
                # Display metrics
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Forecasted Cost", f"${summary['total_forecasted_cost']:,.2f}")
                with col2:
                    st.metric("Avg Daily Forecast", f"${summary['average_daily_cost']:,.2f}")
                with col3:
                    st.metric("Forecast Period", f"{summary['forecast_period_days']} days")
                
                # Forecast chart
                df_historical = pd.DataFrame(cost_data)
                df_historical['date'] = pd.to_datetime(df_historical['date'])
                df_forecast = pd.DataFrame(forecasts)
                df_forecast['date'] = pd.to_datetime(df_forecast['date'])
                
                fig = go.Figure()
                
                # Historical data
                fig.add_trace(go.Scatter(
                    x=df_historical['date'],
                    y=df_historical['cost'],
                    mode='lines',
                    name='Historical Costs',
                    line=dict(color='#1f77b4', width=2)
                ))
                
                # Forecast
                fig.add_trace(go.Scatter(
                    x=df_forecast['date'],
                    y=df_forecast['forecasted_cost'],
                    mode='lines',
                    name='Forecast',
                    line=dict(color='orange', width=2, dash='dash')
                ))
                
                fig.update_layout(
                    title=f'Cost Forecast ({forecast_method})',
                    xaxis_title='Date',
                    yaxis_title='Cost ($)',
                    hovermode='x unified'
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Forecast table
                st.subheader("Forecast Details")
                forecast_df = pd.DataFrame(forecasts)
                st.dataframe(forecast_df, use_container_width=True)
            else:
                st.info("No historical data available for forecasting.")
                
    except Exception as e:
        st.error(f"Error generating forecast: {e}")
        logger.error(f"Error in forecasting: {e}", exc_info=True)


def render_cloudwatch_tab(days):
    """Render CloudWatch metrics tab"""
    st.header("CloudWatch Metrics")
    
    try:
        with st.spinner("Fetching CloudWatch metrics..."):
            start_time = datetime.utcnow() - timedelta(days=days)
            end_time = datetime.utcnow()
            
            metrics = st.session_state.cloudwatch.get_billing_metrics(start_time, end_time)
            
            if metrics:
                df_metrics = pd.DataFrame(metrics)
                df_metrics['timestamp'] = pd.to_datetime(df_metrics['timestamp'])
                
                # Metrics chart
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=df_metrics['timestamp'],
                    y=df_metrics['maximum'],
                    mode='lines',
                    name='Maximum Charges',
                    line=dict(color='#1f77b4', width=2)
                ))
                fig.add_trace(go.Scatter(
                    x=df_metrics['timestamp'],
                    y=df_metrics['average'],
                    mode='lines',
                    name='Average Charges',
                    line=dict(color='green', width=2)
                ))
                
                fig.update_layout(
                    title='CloudWatch Billing Metrics',
                    xaxis_title='Date',
                    yaxis_title='Estimated Charges ($)',
                    hovermode='x unified'
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Metrics table
                st.dataframe(df_metrics, use_container_width=True)
            else:
                st.info("No CloudWatch metrics available.")
                
    except Exception as e:
        st.error(f"Error fetching CloudWatch metrics: {e}")
        logger.error(f"Error in CloudWatch metrics: {e}", exc_info=True)


def render_alerts_tab(start_date, end_date):
    """Render alerts tab"""
    st.header("Email Alerts")
    
    st.subheader("Send Cost Alert")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.session_state.app_version == 'v2':
            recipient = st.text_input("Recipient Email", value=Config.SES_RECIPIENT_EMAIL or "")
        else:
            recipient = st.text_input("Recipient Email", value="demo@example.com", disabled=True)
            st.caption("Demo mode: Email sending is simulated")
    with col2:
        threshold = st.number_input("Cost Threshold ($)", min_value=0.0, value=1000.0, step=100.0)
    
    if st.button("📧 Send Cost Alert", type="primary", key='cost_alert'):
        if recipient:
            try:
                start_str = start_date.strftime('%Y-%m-%d')
                end_str = end_date.strftime('%Y-%m-%d')
                
                # Get current cost
                costs = st.session_state.cost_explorer.get_daily_costs(start_str, end_str)
                total_cost = sum(c['cost'] for c in costs) if costs else 0
                
                # Get service breakdown
                service_costs = st.session_state.cost_explorer.get_cost_by_service(start_str, end_str)
                
                cost_data = {
                    'cost': total_cost,
                    'start_date': start_str,
                    'end_date': end_str,
                    'currency': 'USD',
                    'services': service_costs[:10] if service_costs else []
                }
                
                sender = Config.SES_SENDER_EMAIL if st.session_state.app_version == 'v2' else "demo@example.com"
                
                result = st.session_state.ses.send_cost_alert(
                    recipient=recipient,
                    cost_data=cost_data,
                    threshold=threshold if total_cost > threshold else None,
                    sender=sender
                )
                
                if st.session_state.app_version == 'v2':
                    st.success(f"✅ Alert sent! Message ID: {result['message_id']}")
                else:
                    st.info(f"ℹ️ Demo mode: Alert simulated (Message ID: {result['message_id']})")
            except Exception as e:
                st.error(f"Error sending alert: {e}")
        else:
            st.warning("Please enter recipient email")


def main():
    """Main Streamlit application"""
    st.markdown('<h1 class="main-header">💰 Cloud Cost Analyzer</h1>', unsafe_allow_html=True)
    
    # Version selection at the top
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        version = st.radio(
            "Select Version",
            ["v1 - Demo Mode (Dummy Data)", "v2 - Real AWS Data"],
            horizontal=True,
            key='version_selector'
        )
        
        if version.startswith("v1"):
            st.session_state.app_version = 'v1'
            st.info("🔵 **v1 - Demo Mode**: Using dummy data to demonstrate functionality")
            # Initialize dummy clients if not already set or if switching from v2
            if (not st.session_state.aws_credentials_set or 
                st.session_state.cost_explorer is None or
                (st.session_state.cost_explorer is not None and 
                 type(st.session_state.cost_explorer).__name__ != 'DummyCostExplorer')):
                initialize_dummy_clients()
        else:
            st.session_state.app_version = 'v2'
            st.warning("🟠 **v2 - Real AWS Data**: Requires valid AWS credentials")
            # Clear dummy clients when switching to v2
            if (st.session_state.cost_explorer is not None and 
                type(st.session_state.cost_explorer).__name__ == 'DummyCostExplorer'):
                clear_clients()
    
    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # AWS Credentials (v2 only)
        if st.session_state.app_version == 'v2':
            st.subheader("🔑 AWS Credentials")
            access_key = st.text_input("AWS Access Key ID", type="default", key='access_key')
            secret_key = st.text_input("AWS Secret Access Key", type="password", key='secret_key')
            region = st.selectbox(
                "AWS Region",
                ["us-east-1", "us-east-2", "us-west-1", "us-west-2", "eu-west-1", "eu-central-1", "ap-south-1"],
                index=0,
                key='region'
            )
            
            if st.button("🔌 Connect to AWS", type="primary", key='connect_aws'):
                if access_key and secret_key:
                    with st.spinner("Connecting to AWS..."):
                        if initialize_aws_clients(access_key, secret_key, region):
                            st.success("✅ Connected to AWS!")
                        else:
                            st.error("❌ Failed to connect to AWS")
                else:
                    st.error("Please enter AWS credentials")
            
            if st.session_state.aws_credentials_set and st.session_state.app_version == 'v2':
                st.success("✅ AWS Connected")
        else:
            st.info("ℹ️ Demo mode active - using dummy data")
            if st.button("🔄 Initialize Demo Data", key='init_demo'):
                initialize_dummy_clients()
                st.success("✅ Demo data initialized!")
        
        # Date range selection
        st.subheader("Date Range")
        default_start = datetime.now() - timedelta(days=30)
        default_end = datetime.now()
        
        start_date = st.date_input(
            "Start Date",
            value=default_start,
            max_value=datetime.now(),
            key='start_date'
        )
        
        end_date = st.date_input(
            "End Date",
            value=default_end,
            max_value=datetime.now(),
            min_value=start_date,
            key='end_date'
        )
        
        # Anomaly detection settings
        st.subheader("Anomaly Detection")
        anomaly_threshold = st.slider(
            "Threshold (Standard Deviations)",
            min_value=1.0,
            max_value=5.0,
            value=Config.ANOMALY_THRESHOLD,
            step=0.1,
            key='anomaly_threshold'
        )
        anomaly_method = st.selectbox(
            "Detection Method",
            ["zscore", "moving_average", "isolation_forest"],
            index=0,
            key='anomaly_method'
        )
        
        # Forecasting settings
        st.subheader("Forecasting")
        forecast_horizon = st.slider(
            "Forecast Horizon (Days)",
            min_value=7,
            max_value=90,
            value=Config.FORECAST_HORIZON_DAYS,
            step=7,
            key='forecast_horizon'
        )
        forecast_method = st.selectbox(
            "Forecast Method",
            ["linear_trend", "moving_average", "exponential_smoothing", "arima", "seasonal"],
            index=0,
            key='forecast_method'
        )
    
    # Check if clients are initialized
    if not st.session_state.aws_credentials_set:
        if st.session_state.app_version == 'v2':
            st.warning("⚠️ Please configure AWS credentials in the sidebar and click 'Connect to AWS' to view data.")
            return
        else:
            # For v1, auto-initialize if not set
            if st.session_state.cost_explorer is None:
                initialize_dummy_clients()
    
    # Additional check for v2: ensure we're not using dummy clients
    if st.session_state.app_version == 'v2':
        if st.session_state.cost_explorer is not None:
            # Check if dummy clients are being used (shouldn't happen, but safety check)
            if type(st.session_state.cost_explorer).__name__ == 'DummyCostExplorer':
                clear_clients()
                st.warning("⚠️ Please configure AWS credentials in the sidebar and click 'Connect to AWS' to view data.")
                return
    
    # Main content tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Cost Overview",
        "🔍 Anomaly Detection",
        "📈 Cost Forecasting",
        "☁️ CloudWatch Metrics",
        "📧 Alerts"
    ])
    
    # Render tabs
    with tab1:
        render_cost_overview_tab(start_date, end_date)
    
    with tab2:
        render_anomaly_detection_tab(start_date, end_date, anomaly_threshold, anomaly_method)
    
    with tab3:
        render_forecasting_tab(start_date, end_date, forecast_horizon, forecast_method)
    
    with tab4:
        days = st.slider("Days to retrieve", 7, 90, 30, key='cw_days')
        render_cloudwatch_tab(days)
    
    with tab5:
        render_alerts_tab(start_date, end_date)


if __name__ == "__main__":
    main()
