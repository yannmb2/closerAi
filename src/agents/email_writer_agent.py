"""
Email generation agent for creating personalized outreach emails.
"""
import os
from pathlib import Path
from typing import Dict
from langchain_core.prompts import ChatPromptTemplate

from src.agents.base_agent import BaseAgent
from src.state import AgentState


class EmailWriterAgent(BaseAgent):
    """Agent responsible for generating personalized emails."""
    
    def __init__(self):
        super().__init__(name="EmailWriterAgent")
        # Load signature from file
        self.signature = self._load_signature()
    
    def _load_signature(self) -> str:
        """Load email signature from external file."""
        try:
            # Get the project root directory (2 levels up from this file)
            project_root = Path(__file__).parent.parent.parent
            signature_file = project_root / "email_signature.txt"
            
            if signature_file.exists():
                with open(signature_file, 'r', encoding='utf-8') as f:
                    signature_content = f.read()
                return "\n\n" + signature_content
            else:
                # Fallback signature if file doesn't exist
                return """

Best regards,
[Your Name]
[Your Title]
[Your Company]

📧 [your.email@company.com]
📱 [Your Phone Number]
🌐 [www.yourwebsite.com]
🔗 [LinkedIn Profile URL]"""
        except Exception as e:
            print(f"Warning: Could not load signature file: {e}")
            return "\n\nBest regards,"
    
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
            
            # Check if this is a regeneration with human feedback
            human_feedback = state.get("human_feedback")
            feedback_iteration = state.get("feedback_iteration", 0)
            
            # Gather all context with safe defaults
            target_name = state.get("target_name", "Unknown")
            target_company = state.get("target_company", "Unknown Company")
            connection_context = state.get("connection_context")  # NEW: How user knows target
            talking_points = state.get("talking_points", [])
            pain_points = state.get("pain_points", [])
            product_matches = state.get("product_matches", [])
            linkedin_data = state.get("linkedin_data", {})
            
            # Build context for email generation
            context = self._build_email_context(
                target_name,
                target_company,
                connection_context,
                talking_points,
                pain_points,
                product_matches,
                linkedin_data
            )
            
            # Generate email (with feedback if available)
            if human_feedback and feedback_iteration > 0:
                self.log_step(f"Regenerating email with human feedback (iteration {feedback_iteration})")
                # Remove signature from previous email before passing to LLM
                previous_email = state.get("email_draft", "")
                previous_email_clean = self._remove_signature(previous_email)
                
                email_content = await self._generate_email_with_feedback(
                    context, 
                    target_name, 
                    previous_email_clean,  # Pass clean email without signature
                    human_feedback
                )
            else:
                email_content = await self._generate_email(context, target_name)
            
            # Always add custom signature to the email (whether new or regenerated)
            email_content = self._add_signature(email_content)
            
            subject_line = await self._generate_subject(context, target_name)
            
            # Calculate personalization score
            personalization_score = self._calculate_personalization_score(
                email_content,
                talking_points
            )
            
            message = f"Email Writer: Generated personalized email (iteration {feedback_iteration + 1})"
            if human_feedback:
                message += f" with feedback applied"
            
            updates = {
                "email_draft": email_content,
                "email_subject": subject_line,
                "personalization_score": personalization_score,
                "messages": state.get("messages", []) + [message],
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
        connection_context: str,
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
            "connection_context": connection_context,
            "headline": linkedin_data.get("headline", ""),
            "talking_points": talking_points[:5] if talking_points else [],
            "pain_points": pain_points[:3] if pain_points else [],
            "product_matches": product_matches[:3] if product_matches else [],
            "recent_experience": linkedin_data.get("experience", [{}])[0] if linkedin_data.get("experience") else {}
        }
    
    async def _generate_email(self, context: Dict, target_name: str) -> str:
        """Generate personalized email content."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a master at writing warm, human, and conversational outreach emails 
            that feel like they're from a real person who genuinely cares - not a salesperson.
            
            YOUR WRITING STYLE:
            - Write like you're talking to a colleague over coffee
            - Use casual but professional language
            - Show genuine interest in THEIR work, not just selling
            - Be brief and respectful of their time (120-150 words MAX)
            - Use contractions (I'm, you've, it's) to sound natural
            - Ask questions to show curiosity
            
            STRUCTURE (MUST FOLLOW):
            1. Start with "Hi [Name]," (not "Dear" or formal greetings)
            2. Brief friendly opening - ask how they're doing or reference something recent
            3. ONE specific compliment about their work (be genuine, not flattering)
            4. Brief mention of a shared challenge or interest (1-2 sentences)
            5. Casual value proposition - how you might help (soft approach)
            6. Low-pressure invitation to chat (not "meeting" or "call" - use "chat" or "connect")
            7. End warmly (e.g., "Looking forward to hearing from you!")
            
            PERSONALIZATION WITH PROPOSAL MATCHING:
            - If "PROPOSAL MATCH:" points are provided, these are GOLD - use them prominently!
            - These show specific connections between what you offer and their needs
            - Weave them naturally into the conversation (don't say "I found a match")
            - Reference specific aspects of your offer that align with their profile
            
            TONE GUIDELINES:
            ✅ Use: "I noticed", "I'd love to", "Would you be open", "I think", "It seems like"
            ✅ Sound curious and helpful, not salesy
            ✅ Reference specific details from their profile
            ✅ Keep paragraphs short (2-3 sentences max)
            
            ❌ AVOID these robotic phrases:
            - "I came across your profile"
            - "I hope this email finds you well"
            - "I wanted to reach out"
            - "leverage", "solutions", "synergy", "circle back"
            - "Best regards" or "Sincerely" (signature will be added separately)
            - Any corporate jargon or buzzwords
            
            CRITICAL: Write like a human reaching out to another human they respect.
            Be warm, genuine, and conversational. No signature or formal closing needed."""),
            ("user", """Generate a warm, conversational email to this person:
            
            Target: {target_name} at {target_company}
            Their role: {headline}
            
            🤝 CONNECTION CONTEXT (use this prominently in your opening!):
            {connection_context}
            
            What stood out about them:
            {talking_points}
            
            Challenges they might face:
            {pain_points}
            
            How we might help:
            {product_matches}
            
            🎯 PROPOSAL MATCHING POINTS (use these prominently!):
            {proposal_matches}
            
            Write a genuine, human email that feels personal and conversational.
            Start with "Hi {target_name}," and IMMEDIATELY reference how you know them.
            Keep it under 150 words. If proposal matches are provided, weave them naturally.
            NO signature or formal closing - just end with a friendly invitation to connect:""")
        ])
        
        chain = prompt | self.llm
        
        # Separate proposal matches from regular talking points
        all_talking_points = context.get("talking_points", [])
        proposal_matches = [tp for tp in all_talking_points if isinstance(tp, str) and 
                           ("proposal" in tp.lower() or "opportunity" in tp.lower() or 
                            "offer" in tp.lower() or "position" in tp.lower())]
        regular_talking_points = [tp for tp in all_talking_points if tp not in proposal_matches]
        
        response = await chain.ainvoke({
            "target_name": target_name,
            "target_company": context["target_company"],
            "headline": context["headline"],
            "connection_context": context.get("connection_context") or "We're both in the same industry",
            "talking_points": "\n".join(f"- {tp}" for tp in regular_talking_points) if regular_talking_points else "- Professional achievements",
            "pain_points": "\n".join(f"- {pp}" for pp in context["pain_points"]) if context.get("pain_points") else "- Industry challenges",
            "product_matches": "\n".join(
                f"- {pm['feature'][:100]}" for pm in context["product_matches"]
            ) if context.get("product_matches") else "- N/A",
            "proposal_matches": "\n".join(f"🎯 {pm}" for pm in proposal_matches) if proposal_matches else "None - use general approach"
        })
        
        return response.content.strip()
    
    async def _generate_email_with_feedback(
        self,
        context: Dict,
        target_name: str,
        previous_email: str,
        human_feedback: str
    ) -> str:
        """Generate improved email based on human feedback."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a master at writing warm, human, conversational emails
            that sound like they're from a real person, not a robot or salesperson.
            
            You're EXCELLENT at taking feedback and improving emails while keeping them:
            - Warm and genuine
            - Conversational (like talking to a colleague)
            - Brief and respectful of time (120-150 words)
            - Personal and specific to the recipient
            
            PERSONALIZATION WITH PROPOSAL MATCHING:
            - If "PROPOSAL MATCH:" points are provided, these are GOLD - use them prominently!
            - These show specific connections between what you offer and their needs
            - Weave them naturally into the conversation
            
            CRITICAL RULES:
            ✅ Start with "Hi [Name],"
            ✅ Use natural, conversational language with contractions
            ✅ Keep paragraphs short (2-3 sentences)
            ✅ Sound curious and helpful, not salesy
            ✅ Apply the feedback thoughtfully
            
            ❌ NEVER use:
            - Corporate jargon ("leverage", "solutions", "synergy")
            - Robotic phrases ("I hope this finds you well", "I wanted to reach out")
            - Formal closings (signature added separately)
            - Generic compliments
            
            Focus on being genuinely helpful and human."""),
            ("user", """Previous email:
            {previous_email}
            
            What needs improvement:
            {human_feedback}
            
            Context:
            Target: {target_name} at {target_company}
            Role: {headline}
            
            🤝 CONNECTION CONTEXT (reference this in your opening):
            {connection_context}
            
            Talking Points:
            {talking_points}
            
            Pain Points:
            {pain_points}
            
            How we help:
            {product_matches}
            
            🎯 PROPOSAL MATCHING POINTS (use these prominently!):
            {proposal_matches}
            
            Rewrite the email applying the feedback. Keep it warm, conversational,
            and under 150 words. Start with "Hi {target_name}," and NO signature:""")
        ])
        
        chain = prompt | self.llm
        
        # Separate proposal matches from regular talking points
        all_talking_points = context.get("talking_points", [])
        proposal_matches = [tp for tp in all_talking_points if isinstance(tp, str) and
                           ("proposal" in tp.lower() or "opportunity" in tp.lower() or
                            "offer" in tp.lower() or "position" in tp.lower())]
        regular_talking_points = [tp for tp in all_talking_points if tp not in proposal_matches]
        
        response = await chain.ainvoke({
            "previous_email": previous_email,
            "human_feedback": human_feedback,
            "target_name": target_name,
            "target_company": context["target_company"],
            "headline": context["headline"],
            "connection_context": context.get("connection_context") or "We're both in the same industry",
            "talking_points": "\n".join(f"- {tp}" for tp in regular_talking_points) if regular_talking_points else "- Professional achievements",
            "pain_points": "\n".join(f"- {pp}" for pp in context["pain_points"]) if context.get("pain_points") else "- Industry challenges",
            "product_matches": "\n".join(
                f"- {pm['feature'][:100]}" for pm in context["product_matches"]
            ) if context.get("product_matches") else "- N/A",
            "proposal_matches": "\n".join(f"🎯 {pm}" for pm in proposal_matches) if proposal_matches else "None - use general approach"
        })
        return response.content.strip()
    
    async def _generate_subject(self, context: Dict, target_name: str) -> str:
        """Generate compelling subject line."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Generate a natural, conversational subject line that sounds human.
            
            GUIDELINES:
            - Use their name or company naturally
            - Ask a question OR make a personal observation
            - Keep it casual and curious (not salesy)
            - Under 50 characters
            - No emojis, no ALL CAPS, no "Re:" tricks
            
            GOOD EXAMPLES:
            ✅ "Quick question about [Company]"
            ✅ "[Name], thought you'd find this interesting"
            ✅ "Loved your recent work at [Company]"
            ✅ "Quick idea for [Company]"
            ✅ "[Name] - quick chat?"
            
            BAD EXAMPLES:
            ❌ "Revolutionize Your Business!"
            ❌ "I have a solution for you"
            ❌ "Re: Following up"
            ❌ Any corporate buzzwords
            
            Return ONLY the subject line - nothing else."""),
            ("user", """Person: {target_name}
            Company: {target_company}
            Role: {headline}
            
            Generate a natural, human subject line:""")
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
    
    def _add_signature(self, email_body: str) -> str:
        """
        Add custom signature to the email.
        
        Args:
            email_body: The generated email body
            
        Returns:
            Email body with signature appended
        """
        # Remove any existing signature first to avoid duplicates
        email_body = self._remove_signature(email_body)
        return email_body + self.signature
    
    def _remove_signature(self, email_body: str) -> str:
        """
        Remove signature from email body if present.
        
        Args:
            email_body: Email body that might contain a signature
            
        Returns:
            Email body without signature
        """
        # Check if our custom signature is already in the email
        if self.signature and self.signature.strip() in email_body:
            # Remove it
            email_body = email_body.replace(self.signature, "")
        
        # Also remove common signature markers that LLM might add
        common_markers = ["Best regards", "Sincerely", "Regards", "Thanks", "Cheers", "Best,"]
        lines = email_body.split("\n")
        
        # Find where signature might start
        for i, line in enumerate(lines):
            stripped_line = line.strip()
            if any(stripped_line.startswith(marker) for marker in common_markers):
                # Check if this looks like a signature (near the end)
                if i >= len(lines) - 8:  # Within last 8 lines
                    email_body = "\n".join(lines[:i])
                    break
        
        return email_body.strip()
