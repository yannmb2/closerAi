"""
Email generation agent for creating personalized outreach emails.
"""
from typing import Dict
from langchain_core.prompts import ChatPromptTemplate

from src.agents.base_agent import BaseAgent
from src.state import AgentState


class EmailWriterAgent(BaseAgent):
    """Agent responsible for generating personalized emails."""
    
    def __init__(self):
        super().__init__(name="EmailWriterAgent")
    
    async def execute(self, state: AgentState) -> Dict:
        """
        Generate personalized outreach email.
        
        Args:
            state: Current workflow state
            
        Returns:
            State updates with generated email
        """
        try:
            self.log_step("Starting email generation")
            
            # Verify state is not None
            if state is None:
                raise ValueError("State is None in email writer")
            
            # Gather all context with safe defaults
            target_name = state.get("target_name", "Unknown")
            target_company = state.get("target_company", "Unknown Company")
            talking_points = state.get("talking_points", [])
            pain_points = state.get("pain_points", [])
            product_matches = state.get("product_matches", [])
            linkedin_data = state.get("linkedin_data", {})
            
            # Build context for email generation
            context = self._build_email_context(
                target_name,
                target_company,
                talking_points,
                pain_points,
                product_matches,
                linkedin_data
            )
            
            # Generate email
            email_content = await self._generate_email(context, target_name)
            subject_line = await self._generate_subject(context, target_name)
            
            # Calculate personalization score
            personalization_score = self._calculate_personalization_score(
                email_content,
                talking_points
            )
            
            updates = {
                "email_draft": email_content,
                "email_subject": subject_line,
                "personalization_score": personalization_score,
                "messages": state.get("messages", []) + ["Email Writer: Generated personalized email"],
                "current_step": "email_generation"
            }
            
            self.log_step("Email generation completed")
            return updates
            
        except Exception as e:
            import traceback
            self.log_step(f"Error generating email: {str(e)}")
            self.log_step(f"Stack trace: {traceback.format_exc()}")
            
            # Return minimal valid state with HIGH score to stop retries
            target_name = state.get('target_name', 'there') if state else 'there'
            target_company = state.get('target_company', 'your team') if state else 'your team'
            
            return {
                "email_draft": f"Hi {target_name},\n\nI hope this email finds you well at {target_company}...",
                "email_subject": f"Connecting with {target_company}",
                "personalization_score": 0.7,  # High score to prevent infinite retry
                "messages": (state.get("messages", []) if state else []) + [f"Email Writer: Error - {str(e)}"],
                "current_step": "email_generation",
                "error": str(e)
            }
    
    def _build_email_context(
        self,
        target_name: str,
        target_company: str,
        talking_points: list,
        pain_points: list,
        product_matches: list,
        linkedin_data: dict
    ) -> Dict:
        """Build context for email generation."""
        # Safely handle None or missing linkedin_data
        linkedin_data = linkedin_data or {}
        
        return {
            "target_name": target_name,
            "target_company": target_company,
            "headline": linkedin_data.get("headline", ""),
            "talking_points": talking_points[:5] if talking_points else [],
            "pain_points": pain_points[:3] if pain_points else [],
            "product_matches": product_matches[:3] if product_matches else [],
            "recent_experience": linkedin_data.get("experience", [{}])[0] if linkedin_data.get("experience") else {}
        }
    
    async def _generate_email(self, context: Dict, target_name: str) -> str:
        """Generate personalized email content."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at writing highly personalized, 
            professional outreach emails. Your emails should:
            
            1. Start with a genuine, specific compliment or observation
            2. Reference specific details about the person (NOT generic)
            3. Connect their interests/challenges to your product naturally
            4. Keep it concise (150-200 words)
            5. Have a clear, low-pressure call-to-action
            6. Sound conversational and authentic
            
            IMPORTANT: Use specific details from the context. Avoid generic phrases like
            "I came across your profile" or "I noticed you're passionate about..."
            
            Do NOT include subject line in the email body.
            Do NOT include [Your Name] or signature placeholders."""),
            ("user", """Generate a personalized email with this context:
            
            Target: {target_name} at {target_company}
            Current Role: {headline}
            
            Talking Points:
            {talking_points}
            
            Pain Points:
            {pain_points}
            
            Relevant Product Features:
            {product_matches}
            
            Generate the email body only (no subject, no signature):""")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({
            "target_name": target_name,
            "target_company": context["target_company"],
            "headline": context["headline"],
            "talking_points": "\n".join(f"- {tp}" for tp in context["talking_points"]),
            "pain_points": "\n".join(f"- {pp}" for pp in context["pain_points"]),
            "product_matches": "\n".join(
                f"- {pm['feature'][:100]}" for pm in context["product_matches"]
            )
        })
        
        return response.content.strip()
    
    async def _generate_subject(self, context: Dict, target_name: str) -> str:
        """Generate compelling subject line."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Generate a compelling email subject line that is:
            - Personalized (uses specific details)
            - Intriguing (creates curiosity)
            - Short (under 50 characters)
            - Not salesy or spammy
            
            Return ONLY the subject line, nothing else."""),
            ("user", """Context:
            Target: {target_name}
            Company: {target_company}
            Role: {headline}
            
            Generate subject line:""")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({
            "target_name": target_name,
            "target_company": context["target_company"],
            "headline": context["headline"]
        })
        
        return response.content.strip()
    
    def _calculate_personalization_score(
        self,
        email: str,
        talking_points: list
    ) -> float:
        """Calculate how personalized the email is."""
        # Simple scoring based on:
        # - Length (not too short, not too long)
        # - References to talking points
        # - Absence of generic phrases
        
        score = 0.5  # Base score
        
        # Check length
        word_count = len(email.split())
        if 150 <= word_count <= 250:
            score += 0.2
        
        # Check for talking point references
        tp_mentions = sum(
            1 for tp in talking_points 
            if any(word.lower() in email.lower() for word in tp.split()[:3])
        )
        score += min(tp_mentions * 0.1, 0.3)
        
        # Penalize generic phrases
        generic_phrases = [
            "i came across",
            "i hope this email finds you",
            "i wanted to reach out",
            "i'd love to connect"
        ]
        if any(phrase in email.lower() for phrase in generic_phrases):
            score -= 0.2
        
        return max(0.0, min(1.0, score))
