"""
Email sender tool for sending outreach emails via SMTP.
"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any
from loguru import logger
from src.config.settings import settings


class EmailSender:
    """Send emails via SMTP."""
    
    def __init__(self):
        """Initialize the email sender with SMTP settings."""
        self.smtp_host = settings.smtp_host
        self.smtp_port = settings.smtp_port
        self.smtp_user = settings.smtp_user
        self.smtp_password = settings.smtp_password
        
    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: str = None
    ) -> Dict[str, Any]:
        """
        Send an email via SMTP.
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            body: Plain text email body
            html_body: Optional HTML version of email body
            
        Returns:
            Dictionary with status and details
        """
        if not all([self.smtp_user, self.smtp_password]):
            logger.warning("SMTP credentials not configured. Email not sent.")
            return {
                "success": False,
                "error": "SMTP credentials not configured",
                "email_preview": {
                    "to": to_email,
                    "subject": subject,
                    "body": body[:200] + "..." if len(body) > 200 else body
                }
            }
        
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = self.smtp_user
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Attach plain text version
            msg.attach(MIMEText(body, 'plain'))
            
            # Attach HTML version if provided
            if html_body:
                msg.attach(MIMEText(html_body, 'html'))
            
            # Connect and send using SSL (port 465)
            logger.info(f"Connecting to {self.smtp_host}:{self.smtp_port}...")
            server = smtplib.SMTP_SSL(self.smtp_host, self.smtp_port, timeout=30)
            
            logger.info("Logging in...")
            server.login(self.smtp_user, self.smtp_password)
            
            logger.info(f"Sending email to {to_email}...")
            server.sendmail(self.smtp_user, to_email, msg.as_string())
            server.quit()
            
            logger.success(f"Email sent successfully to {to_email}")
            
            return {
                "success": True,
                "to": to_email,
                "subject": subject,
                "message": "Email sent successfully"
            }
            
        except smtplib.SMTPAuthenticationError as e:
            logger.error(f"SMTP authentication failed: {e}")
            return {
                "success": False,
                "error": f"Authentication failed: {str(e)}"
            }
            
        except smtplib.SMTPException as e:
            logger.error(f"SMTP error: {e}")
            return {
                "success": False,
                "error": f"SMTP error: {str(e)}"
            }
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return {
                "success": False,
                "error": str(e)
            }
