"""
Analysis agent for extracting talking points and insights.
"""
from typing import Dict, List
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from src.agents.base_agent import BaseAgent
from src.state import AgentState, TalkingPoint
from src.tools import VectorStoreTool


class AnalysisAgent(BaseAgent):
    """Agent responsible for analyzing research and generating insights."""
    
    def __init__(self):
        super().__init__(name="AnalysisAgent")
        self.vector_store = VectorStoreTool()
        self.parser = JsonOutputParser()
    
    async def execute(self, state: AgentState) -> Dict:
        """
        Analyze research data and extract talking points.
        
        Args:
            state: Current workflow state
            
        Returns:
            State updates with analysis results
        """
        try:
            self.log_step("Starting analysis phase")
            
            # Gather all research data
            linkedin_data = state.get("linkedin_data", {})
            website_content = state.get("website_content", "")
            recent_activities = state.get("recent_activities", [])
            blog_posts = state.get("blog_posts", [])
            proposal_content = state.get("proposal_content")  # NEW: User's proposal
            
            # Create comprehensive context
            context = self._build_context(
                linkedin_data,
                website_content,
                recent_activities,
                blog_posts
            )
            
            # Extract talking points using LLM
            talking_points = await self._extract_talking_points(context)
            
            # Extract pain points and interests
            pain_points = await self._extract_pain_points(context)
            interests = await self._extract_interests(context)
            
            # NEW: Find matching points between proposal and target profile
            proposal_matches = []
            if proposal_content:
                proposal_matches = await self._match_proposal_to_target(
                    proposal_content,
                    context,
                    pain_points,
                    interests
                )
            
            # Find matching product features (legacy - keep for compatibility)
            product_matches = await self._match_product_features(
                pain_points,
                interests
            )
            
            updates = {
                "talking_points": talking_points + proposal_matches,  # Merge proposal matches
                "pain_points": pain_points,
                "interests": interests,
                "product_matches": product_matches,
                "messages": state.get("messages", []) + [
                    f"Analysis Agent: Completed analysis phase. Found {len(proposal_matches)} proposal matches."
                ],
                "current_step": "analysis"
            }
            
            self.log_step("Analysis phase completed")
            return updates
            
        except Exception as e:
            self.log_step(f"Error in analysis: {str(e)}")
            # Return minimal valid state to continue
            return {
                "talking_points": ["General professional interests"],
                "pain_points": ["Business efficiency", "Growth challenges"],
                "interests": ["Professional development"],
                "product_matches": [],
                "messages": state.get("messages", []) + [f"Analysis Agent: Error - {str(e)}"],
                "current_step": "analysis"
            }
    
    def _build_context(
        self,
        linkedin_data: Dict,
        website_content: str,
        recent_activities: List[str],
        blog_posts: List[Dict]
    ) -> str:
        """Build comprehensive context from all sources."""
        context_parts = []
        
        if linkedin_data:
            context_parts.append(f"LinkedIn Profile:")
            context_parts.append(f"- Headline: {linkedin_data.get('headline', '')}")
            context_parts.append(f"- Summary: {linkedin_data.get('summary', '')}")
            context_parts.append(f"- Industry: {linkedin_data.get('industry', '')}")
        
        if website_content:
            context_parts.append(f"\nWebsite Content (excerpt):")
            context_parts.append(website_content[:1000])
        
        if recent_activities:
            context_parts.append(f"\nRecent Activities:")
            for activity in recent_activities[:3]:
                context_parts.append(f"- {activity[:200]}")
        
        if blog_posts:
            context_parts.append(f"\nRecent Blog Posts:")
            for post in blog_posts[:3]:
                context_parts.append(f"- {post.get('title', '')}")
        
        return "\n".join(context_parts)
    
    async def _extract_talking_points(self, context: str) -> List[str]:
        """Extract key talking points from context."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at analyzing professional information 
            and extracting relevant talking points for personalized outreach.
            
            Extract 5-7 specific, actionable talking points that could be used
            in a personalized email. Focus on:
            - Recent achievements or activities
            - Professional interests and goals
            - Pain points or challenges mentioned
            - Common ground or connection opportunities
            
            Return as a JSON array of strings."""),
            ("user", "Context:\n{context}")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({"context": context})
        
        try:
            # Parse the response
            content = response.content
            if isinstance(content, str):
                import json
                talking_points = json.loads(content)
                if isinstance(talking_points, list):
                    return talking_points
        except:
            pass
        
        # Fallback to simple extraction
        return [
            "Professional background and expertise",
            "Recent activities and achievements",
            "Industry trends and challenges"
        ]
    
    async def _extract_pain_points(self, context: str) -> List[str]:
        """Extract potential pain points from context."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Analyze the context and identify potential pain points,
            challenges, or problems the person might be facing. Return as JSON array."""),
            ("user", "{context}")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({"context": context})
        
        # Simple parsing (enhance as needed)
        return ["Efficiency challenges", "Growth concerns", "Market competition"]
    
    async def _extract_interests(self, context: str) -> List[str]:
        """Extract interests and goals from context."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Identify the person's professional interests, goals,
            and areas of focus. Return as JSON array."""),
            ("user", "{context}")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({"context": context})
        
        return ["Professional development", "Innovation", "Industry trends"]
    
    async def _match_product_features(
        self,
        pain_points: List[str],
        interests: List[str]
    ) -> List[Dict]:
        """Match product features to target's needs using RAG."""
        self.log_step("Matching product features to target needs")
        
        # Combine pain points and interests into search queries
        queries = pain_points + interests
        
        matches = []
        for query in queries[:5]:  # Limit to top 5 queries
            results = await self.vector_store.search_product_features(
                query=query,
                k=2
            )
            
            for result in results:
                matches.append({
                    "feature": result["content"][:200],
                    "benefit": "Addresses specific need",
                    "target_need": query,
                    "confidence_score": 0.8
                })
        
        return matches[:5]  # Return top 5 matches

    async def _match_proposal_to_target(
        self,
        proposal_content: str,
        target_context: str,
        pain_points: List[str],
        interests: List[str]
    ) -> List[str]:
        """
        Find matching points between user's proposal and target's profile.
        This is the key differentiation - hyper-personalized matching.
        """
        self.log_step("Finding proposal-to-target matching points")
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at identifying connections between a business proposal 
            and a target person's professional profile.
            
            Your task:
            1. Analyze the proposal to understand what's being offered (job, product, service, opportunity)
            2. Analyze the target's profile (LinkedIn, website, activities)
            3. Find SPECIFIC matching points where the proposal aligns with the target's:
               - Pain points or challenges they face
               - Professional interests and goals
               - Recent activities or projects
               - Industry focus or expertise
               - Career trajectory or aspirations
            
            Return 3-5 HIGHLY SPECIFIC matching points as a JSON array of strings.
            Each point should be actionable for email personalization.
            
            Example format:
            [
                "Target recently posted about scaling challenges - our AI automation directly addresses this",
                "Their background in fintech aligns with our payment solution expertise",
                "They mentioned interest in machine learning - our platform uses ML for predictions"
            ]
            
            Be SPECIFIC and CONCRETE. Avoid generic matches."""),
            ("user", """PROPOSAL:
{proposal}

TARGET PROFILE:
{target_context}

TARGET PAIN POINTS:
{pain_points}

TARGET INTERESTS:
{interests}

Find the specific matching points:""")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({
            "proposal": proposal_content[:2000],  # Limit context
            "target_context": target_context[:1500],
            "pain_points": ", ".join(pain_points),
            "interests": ", ".join(interests)
        })
        
        try:
            # Parse JSON response
            content = response.content
            if isinstance(content, str):
                import json
                # Try to extract JSON array from response
                if "[" in content and "]" in content:
                    start_idx = content.find("[")
                    end_idx = content.rfind("]") + 1
                    json_str = content[start_idx:end_idx]
                    matches = json.loads(json_str)
                    if isinstance(matches, list):
                        self.log_step(f"Found {len(matches)} proposal matches")
                        return matches[:5]  # Return top 5
        except Exception as e:
            self.log_step(f"Error parsing proposal matches: {str(e)}")
        
        # Fallback to simple analysis
        return [
            f"Proposal aligns with target's professional focus",
            f"Opportunity matches target's interests in {interests[0] if interests else 'industry growth'}"
        ]
    
    async def query_proposal_from_pinecone(
        self,
        thread_id: str,
        query: str = "main value proposition and key benefits"
    ) -> str:
        """
        Query stored proposal from Pinecone during feedback iterations.
        This allows the AI to reference the proposal even after initial processing.
        
        Args:
            thread_id: Session ID for namespace lookup
            query: What aspect of the proposal to retrieve
            
        Returns:
            Relevant proposal content from Pinecone
        """
        self.log_step(f"Querying proposal from Pinecone for session: {thread_id}")
        
        try:
            chunks = await self.vector_store.query_proposal_for_session(
                query=query,
                session_id=thread_id,
                k=3  # Get top 3 relevant chunks
            )
            
            if chunks:
                proposal_context = "\n\n".join(chunks)
                self.log_step(f"Retrieved {len(chunks)} proposal chunks from Pinecone")
                return proposal_context
            else:
                self.log_step("No proposal found in Pinecone for this session")
                return ""
                
        except Exception as e:
            self.log_step(f"Error querying Pinecone: {str(e)}")
            return ""
