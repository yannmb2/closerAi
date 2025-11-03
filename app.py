"""
Simple Flask web interface for CloserAI.
Run: python app.py
Then open: http://localhost:5000
"""
from flask import Flask, render_template, request, jsonify
import asyncio
from src.workflow.outreach_workflow import OutreachWorkflow
from src.tools.email_sender import EmailSender
from src.config.settings import settings
from loguru import logger
import os

app = Flask(__name__)

# Configure logger
os.makedirs("logs", exist_ok=True)
logger.add("logs/app.log", rotation="10 MB")


@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html')


@app.route('/api/generate', methods=['POST'])
def generate_email():
    """Generate personalized outreach email."""
    try:
        data = request.json
        
        # Validate required fields
        if not data.get('target_name'):
            return jsonify({'error': 'Target name is required'}), 400
        
        if not data.get('target_company'):
            return jsonify({'error': 'Target company is required'}), 400
        
        # Prepare workflow input
        workflow_input = {
            'target_name': data['target_name'],
            'target_company': data['target_company'],
            'linkedin_url': data.get('linkedin_url'),
            'website_url': data.get('website_url'),
        }
        
        # Run workflow
        workflow = OutreachWorkflow()
        
        # Run async workflow in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(workflow.run(workflow_input))
        loop.close()
        
        if result.get('error'):
            return jsonify({'error': result['error']}), 500
        
        # Extract email content from workflow result
        email_body = result.get('final_email') or result.get('email_draft') or ''
        email_subject = result.get('final_subject') or result.get('email_subject') or 'Personalized Outreach'
        
        # Return results
        return jsonify({
            'success': True,
            'email': {
                'subject': email_subject,
                'body': email_body
            },
            'personalization_score': result.get('personalization_score', 0),
            'research_summary': {
                'linkedin_found': bool(result.get('linkedin_data')),
                'website_scraped': bool(result.get('website_content')),
                'docs_found': len(result.get('product_matches', []))
            },
            'insights': {
                'pain_points': result.get('pain_points', []),
                'talking_points': result.get('talking_points', [])
            }
        })
        
    except Exception as e:
        logger.error(f"Error generating email: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/send-email', methods=['POST'])
def send_email():
    """Send the generated email."""
    try:
        data = request.json
        
        if not data.get('recipient_email'):
            return jsonify({'error': 'Recipient email is required'}), 400
        
        if not data.get('subject') or not data.get('body'):
            return jsonify({'error': 'Email subject and body are required'}), 400
        
        # Check SMTP configuration
        if not settings.smtp_user or not settings.smtp_password:
            return jsonify({
                'error': 'SMTP not configured. Please set SMTP_USER and SMTP_PASSWORD in .env'
            }), 400
        
        # Send email
        email_sender = EmailSender()
        result = email_sender.send_email(
            to_email=data['recipient_email'],
            subject=data['subject'],
            body=data['body']
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error sending email: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """Check system health and configuration."""
    return jsonify({
        'status': 'ok',
        'configuration': {
            'openai': bool(settings.openai_api_key),
            'pinecone': bool(settings.pinecone_api_key),
            'apify': bool(settings.apify_api_token),
            'serper': bool(settings.serper_api_key),
            'smtp': bool(settings.smtp_user and settings.smtp_password)
        },
        'smtp_config': {
            'host': settings.smtp_host,
            'port': settings.smtp_port,
            'user': settings.smtp_user if settings.smtp_user else 'Not configured'
        }
    })


if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 CloserAI Web Interface")
    print("="*60)
    print("\n📍 Server starting at: http://localhost:5000")
    print("\n💡 Make sure you have configured your .env file with API keys")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
