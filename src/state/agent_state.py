"""
State definitions for the LangGraph workflow.
"""
from typing import TypedDict, List, Dict, Optional, Annotated
import operator


class AgentState(TypedDict):
    """Main state for the multi-agent workflow."""
    
    # Input data
    target_name: str
    target_company: str
    target_linkedin_url: Optional[str]
    target_website: Optional[str]
    product_docs_query: Optional[str]
    proposal_content: Optional[str]  # NEW: User's proposal/offer content
    thread_id: Optional[str]  # NEW: Session ID for Pinecone namespace
    connection_context: Optional[str]  # NEW: How user knows the target person
    
    # Research phase outputs
    target_profile: Optional[Dict]
    linkedin_data: Optional[Dict]
    website_content: Optional[str]
    blog_posts: Optional[List[Dict]]
    recent_activities: Optional[List[str]]
    
    # Analysis phase outputs
    talking_points: List[str]
    pain_points: List[str]
    interests: List[str]
    product_matches: List[Dict]
    proposal_matches: Optional[List[str]]  # NEW: Matches between proposal and target profile
    
    # Generation phase outputs
    email_draft: Optional[str]
    email_subject: Optional[str]
    personalization_score: Optional[float]
    
    # Review phase outputs
    review_feedback: Optional[str]
    final_email: Optional[str]
    final_subject: Optional[str]
    
    # Human-in-the-loop phase
    human_feedback: Optional[str]
    human_approved: Optional[bool]
    feedback_iteration: int
    awaiting_human_review: bool
    
    # Workflow control
    messages: Annotated[List[str], operator.add]
    current_step: str
    error: Optional[str]
    retry_count: int


class ResearchResult(TypedDict):
    """Result from research agents."""
    source: str
    content: str
    metadata: Dict
    timestamp: str
    

class TalkingPoint(TypedDict):
    """Structured talking point."""
    point: str
    source: str
    relevance_score: float
    category: str  # e.g., "pain_point", "interest", "achievement"
    

class ProductMatch(TypedDict):
    """Product feature matched to target's needs."""
    feature: str
    benefit: str
    target_need: str
    confidence_score: float
