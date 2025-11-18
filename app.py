"""
Simple Flask web interface for CloserAI with Human-in-the-Loop.
Run: python app.py
Then open: http://localhost:5000
"""
from flask import Flask, render_template, request, jsonify, session, Response
import asyncio
import json
import time
from src.workflow.outreach_workflow import OutreachWorkflow
from src.tools.email_sender import EmailSender
from src.tools.document_parser import DocumentParser
from src.config.settings import settings
from loguru import logger
import os

app = Flask(__name__)
app.secret_key = os.urandom(24)  # For session management

# Configure logger
os.makedirs("logs", exist_ok=True)
logger.add("logs/app.log", rotation="10 MB")

# Store workflow instances by session
workflows = {}

# Initialize document parser
doc_parser = DocumentParser()


@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html')


@app.route('/api/generate-stream', methods=['POST'])
def generate_email_stream():
    """Generate personalized outreach email with real-time streaming."""
    
    # Extract all form data while in request context
    try:
        if 'proposal_file' not in request.files:
            return Response(
                f"data: {json.dumps({'error': 'No proposal file provided'})}\n\n",
                mimetype='text/event-stream'
            )
        
        target_name = request.form.get('target_name')
        target_company = request.form.get('target_company')
        linkedin_url = request.form.get('linkedin_url') or None
        website_url = request.form.get('website_url') or None
        connection_context = request.form.get('connection_context') or None
        proposal_file = request.files.get('proposal_file')
        
        if not all([target_name, target_company, connection_context, proposal_file]):
            return Response(
                f"data: {json.dumps({'error': 'Missing required fields'})}\n\n",
                mimetype='text/event-stream'
            )
        
        # Read file content while in request context
        file_content = proposal_file.read()
        filename = proposal_file.filename
        
    except Exception as e:
        logger.error(f"Error extracting form data: {e}")
        return Response(
            f"data: {json.dumps({'error': 'Invalid form data'})}\n\n",
            mimetype='text/event-stream'
        )
    
    def generate():
        try:
            # Parse proposal file
            yield f"data: {json.dumps({'status': 'parsing_proposal', 'message': 'Parsing uploaded proposal...'})}\n\n"
            
            proposal_text = doc_parser.parse_file(file_content, filename)
            proposal_content = doc_parser.summarize_proposal(proposal_text)
            
            yield f"data: {json.dumps({'status': 'proposal_parsed', 'message': f'Proposal parsed ({len(proposal_content)} characters)'})}\n\n"
            
            # Prepare workflow input
            workflow_input = {
                'target_name': target_name,
                'target_company': target_company,
                'linkedin_url': linkedin_url,
                'website_url': website_url,
                'connection_context': connection_context,
                'proposal_content': proposal_content,
            }
            
            yield f"data: {json.dumps({'status': 'research_started', 'message': 'Starting research phase...'})}\n\n"
            
            # Create workflow
            workflow = OutreachWorkflow()
            
            # Run workflow
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(workflow.run(workflow_input))
            loop.close()
            
            if result.get('error'):
                yield f"data: {json.dumps({'error': result['error']})}\n\n"
                return
            
            # Store workflow for continuation (needed for feedback endpoint)
            thread_id = result.get('thread_id')
            if thread_id:
                workflows[thread_id] = workflow
                logger.info(f"✅ Stored workflow for thread {thread_id} in workflows dict")
            else:
                logger.error("❌ No thread_id in result - feedback won't work!")
                
            # Stream final email with typing effect
            email_body = result.get('final_email') or result.get('email_draft') or ''
            email_subject = result.get('final_subject') or result.get('email_subject') or 'Personalized Outreach'
            
            yield f"data: {json.dumps({'status': 'email_start', 'subject': email_subject})}\n\n"
            
            # Stream email character by character
            for i, char in enumerate(email_body):
                yield f"data: {json.dumps({'status': 'email_char', 'char': char, 'position': i})}\n\n"
                # Moderate typing effect - visible but not too slow
                time.sleep(0.035)  # 35ms between characters for clear typewriter effect
            
            # Send completion data
            completion_data = {
                'status': 'complete',
                'thread_id': result.get('thread_id'),
                'subject': email_subject,  # Include subject for frontend
                'awaiting_review': result.get('awaiting_human_review', False),
                'personalization_score': result.get('personalization_score', 0),
                'research_summary': {
                    'linkedin_found': bool(result.get('linkedin_data')),
                    'website_scraped': bool(result.get('website_content')),
                    'docs_found': len(result.get('proposal_matches', []))
                },
                'insights': {
                    'pain_points': result.get('pain_points', []),
                    'talking_points': result.get('talking_points', [])
                }
            }
            yield f"data: {json.dumps(completion_data)}\n\n"
            
        except Exception as e:
            logger.error(f"Streaming error: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    response = Response(generate(), mimetype='text/event-stream')
    response.headers['Cache-Control'] = 'no-cache'
    response.headers['Connection'] = 'keep-alive'
    response.headers['X-Accel-Buffering'] = 'no'  # Disable nginx buffering
    return response


@app.route('/api/generate', methods=['POST'])
def generate_email():
    """Generate personalized outreach email with human-in-the-loop."""
    try:
        # Check if request contains file upload (multipart/form-data)
        if 'proposal_file' in request.files:
            # Handle file upload
            target_name = request.form.get('target_name')
            target_company = request.form.get('target_company')
            linkedin_url = request.form.get('linkedin_url') or None
            website_url = request.form.get('website_url') or None
            connection_context = request.form.get('connection_context') or None
            proposal_file = request.files.get('proposal_file')
            
            # Validate required fields
            if not target_name:
                return jsonify({'error': 'Target name is required'}), 400
            if not target_company:
                return jsonify({'error': 'Target company is required'}), 400
            if not connection_context:
                return jsonify({'error': 'Connection context is required (how you know them)'}), 400
            if not proposal_file:
                return jsonify({'error': 'Proposal file is required'}), 400
            
            # Parse the proposal file
            logger.info(f"Parsing proposal file: {proposal_file.filename}")
            file_content = proposal_file.read()
            proposal_text = doc_parser.parse_file(file_content, proposal_file.filename)
            proposal_content = doc_parser.summarize_proposal(proposal_text)
            
            logger.info(f"✅ Proposal parsed successfully. Length: {len(proposal_content)} characters")
            
        else:
            # Handle JSON request (backward compatibility - no proposal)
            data = request.json
            target_name = data.get('target_name')
            target_company = data.get('target_company')
            linkedin_url = data.get('linkedin_url')
            website_url = data.get('website_url')
            connection_context = data.get('connection_context')
            proposal_content = None
            
            if not target_name:
                return jsonify({'error': 'Target name is required'}), 400
            if not target_company:
                return jsonify({'error': 'Target company is required'}), 400
        
        # Prepare workflow input
        workflow_input = {
            'target_name': target_name,
            'target_company': target_company,
            'linkedin_url': linkedin_url,
            'website_url': website_url,
            'connection_context': connection_context,
            'proposal_content': proposal_content,
        }
        
        # Create new workflow instance
        workflow = OutreachWorkflow()
        
        # Run async workflow in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(workflow.run(workflow_input))
        loop.close()
        
        if result.get('error'):
            return jsonify({'error': result['error']}), 500
        
        # Store workflow for continuation
        thread_id = result.get('thread_id')
        if thread_id:
            workflows[thread_id] = workflow
        
        # Check if workflow is awaiting human review
        awaiting_review = result.get('awaiting_human_review', False)
        
        # DEBUG: Log what we're getting
        logger.info(f"🔍 DEBUG - awaiting_human_review from result: {awaiting_review}")
        logger.info(f"🔍 DEBUG - result keys: {list(result.keys())}")
        
        # Extract email content from workflow result
        email_body = result.get('final_email') or result.get('email_draft') or ''
        email_subject = result.get('final_subject') or result.get('email_subject') or 'Personalized Outreach'
        
        # Return results
        return jsonify({
            'success': True,
            'thread_id': thread_id,
            'awaiting_review': awaiting_review,
            'email': {
                'subject': email_subject,
                'body': email_body
            },
            'personalization_score': result.get('personalization_score', 0),
            'feedback_iteration': result.get('feedback_iteration', 0),
            'research_summary': {
                'linkedin_found': bool(result.get('linkedin_data')),
                'website_scraped': bool(result.get('website_content')),
                'docs_found': len(result.get('proposal_matches', []))  # Show proposal matches, not product
            },
            'insights': {
                'pain_points': result.get('pain_points', []),
                'talking_points': result.get('talking_points', [])
            }
        })
        
    except Exception as e:
        logger.error(f"Error generating email: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/feedback', methods=['POST'])
def submit_feedback():
    """Submit human feedback on generated email."""
    try:
        data = request.json
        
        # Validate required fields
        if not data.get('thread_id'):
            return jsonify({'error': 'Thread ID is required'}), 400
        
        thread_id = data['thread_id']
        feedback = data.get('feedback', '')
        approved = data.get('approved', False)
        
        logger.info(f"📥 Feedback request for thread {thread_id}, approved: {approved}")
        logger.info(f"🔍 Current workflows in memory: {list(workflows.keys())}")
        
        # Get workflow instance
        workflow = workflows.get(thread_id)
        if not workflow:
            # Try to create a new workflow instance as fallback
            logger.warning(f"Workflow not found for thread {thread_id}, creating new instance")
            workflow = OutreachWorkflow()
            workflows[thread_id] = workflow
        
        logger.info(f"Processing feedback for thread {thread_id}. Approved: {approved}")
        
        # Continue workflow with feedback
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            workflow.continue_with_feedback(thread_id, feedback, approved)
        )
        loop.close()
        
        if result.get('error'):
            logger.error(f"Workflow error in feedback: {result['error']}")
            return jsonify({'error': result['error']}), 500
        
        # Extract updated email content
        email_body = result.get('final_email') or result.get('email_draft') or ''
        email_subject = result.get('final_subject') or result.get('email_subject') or 'Personalized Outreach'
        awaiting_review = result.get('awaiting_human_review', False)
        
        logger.info(f"🔍 Feedback response - awaiting_review: {awaiting_review}, approved: {approved}")
        
        response_data = {
            'success': True,
            'approved': approved,
            'awaiting_review': awaiting_review,
            'email': {
                'subject': email_subject,
                'body': email_body
            },
            'personalization_score': result.get('personalization_score', 0),
            'feedback_iteration': result.get('feedback_iteration', 0),
            'research_summary': {
                'linkedin_found': bool(result.get('linkedin_data')),
                'website_scraped': bool(result.get('website_content')),
                'docs_found': len(result.get('proposal_matches', []))  # Show proposal matches
            },
            'insights': {
                'pain_points': result.get('pain_points', []),
                'talking_points': result.get('talking_points', [])
            },
            'message': 'Email approved and ready to send!' if approved else 'Email regenerated with your feedback'
        }
        
        logger.info(f"Returning feedback response: success={response_data['success']}, awaiting={response_data['awaiting_review']}")
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Error processing feedback: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/send-email', methods=['POST'])
def send_email():
    """Send the generated email and cleanup Pinecone proposal data."""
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
        
        # If email sent successfully, cleanup Pinecone proposal data
        if result.get('success') and data.get('thread_id'):
            try:
                logger.info(f"Email sent successfully. Cleaning up Pinecone for thread: {data['thread_id']}")
                from src.tools import VectorStoreTool
                import asyncio
                
                vector_store = VectorStoreTool()
                # Run async cleanup in sync context
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(
                    vector_store.delete_proposal_for_session(data['thread_id'])
                )
                loop.close()
                
                logger.success(f"Proposal cleaned up from Pinecone for session: {data['thread_id']}")
                result['cleanup_status'] = 'success'
            except Exception as cleanup_error:
                logger.warning(f"Error cleaning up Pinecone: {cleanup_error}")
                result['cleanup_status'] = 'failed'
                result['cleanup_error'] = str(cleanup_error)
        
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
