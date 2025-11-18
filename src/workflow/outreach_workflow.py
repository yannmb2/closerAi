"""
LangGraph workflow orchestrating all agents with human-in-the-loop.
"""
from typing import Dict, Literal
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from loguru import logger

from src.state import AgentState
from src.agents import (
    ResearchAgent,
    AnalysisAgent,
    EmailWriterAgent,
    ReviewAgent
)


class OutreachWorkflow:
    """Main workflow orchestrating the multi-agent system with human-in-the-loop."""
    
    def __init__(self):
        self.research_agent = ResearchAgent()
        self.analysis_agent = AnalysisAgent()
        self.email_writer_agent = EmailWriterAgent()
        self.review_agent = ReviewAgent()
        self.memory = MemorySaver()
        
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow with human-in-the-loop."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("research", self._research_node)
        workflow.add_node("analysis", self._analysis_node)
        workflow.add_node("email_generation", self._email_generation_node)
        workflow.add_node("review", self._review_node)
        workflow.add_node("human_review", self._human_review_node)
        
        # Set entry point
        workflow.set_entry_point("research")
        
        # Add edges
        workflow.add_edge("research", "analysis")
        workflow.add_edge("analysis", "email_generation")
        workflow.add_edge("email_generation", "review")
        
        # Add conditional edge for automatic review
        workflow.add_conditional_edges(
            "review",
            self._should_retry,
            {
                "retry": "email_generation",
                "human_review": "human_review"
            }
        )
        
        # Add conditional edge for human review
        workflow.add_conditional_edges(
            "human_review",
            self._check_human_approval,
            {
                "regenerate": "email_generation",
                "approved": END
            }
        )
        
        return workflow.compile(checkpointer=self.memory, interrupt_before=["human_review"])
    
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
        result = await self.review_agent.execute(state)
        
        # Only mark as awaiting review if this is NOT from human feedback
        # If human just gave feedback, don't set awaiting_human_review again
        if not state.get("human_feedback") and not state.get("human_approved"):
            # First time review - mark as awaiting human review
            result["awaiting_human_review"] = True
        elif state.get("human_feedback") and not state.get("human_approved"):
            # User requested changes - will need review again after regeneration
            result["awaiting_human_review"] = True
        else:
            # User approved - don't wait for review
            result["awaiting_human_review"] = False
        
        return result
    
    async def _human_review_node(self, state: AgentState) -> Dict:
        """Human-in-the-loop review node - waits for human feedback."""
        logger.info("Executing human review node - awaiting human feedback")
        
        # Mark state as awaiting human review
        return {
            "awaiting_human_review": True,
            "current_step": "human_review",
            "messages": ["Email generated. Awaiting human feedback..."]
        }
    
    def _check_human_approval(self, state: AgentState) -> Literal["regenerate", "approved"]:
        """
        Check if human approved the email or requested changes.
        
        Args:
            state: Current workflow state
            
        Returns:
            "regenerate" to create new email with feedback, "approved" to finish
        """
        human_approved = state.get("human_approved", False)
        
        if human_approved:
            logger.info("Human approved the email")
            return "approved"
        else:
            logger.info("Human requested changes - regenerating email")
            return "regenerate"
    
    def _should_retry(self, state: AgentState) -> Literal["retry", "human_review"]:
        """
        Decide if email generation should be retried or sent to human review.
        
        Args:
            state: Current workflow state
            
        Returns:
            "retry" to regenerate email automatically, "human_review" to get human feedback
        """
        retry_count = state.get("retry_count", 0)
        personalization_score = state.get("personalization_score", 1.0)
        has_error = state.get("error") is not None
        
        # Don't retry if there's an error
        if has_error:
            logger.info("Ending workflow due to error")
            return "human_review"
        
        # Auto-retry once if score is too low
        if personalization_score < 0.6 and retry_count < 1:
            logger.info(f"Auto-retrying email generation due to low score: {personalization_score}")
            state["retry_count"] = retry_count + 1
            return "retry"
        
        # Send to human review after automatic attempts
        logger.info("Sending to human review")
        return "human_review"
    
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
        logger.info(f"Starting workflow for {input_data['target_name']}")
        
        # Generate unique thread ID for this workflow run
        thread_id = f"thread_{input_data['target_name'].replace(' ', '_')}_{id(input_data)}"
        
        # Initialize state
        initial_state: AgentState = {
            "target_name": input_data["target_name"],
            "target_company": input_data["target_company"],
            "target_linkedin_url": input_data.get("target_linkedin_url") or input_data.get("linkedin_url"),
            "target_website": input_data.get("target_website") or input_data.get("website_url"),
            "product_docs_query": input_data.get("product_docs_query"),
            "proposal_content": input_data.get("proposal_content"),  # NEW: User's proposal/offer
            "thread_id": thread_id,  # NEW: Store thread ID for Pinecone cleanup
            "connection_context": input_data.get("connection_context"),  # NEW: How user knows the target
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
            "human_feedback": None,
            "human_approved": None,
            "feedback_iteration": 0,
            "awaiting_human_review": False,
            "messages": [],
            "current_step": "init",
            "error": None,
            "retry_count": 0
        }
        
        # Store proposal in Pinecone if provided (session-scoped)
        if input_data.get("proposal_content"):
            logger.info(f"Uploading proposal to Pinecone for session: {thread_id}")
            from src.tools import VectorStoreTool
            vector_store = VectorStoreTool()
            await vector_store.store_proposal_for_session(
                proposal_text=input_data["proposal_content"],
                session_id=thread_id
            )
        
        try:
            # Run the graph with checkpointing
            config = {
                "configurable": {"thread_id": thread_id},
                "recursion_limit": 15
            }
            
            final_state = await self.graph.ainvoke(initial_state, config)
            
            logger.info("Workflow paused at human review or completed")
            
            # Return state with thread_id for continuation
            final_state["thread_id"] = thread_id
            return final_state
            
        except Exception as e:
            logger.error(f"Workflow error: {str(e)}")
            initial_state["error"] = str(e)
            return initial_state
    
    async def continue_with_feedback(self, thread_id: str, feedback: str, approved: bool) -> Dict:
        """
        Continue workflow with human feedback.
        
        Args:
            thread_id: Thread ID from initial run
            feedback: Human feedback on the email (optional if approved)
            approved: Whether human approved the email (True) or wants changes (False)
        
        Returns:
            Updated state after processing feedback
        """
        logger.info(f"Continuing workflow {thread_id} with feedback. Approved: {approved}")
        
        try:
            config = {"configurable": {"thread_id": thread_id}}
            
            # Get current state to verify it exists
            snapshot = await self.graph.aget_state(config)
            
            if snapshot is None or snapshot.values is None:
                raise ValueError(f"No workflow found for thread_id: {thread_id}")
            
            logger.info(f"Current state next node: {snapshot.next}")
            logger.info(f"Current state keys: {list(snapshot.values.keys()) if snapshot.values else 'None'}")
            
            # Prepare update with human feedback
            current_iteration = snapshot.values.get("feedback_iteration", 0)
            
            # CRITICAL: Ensure we have all required state data for continuation
            state_update = {
                "human_feedback": feedback if not approved else None,
                "human_approved": approved,
                "awaiting_human_review": False,
                "feedback_iteration": current_iteration + 1 if not approved else current_iteration,
            }
            
            # Preserve critical state fields that might have been lost during interruption
            required_fields = ["target_name", "target_company", "proposal_content", "thread_id"]
            current_state = snapshot.values
            
            for field in required_fields:
                if not current_state.get(field):
                    logger.error(f"Missing critical field {field} - workflow cannot continue properly")
                    # Try to reconstruct from thread_id if possible
                    if field == "thread_id" and not current_state.get("thread_id"):
                        state_update["thread_id"] = thread_id
                        logger.info(f"Restored thread_id: {thread_id}")
            
            logger.info(f"State update: {state_update}")
            
            # Update the state with feedback
            await self.graph.aupdate_state(config, state_update)
            
            # Resume the workflow from where it was interrupted
            # The workflow should continue from human_review node, not restart from research
            async for event in self.graph.astream(None, config):
                logger.info(f"Workflow event: {list(event.keys())}")
                # Log the actual event content for debugging
                for node_name, node_result in event.items():
                    if isinstance(node_result, dict) and 'current_step' in node_result:
                        logger.info(f"Node {node_name} executed step: {node_result['current_step']}")
            
            # CRITICAL: Get the full merged state from checkpoint, not partial node updates
            snapshot = await self.graph.aget_state(config)
            final_state = snapshot.values if snapshot else {}
            
            # Log what we're getting for debugging
            logger.info(f"✅ Final state has proposal_matches: {len(final_state.get('proposal_matches', []))}")
            logger.info(f"✅ Final state has talking_points: {len(final_state.get('talking_points', []))}")
            logger.info(f"✅ Final state has personalization_score: {final_state.get('personalization_score')}")
            
            logger.info("Workflow continued successfully")
            final_state["thread_id"] = thread_id
            return final_state
            
        except (ValueError, KeyError) as e:
            logger.error(f"State or configuration error continuing workflow: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return {"error": str(e), "thread_id": thread_id}
        except Exception as e:
            logger.error(f"Unexpected error continuing workflow: {str(e)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return {"error": f"Unexpected error: {str(e)}", "thread_id": thread_id}
