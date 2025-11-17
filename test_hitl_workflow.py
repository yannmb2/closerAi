"""
Test script for Human-in-the-Loop email generation workflow.
Run: python test_hitl_workflow.py
"""
import asyncio
from src.workflow.outreach_workflow import OutreachWorkflow
from loguru import logger

async def test_hitl_workflow():
    """Test the human-in-the-loop workflow."""
    
    print("\n" + "="*60)
    print("🧪 Testing Human-in-the-Loop Workflow")
    print("="*60 + "\n")
    
    # Step 1: Generate initial email
    print("📝 Step 1: Generating initial email...")
    workflow = OutreachWorkflow()
    
    input_data = {
        "target_name": "Sarah Johnson",
        "target_company": "TechCorp",
        "target_linkedin_url": None,
        "target_website": None,
    }
    
    result = await workflow.run(input_data)
    
    if result.get("error"):
        print(f"❌ Error: {result['error']}")
        return
    
    thread_id = result.get("thread_id")
    email_draft = result.get("email_draft", "")
    awaiting_review = result.get("awaiting_human_review", False)
    
    print(f"✅ Email generated!")
    print(f"📌 Thread ID: {thread_id}")
    print(f"⏸️  Awaiting Review: {awaiting_review}")
    print(f"\n📧 Email Draft:\n{email_draft[:200]}...\n")
    
    # Step 2: Simulate human requesting changes
    print("🔄 Step 2: Simulating human feedback (requesting changes)...")
    feedback = "Make the email shorter and more casual. Add a specific compliment about their company."
    
    result2 = await workflow.continue_with_feedback(
        thread_id=thread_id,
        feedback=feedback,
        approved=False
    )
    
    if result2.get("error"):
        print(f"❌ Error: {result2['error']}")
        return
    
    email_draft2 = result2.get("email_draft", "")
    iteration = result2.get("feedback_iteration", 0)
    
    print(f"✅ Email regenerated with feedback!")
    print(f"🔢 Iteration: {iteration}")
    print(f"\n📧 Improved Email Draft:\n{email_draft2[:200]}...\n")
    
    # Step 3: Simulate human approval
    print("✅ Step 3: Simulating human approval...")
    
    result3 = await workflow.continue_with_feedback(
        thread_id=thread_id,
        feedback="",
        approved=True
    )
    
    if result3.get("error"):
        print(f"❌ Error: {result3['error']}")
        return
    
    approved = result3.get("human_approved", False)
    final_email = result3.get("final_email") or result3.get("email_draft", "")
    
    print(f"✅ Email approved!")
    print(f"📨 Approved: {approved}")
    print(f"\n📧 Final Email:\n{final_email[:200]}...\n")
    
    print("="*60)
    print("🎉 Human-in-the-Loop workflow test completed successfully!")
    print("="*60 + "\n")

if __name__ == "__main__":
    asyncio.run(test_hitl_workflow())
