"""
LangGraph workflow orchestrating all agents.
"""
from typing import Dict, Literal
from langgraph.graph import StateGraph, END
from loguru import logger

from src.state import AgentState
from src.agents import (
    ResearchAgent,
    AnalysisAgent,
    EmailWriterAgent,
    ReviewAgent
)


class OutreachWorkflow:
    """Main workflow orchestrating the multi-agent system."""
    
    def __init__(self):
        self.research_agent = ResearchAgent()
        self.analysis_agent = AnalysisAgent()
        self.email_writer_agent = EmailWriterAgent()
        self.review_agent = ReviewAgent()
        
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("research", self._research_node)
        workflow.add_node("analysis", self._analysis_node)
        workflow.add_node("email_generation", self._email_generation_node)
        workflow.add_node("review", self._review_node)
        
        # Set entry point
        workflow.set_entry_point("research")
        
        # Add edges
        workflow.add_edge("research", "analysis")
        workflow.add_edge("analysis", "email_generation")
        workflow.add_edge("email_generation", "review")
        
        # Add conditional edge for review
        workflow.add_conditional_edges(
            "review",
            self._should_retry,
            {
                "retry": "email_generation",
                "end": END
            }
        )
        
        return workflow.compile()
    
    async def _research_node(self, state: AgentState) -> Dict:
        """Execute research agent."""
        logger.info("Executing research node")
        return await self.research_agent.execute(state)
    
    async def _analysis_node(self, state: AgentState) -> Dict:
        """Execute analysis agent."""
        logger.info("Executing analysis node")
        return await self.analysis_agent.execute(state)
    
    async def _email_generation_node(self, state: AgentState) -> Dict:
        """Execute email writer agent."""
        logger.info("Executing email generation node")
        logger.info(f"State keys: {list(state.keys()) if state else 'State is None!'}")
        
        if state is None:
            logger.error("State is None in email generation node!")
            return {
                "email_draft": "Error: State is None",
                "email_subject": "Error",
                "personalization_score": 0.7,
                "error": "State was None in email generation",
                "messages": ["Email generation: State was None"]
            }
        
        return await self.email_writer_agent.execute(state)
    
    async def _review_node(self, state: AgentState) -> Dict:
        """Execute review agent."""
        logger.info("Executing review node")
        return await self.review_agent.execute(state)
    
    def _should_retry(
        self, 
        state: AgentState
    ) -> Literal["retry", "end"]:
        """
        Decide if email generation should be retried.
        
        Args:
            state: Current workflow state
            
        Returns:
            "retry" to regenerate email, "end" to finish
        """
        retry_count = state.get("retry_count", 0)
        personalization_score = state.get("personalization_score", 1.0)
        has_error = state.get("error") is not None
        
        # Don't retry if there's an error or max retries exceeded
        if has_error or retry_count >= 2:
            logger.info(f"Ending workflow - error: {has_error}, retries: {retry_count}")
            return "end"
        
        # Retry if score is too low
        if personalization_score < 0.6:
            logger.info(f"Retrying email generation due to low score: {personalization_score}")
            state["retry_count"] = retry_count + 1
            return "retry"
        
        logger.info("Workflow complete")
        return "end"
    
    async def run(self, input_data: Dict) -> Dict:
        """
        Run the complete workflow.
        
        Args:
            input_data: Initial input data containing:
                - target_name: Name of the target person
                - target_company: Company name
                - target_linkedin_url: LinkedIn profile URL (optional)
                - target_website: Website URL (optional)
                - product_docs_query: Query for product features (optional)
        
        Returns:
            Final state with generated email
        """
        # Initialize state
        initial_state: AgentState = {
            "target_name": input_data["target_name"],
            "target_company": input_data["target_company"],
            "target_linkedin_url": input_data.get("target_linkedin_url"),
            "target_website": input_data.get("target_website"),
            "product_docs_query": input_data.get("product_docs_query"),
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
        
        logger.info(f"Starting workflow for {input_data['target_name']}")
        
        try:
            # Run the graph with limited recursion to prevent infinite loops
            final_state = await self.graph.ainvoke(
                initial_state,
                config={"recursion_limit": 10}  # Max 10 steps to prevent infinite retry loops
            )
            
            logger.info("Workflow completed successfully")
            return final_state
            
        except Exception as e:
            logger.error(f"Workflow error: {str(e)}")
            initial_state["error"] = str(e)
            return initial_state
