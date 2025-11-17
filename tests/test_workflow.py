"""
Test script for the outreach workflow.
"""
import asyncio
import pytest
from src.workflow import OutreachWorkflow
from src.config import settings


@pytest.mark.asyncio
async def test_workflow_execution():
    """Test complete workflow execution."""
    
    # Test data
    input_data = {
        "target_name": "Jane Smith",
        "target_company": "Innovation Labs",
        "target_linkedin_url": None,  # Mock without actual LinkedIn
        "target_website": "https://www.example.com",
        "product_docs_query": "sales automation"
    }
    
    workflow = OutreachWorkflow()
    result = await workflow.run(input_data)
    
    # Assertions
    assert result["final_email"] is not None
    assert result["final_subject"] is not None
    assert result["personalization_score"] is not None
    assert len(result["talking_points"]) > 0
    assert result["error"] is None
    
    print(f"\n✓ Test passed!")
    print(f"Subject: {result['final_subject']}")
    print(f"Email length: {len(result['final_email'])} chars")
    print(f"Score: {result['personalization_score']}")


async def test_individual_agents():
    """Test individual agent functionality."""
    from src.agents import ResearchAgent, AnalysisAgent
    from src.state import AgentState
    
    # Test Research Agent
    research_agent = ResearchAgent()
    test_state: AgentState = {
        "target_name": "Test User",
        "target_company": "Test Corp",
        "target_linkedin_url": None,
        "target_website": None,
        "product_docs_query": None,
        "target_profile": None,
        "linkedin_data": None,
        "website_content": None,
        "blog_posts": None,
        "recent_activities": None,
        "talking_points": [],
        "pain_points": [],
        "interests": [],
        "product_matches": [],
        "email_draft": None,
        "email_subject": None,
        "personalization_score": None,
        "review_feedback": None,
        "final_email": None,
        "final_subject": None,
        "messages": [],
        "current_step": "init",
        "error": None,
        "retry_count": 0
    }
    
    result = await research_agent.execute(test_state)
    assert "current_step" in result
    print("\n✓ Research Agent test passed!")


if __name__ == "__main__":
    print("Running workflow tests...\n")
    asyncio.run(test_workflow_execution())
    asyncio.run(test_individual_agents())
    print("\n✅ All tests passed!")
