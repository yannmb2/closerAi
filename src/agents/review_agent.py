"""
Review agent for evaluating and improving generated emails.
"""
from typing import Dict
from langchain_core.prompts import ChatPromptTemplate

from src.agents.base_agent import BaseAgent
from src.state import AgentState


class ReviewAgent(BaseAgent):
    """Agent responsible for reviewing and refining emails."""
    
    def __init__(self):
        super().__init__(name="ReviewAgent")
    
    async def execute(self, state: AgentState) -> Dict:
        """
        Review and potentially improve the generated email.
        
        Args:
            state: Current workflow state
            
        Returns:
            State updates with review feedback and final email
        """
        self.log_step("Starting email review")
        
        email_draft = state.get("email_draft", "")
        email_subject = state.get("email_subject", "")
        target_name = state["target_name"]
        talking_points = state.get("talking_points", [])
        personalization_score = state.get("personalization_score", 0.0)
        
        # Review the email
        review_feedback = await self._review_email(
            email_draft,
            email_subject,
            target_name,
            talking_points,
            personalization_score
        )
        
        # Decide if improvement is needed
        should_improve = personalization_score < 0.7
        
        if should_improve:
            self.log_step("Improving email based on review")
            improved_email = await self._improve_email(
                email_draft,
                review_feedback,
                target_name
            )
            improved_subject = await self._improve_subject(
                email_subject,
                review_feedback
            )
            
            final_email = improved_email
            final_subject = improved_subject
        else:
            self.log_step("Email approved as-is")
            final_email = email_draft
            final_subject = email_subject
        
        updates = {
            "review_feedback": review_feedback,
            "final_email": final_email,
            "final_subject": final_subject,
            "messages": ["Review Agent: Email review completed"],
            "current_step": "review_complete"
        }
        
        self.log_step("Email review completed")
        return updates
    
    async def _review_email(
        self,
        email: str,
        subject: str,
        target_name: str,
        talking_points: list,
        personalization_score: float
    ) -> str:
        """Review email and provide feedback."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert email reviewer. Evaluate this 
            outreach email based on:
            
            1. Personalization: Does it reference specific details about the target?
            2. Clarity: Is the message clear and concise?
            3. Value Proposition: Is the benefit to the recipient clear?
            4. Call-to-Action: Is it specific and low-pressure?
            5. Tone: Is it professional yet conversational?
            
            Provide specific, actionable feedback. Be critical but constructive."""),
            ("user", """Review this email:
            
            Subject: {subject}
            
            Body:
            {email}
            
            Target: {target_name}
            Personalization Score: {score}
            Available Talking Points: {talking_points}
            
            Provide review feedback:""")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({
            "email": email,
            "subject": subject,
            "target_name": target_name,
            "score": personalization_score,
            "talking_points": "\n".join(f"- {tp}" for tp in talking_points[:5])
        })
        
        return response.content
    
    async def _improve_email(
        self,
        email: str,
        feedback: str,
        target_name: str
    ) -> str:
        """Improve email based on feedback."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert email writer. Improve the given email
            based on the review feedback. Maintain the core message but enhance
            personalization, clarity, and impact.
            
            Return ONLY the improved email body (no subject, no signature)."""),
            ("user", """Original Email:
            {email}
            
            Review Feedback:
            {feedback}
            
            Target: {target_name}
            
            Generate improved email:""")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({
            "email": email,
            "feedback": feedback,
            "target_name": target_name
        })
        
        return response.content.strip()
    
    async def _improve_subject(self, subject: str, feedback: str) -> str:
        """Improve subject line based on feedback."""
        if "subject" not in feedback.lower():
            return subject
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Improve this email subject line based on feedback.
            Keep it under 50 characters. Return ONLY the subject line."""),
            ("user", """Original Subject: {subject}
            
            Feedback: {feedback}
            
            Generate improved subject:""")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({
            "subject": subject,
            "feedback": feedback
        })
        
        return response.content.strip()
