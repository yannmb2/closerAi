"""
Complete end-to-end test of the CloserAI outreach workflow.

This script tests:
1. Configuration loading
2. Pinecone vector store connection
3. LinkedIn profile scraping via Apify
4. Web scraping
5. Multi-agent workflow (Research -> Analysis -> Email Generation -> Review)
6. Email sending (optional)
"""
import asyncio
from loguru import logger
from src.config.settings import settings
from src.workflow.outreach_workflow import OutreachWorkflow
from src.tools.email_sender import EmailSender


# Configure logger
logger.add("logs/test_workflow.log", rotation="10 MB")


async def test_configuration():
    """Test that all required API keys are configured."""
    print("\n" + "="*60)
    print("1. TESTING CONFIGURATION")
    print("="*60)
    
    issues = []
    
    # Check OpenAI
    if not settings.openai_api_key or settings.openai_api_key == "":
        issues.append("❌ OPENAI_API_KEY not set")
    else:
        print(f"✅ OpenAI API Key: {settings.openai_api_key[:10]}...")
    
    # Check Pinecone
    if not settings.pinecone_api_key or settings.pinecone_api_key == "":
        issues.append("❌ PINECONE_API_KEY not set")
    else:
        print(f"✅ Pinecone API Key: {settings.pinecone_api_key[:10]}...")
    
    # Check Apify
    if not settings.apify_api_token:
        issues.append("⚠️  APIFY_API_TOKEN not set (LinkedIn scraping will fail)")
    else:
        print(f"✅ Apify API Token: {settings.apify_api_token[:10]}...")
    
    # Check Search API (optional)
    if not settings.serper_api_key:
        print("⚠️  SERPER_API_KEY not set (will use DuckDuckGo fallback)")
    else:
        print(f"✅ Serper API Key: {settings.serper_api_key[:10]}...")
    
    # Check SMTP (optional)
    if not settings.smtp_user or not settings.smtp_password:
        print("⚠️  SMTP not configured (emails won't be sent)")
    else:
        print(f"✅ SMTP configured: {settings.smtp_user}")
        print(f"   Host: {settings.smtp_host}:{settings.smtp_port}")
    
    if issues:
        print("\n⚠️  Configuration Issues:")
        for issue in issues:
            print(f"   {issue}")
        print("\n💡 Create a .env file with your API keys (see .env.example)")
        return False
    
    print("\n✅ All required configurations present!")
    return True


async def test_workflow(
    target_name: str,
    target_company: str,
    linkedin_url: str = None,
    website_url: str = None,
    send_email: bool = False,
    recipient_email: str = None
):
    """
    Test the complete outreach workflow.
    
    Args:
        target_name: Name of the person to reach out to
        target_company: Company name
        linkedin_url: LinkedIn profile URL (optional, requires Apify)
        website_url: Company website URL
        send_email: Whether to actually send the email
        recipient_email: Email address to send to (if send_email=True)
    """
    print("\n" + "="*60)
    print("2. RUNNING OUTREACH WORKFLOW")
    print("="*60)
    print(f"Target: {target_name} @ {target_company}")
    if linkedin_url:
        print(f"LinkedIn: {linkedin_url}")
    if website_url:
        print(f"Website: {website_url}")
    print()
    
    try:
        # Initialize workflow
        workflow = OutreachWorkflow()
        
        # Prepare input
        workflow_input = {
            "target_name": target_name,
            "target_company": target_company,
            "linkedin_url": linkedin_url,
            "website_url": website_url,
        }
        
        print("🚀 Starting workflow...\n")
        
        # Run workflow
        result = await workflow.run(workflow_input)
        
        print("\n" + "="*60)
        print("3. WORKFLOW RESULTS")
        print("="*60)
        
        # Display results
        if result.get("error"):
            print(f"❌ Workflow failed: {result['error']}")
            return False
        
        print(f"✅ Workflow completed successfully!")
        print(f"\n📊 Personalization Score: {result.get('personalization_score', 'N/A')}/1.0")
        
        if result.get("research_data"):
            print(f"\n🔍 Research Data Collected:")
            research = result["research_data"]
            if research.get("linkedin_data"):
                print(f"   • LinkedIn: ✅")
            if research.get("website_data"):
                print(f"   • Website: ✅")
            if research.get("relevant_docs"):
                print(f"   • Product Docs: {len(research['relevant_docs'])} found")
        
        if result.get("analysis"):
            print(f"\n💡 Key Insights:")
            analysis = result["analysis"]
            if analysis.get("pain_points"):
                print(f"   • Pain Points: {len(analysis['pain_points'])}")
            if analysis.get("talking_points"):
                print(f"   • Talking Points: {len(analysis['talking_points'])}")
        
        # Display generated email
        if result.get("email_content"):
            print(f"\n📧 GENERATED EMAIL:")
            print("─" * 60)
            email = result["email_content"]
            print(f"Subject: {email.get('subject', 'N/A')}")
            print()
            print(email.get("body", "No body generated"))
            print("─" * 60)
        
        # Send email if requested
        if send_email and recipient_email and result.get("email_content"):
            print("\n" + "="*60)
            print("4. SENDING EMAIL")
            print("="*60)
            
            email_sender = EmailSender()
            email_result = email_sender.send_email(
                to_email=recipient_email,
                subject=result["email_content"]["subject"],
                body=result["email_content"]["body"]
            )
            
            if email_result["success"]:
                print(f"✅ Email sent to {recipient_email}")
            else:
                print(f"❌ Failed to send email: {email_result.get('error')}")
                if email_result.get("email_preview"):
                    print("\n📧 Email Preview (not sent):")
                    preview = email_result["email_preview"]
                    print(f"To: {preview['to']}")
                    print(f"Subject: {preview.get('subject', 'N/A')}")
                    print(f"Body Preview: {preview.get('body', 'N/A')}")
        
        return True
        
    except Exception as e:
        logger.error(f"Workflow test failed: {e}")
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run the complete test suite."""
    print("\n" + "="*60)
    print("🚀 CLOSERAI - COMPLETE WORKFLOW TEST")
    print("="*60)
    
    # Test 1: Configuration
    config_ok = await test_configuration()
    
    if not config_ok:
        print("\n⚠️  Please configure your API keys before running the workflow.")
        print("Create a .env file based on .env.example")
        return
    
    # Test 2: Full Workflow
    print("\n" + "="*60)
    print("EXAMPLE TEST CASE")
    print("="*60)
    print("\nThis will test the workflow with example data.")
    print("Update the parameters below for real testing.\n")
    
    # Example test case - UPDATE THESE VALUES
    success = await test_workflow(
        target_name="John Doe",
        target_company="TechCorp Inc",
        # linkedin_url="https://www.linkedin.com/in/johndoe",  # Requires Apify token
        website_url="https://example.com",  # Replace with real website
        send_email=False,  # Set to True to actually send
        recipient_email=None  # Set email address if send_email=True
    )
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    if success:
        print("✅ All tests passed!")
        print("\n📝 Next steps:")
        print("   1. Update test parameters with real target data")
        print("   2. Add your product documentation to docs/product/")
        print("   3. Run: python scripts/load_product_docs.py")
        print("   4. Test with real LinkedIn profiles (requires Apify)")
        print("   5. Set send_email=True to send real emails")
    else:
        print("❌ Tests failed. Check the errors above.")
        print("\n💡 Common issues:")
        print("   1. Missing API keys in .env file")
        print("   2. Invalid Pinecone index name")
        print("   3. Network/firewall blocking API calls")
        print("   4. Invalid LinkedIn URL format")
    
    print("\n" + "="*60)


if __name__ == "__main__":
    asyncio.run(main())
