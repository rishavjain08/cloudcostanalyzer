"""
AWS SES (Simple Email Service) integration for sending notifications
"""
import boto3
from typing import List, Dict, Optional
from botocore.exceptions import ClientError
import logging

logger = logging.getLogger(__name__)

class SES:
    """Wrapper for AWS SES API"""
    
    def __init__(self, aws_access_key_id: str = None, aws_secret_access_key: str = None,
                 region_name: str = 'us-east-1'):
        """
        Initialize SES client
        
        Args:
            aws_access_key_id: AWS access key ID
            aws_secret_access_key: AWS secret access key
            region_name: AWS region
        """
        self.client = boto3.client(
            'ses',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=region_name
        )
    
    def send_email(self, subject: str, body: str, recipient: str,
                   sender: str = None, body_html: str = None) -> Dict:
        """
        Send an email via SES
        
        Args:
            subject: Email subject
            body: Plain text email body
            recipient: Recipient email address
            sender: Sender email address (must be verified in SES)
            body_html: Optional HTML email body
        
        Returns:
            Dictionary with message ID
        """
        if sender is None:
            raise ValueError("Sender email address is required")
        
        try:
            destination = {
                'ToAddresses': [recipient]
            }
            
            message = {
                'Subject': {
                    'Data': subject,
                    'Charset': 'UTF-8'
                },
                'Body': {
                    'Text': {
                        'Data': body,
                        'Charset': 'UTF-8'
                    }
                }
            }
            
            if body_html:
                message['Body']['Html'] = {
                    'Data': body_html,
                    'Charset': 'UTF-8'
                }
            
            response = self.client.send_email(
                Source=sender,
                Destination=destination,
                Message=message
            )
            
            return {
                'message_id': response['MessageId'],
                'status': 'success'
            }
            
        except ClientError as e:
            logger.error(f"Error sending email: {e}")
            raise
    
    def send_cost_alert(self, recipient: str, cost_data: Dict,
                       threshold: float = None, sender: str = None) -> Dict:
        """
        Send a cost alert email
        
        Args:
            recipient: Recipient email address
            cost_data: Dictionary containing cost information
            threshold: Optional threshold that was exceeded
            sender: Sender email address
        
        Returns:
            Dictionary with message ID
        """
        subject = "AWS Cost Alert"
        
        if threshold:
            subject = f"AWS Cost Alert: Threshold Exceeded (${threshold:,.2f})"
        
        body = f"""
AWS Cost Alert Notification

Current Cost: ${cost_data.get('cost', 0):,.2f}
Period: {cost_data.get('start_date', 'N/A')} to {cost_data.get('end_date', 'N/A')}
Currency: {cost_data.get('currency', 'USD')}

"""
        
        if 'services' in cost_data:
            body += "Top Services by Cost:\n"
            for service in cost_data['services'][:10]:
                body += f"  - {service.get('service', 'Unknown')}: ${service.get('cost', 0):,.2f}\n"
        
        if threshold:
            body += f"\n⚠️  Warning: Cost has exceeded the threshold of ${threshold:,.2f}"
        
        body_html = f"""
<html>
<head></head>
<body>
    <h2>AWS Cost Alert Notification</h2>
    <p><strong>Current Cost:</strong> ${cost_data.get('cost', 0):,.2f}</p>
    <p><strong>Period:</strong> {cost_data.get('start_date', 'N/A')} to {cost_data.get('end_date', 'N/A')}</p>
    <p><strong>Currency:</strong> {cost_data.get('currency', 'USD')}</p>
"""
        
        if 'services' in cost_data:
            body_html += "<h3>Top Services by Cost:</h3><ul>"
            for service in cost_data['services'][:10]:
                body_html += f"<li>{service.get('service', 'Unknown')}: ${service.get('cost', 0):,.2f}</li>"
            body_html += "</ul>"
        
        if threshold:
            body_html += f"<p style='color: red;'><strong>⚠️ Warning:</strong> Cost has exceeded the threshold of ${threshold:,.2f}</p>"
        
        body_html += "</body></html>"
        
        return self.send_email(
            subject=subject,
            body=body,
            recipient=recipient,
            sender=sender,
            body_html=body_html
        )
    
    def send_anomaly_alert(self, recipient: str, anomaly_data: Dict,
                          sender: str = None) -> Dict:
        """
        Send an anomaly detection alert email
        
        Args:
            recipient: Recipient email address
            anomaly_data: Dictionary containing anomaly information
            sender: Sender email address
        
        Returns:
            Dictionary with message ID
        """
        subject = f"AWS Cost Anomaly Detected: ${anomaly_data.get('cost', 0):,.2f}"
        
        body = f"""
AWS Cost Anomaly Alert

An unusual cost pattern has been detected:

Date: {anomaly_data.get('date', 'N/A')}
Detected Cost: ${anomaly_data.get('cost', 0):,.2f}
Expected Range: ${anomaly_data.get('expected_min', 0):,.2f} - ${anomaly_data.get('expected_max', 0):,.2f}
Deviation: {anomaly_data.get('deviation', 0):.2f} standard deviations

Service: {anomaly_data.get('service', 'All Services')}
Account: {anomaly_data.get('account_id', 'N/A')}

Please review this cost spike immediately.
"""
        
        body_html = f"""
<html>
<head></head>
<body>
    <h2 style='color: red;'>AWS Cost Anomaly Alert</h2>
    <p>An unusual cost pattern has been detected:</p>
    <table border="1" cellpadding="5">
        <tr><td><strong>Date</strong></td><td>{anomaly_data.get('date', 'N/A')}</td></tr>
        <tr><td><strong>Detected Cost</strong></td><td>${anomaly_data.get('cost', 0):,.2f}</td></tr>
        <tr><td><strong>Expected Range</strong></td><td>${anomaly_data.get('expected_min', 0):,.2f} - ${anomaly_data.get('expected_max', 0):,.2f}</td></tr>
        <tr><td><strong>Deviation</strong></td><td>{anomaly_data.get('deviation', 0):.2f} standard deviations</td></tr>
        <tr><td><strong>Service</strong></td><td>{anomaly_data.get('service', 'All Services')}</td></tr>
        <tr><td><strong>Account</strong></td><td>{anomaly_data.get('account_id', 'N/A')}</td></tr>
    </table>
    <p style='color: red;'><strong>Please review this cost spike immediately.</strong></p>
</body>
</html>
"""
        
        return self.send_email(
            subject=subject,
            body=body,
            recipient=recipient,
            sender=sender,
            body_html=body_html
        )
    
    def verify_email_address(self, email: str) -> bool:
        """
        Verify an email address with SES
        
        Args:
            email: Email address to verify
        
        Returns:
            True if verification request was sent
        """
        try:
            self.client.verify_email_identity(EmailAddress=email)
            logger.info(f"Verification email sent to {email}")
            return True
        except ClientError as e:
            logger.error(f"Error verifying email address: {e}")
            raise
    
    def get_send_quota(self) -> Dict:
        """
        Get SES sending quota information
        
        Returns:
            Dictionary with quota information
        """
        try:
            response = self.client.get_send_quota()
            return {
                'max_24_hour_send': response.get('Max24HourSend', 0),
                'max_send_rate': response.get('MaxSendRate', 0),
                'sent_last_24_hours': response.get('SentLast24Hours', 0)
            }
        except ClientError as e:
            logger.error(f"Error getting send quota: {e}")
            raise

