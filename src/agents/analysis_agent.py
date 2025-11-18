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
            
            # NEW: Query Pinecone for relevant proposal chunks based on target's interests
            proposal_matches = []
            thread_id = state.get("thread_id")
            
            # DEBUG: Log what we have
            self.log_step(f"🔍 DEBUG - thread_id: {thread_id}")
            self.log_step(f"🔍 DEBUG - proposal_content exists: {bool(proposal_content)}")
            self.log_step(f"🔍 DEBUG - proposal_content length: {len(proposal_content) if proposal_content else 0}")
            
            if thread_id and proposal_content:
                self.log_step(f"Querying Pinecone for proposal matches (thread: {thread_id})")
                
                # Build search query from target's interests and pain points
                search_query = " ".join(interests[:3] + pain_points[:2])
                if not search_query.strip():
                    search_query = f"{state.get('target_company')} professional interests"
                
                self.log_step(f"🔍 Search query: '{search_query}'")
                
                # Query Pinecone for relevant proposal chunks
                proposal_chunks = await self.vector_store.query_proposal_for_session(
                    query=search_query,
                    session_id=thread_id,
                    k=5  # Get top 5 relevant chunks
                )
                
                if proposal_chunks:
                    self.log_step(f"✅ Found {len(proposal_chunks)} relevant proposal chunks from Pinecone")
                    
                    # Combine chunks into proposal context
                    proposal_context = "\n\n".join(proposal_chunks)
                    
                    # Match proposal to target profile
                    proposal_matches = await self._match_proposal_to_target(
                        proposal_context,  # Use Pinecone chunks, not raw text
                        context,
                        pain_points,
                        interests,
                        state.get("target_company", "their company")
                    )
                else:
                    self.log_step("⚠️ No proposal chunks found in Pinecone - using direct matching")
                    # Fallback to direct matching with truncated proposal
                    proposal_matches = await self._match_proposal_to_target(
                        proposal_content[:2000],
                        context,
                        pain_points,
                        interests,
                        state.get("target_company", "their company")
                    )
            elif proposal_content and not thread_id:
                self.log_step("⚠️ No thread_id - cannot query Pinecone, using direct matching")
                proposal_matches = await self._match_proposal_to_target(
                    proposal_content[:2000],
                    context,
                    pain_points,
                    interests,
                    state.get("target_company", "their company")
                )
            
            # Find matching product features (legacy - keep for compatibility)
            product_matches = await self._match_product_features(
                pain_points,
                interests
            )
            
            # Combine all talking points
            all_talking_points = talking_points.copy()
            if proposal_matches:
                # Prefix proposal matches so email writer knows they're special
                prefixed_matches = [f"PROPOSAL MATCH: {match}" for match in proposal_matches]
                all_talking_points.extend(prefixed_matches)
            
            self.log_step(f"📊 Analysis complete: {len(talking_points)} talking points + {len(proposal_matches)} proposal matches")
            
            updates = {
                "talking_points": all_talking_points,
                "pain_points": pain_points,
                "interests": interests,
                "product_matches": product_matches,
                "proposal_matches": proposal_matches,  # Store separately for tracking
                "messages": state.get("messages", []) + [
                    f"Analysis Agent: Found {len(talking_points)} talking points, {len(proposal_matches)} proposal matches, {len(product_matches)} product features"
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
            and extracting SPECIFIC, EVIDENCE-BASED talking points for personalized outreach.
            
            Extract 5-7 specific, actionable talking points that could be used
            in a personalized email. Focus on:
            - Recent achievements or activities (with dates if available)
            - Professional interests and goals (based on posts, articles, projects)
            - Challenges or problems mentioned explicitly
            - Common ground or connection opportunities
            
            CRITICAL RULES:
            - Every talking point must be SPECIFIC with evidence from context
            - Include DATES or TIMEFRAMES when available ("Launched course in Nov 2024")
            - Reference SPECIFIC projects, posts, or activities
            - If context is insufficient, return fewer points (quality > quantity)
            - NO generic statements without evidence
            
            Return ONLY a valid JSON array of strings. Example:
            ["Launched new Transformers course on Nov 10, 2024", "Spoke at NeurIPS 2024 about AI safety", "Posted about scaling education challenges on LinkedIn"]
            
            If context is empty, return: []"""),
            ("user", "Context:\n{context}\n\nExtract specific talking points as JSON array:")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({"context": context})
        
        try:
            # Parse the response
            content = response.content
            if isinstance(content, str):
                import json
                # Extract JSON array from response
                if "[" in content and "]" in content:
                    start_idx = content.find("[")
                    end_idx = content.rfind("]") + 1
                    json_str = content[start_idx:end_idx]
                    talking_points = json.loads(json_str)
                    if isinstance(talking_points, list) and len(talking_points) > 0:
                        return talking_points[:7]  # Top 7
        except Exception as e:
            self.log_step(f"Error parsing talking points: {str(e)}")
        
        # Return empty if no valid talking points
        return []
    
    async def _extract_pain_points(self, context: str) -> List[str]:
        """Extract potential pain points from context."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at analyzing professional information to identify pain points.
            
            Analyze the provided context and identify 3-5 SPECIFIC pain points, challenges, or problems 
            this person might actually be facing based on EVIDENCE in the context.
            
            CRITICAL RULES:
            - Only mention pain points you can PROVE from the context
            - Be SPECIFIC - "scaling AI education to millions" not "growth concerns"
            - If no clear pain points exist, return an empty array []
            - NO generic assumptions or fabrications
            
            Return ONLY a valid JSON array of strings. Example:
            ["Scaling online courses to handle 10x growth", "Maintaining engagement in large cohorts"]
            
            If context is empty or contains no pain points, return: []"""),
            ("user", "Context:\n{context}\n\nExtract specific pain points as JSON array:")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({"context": context})
        
        try:
            content = response.content
            if isinstance(content, str):
                import json
                # Extract JSON array from response
                if "[" in content and "]" in content:
                    start_idx = content.find("[")
                    end_idx = content.rfind("]") + 1
                    json_str = content[start_idx:end_idx]
                    pain_points = json.loads(json_str)
                    if isinstance(pain_points, list) and len(pain_points) > 0:
                        return pain_points[:5]  # Top 5
        except Exception as e:
            self.log_step(f"Error parsing pain points: {str(e)}")
        
        # Return empty if no valid pain points found
        return []
    
    async def _extract_interests(self, context: str) -> List[str]:
        """Extract interests and goals from context."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at analyzing professional information to identify interests.
            
            Analyze the provided context and identify 3-5 SPECIFIC professional interests, goals,
            or areas of focus based on EVIDENCE in the context.
            
            CRITICAL RULES:
            - Only mention interests you can PROVE from the context (posts, articles, projects, statements)
            - Be SPECIFIC - "AI safety and responsible ML development" not "Innovation"
            - If no clear interests exist, return an empty array []
            - NO generic assumptions or fabrications
            
            Return ONLY a valid JSON array of strings. Example:
            ["Democratizing AI education", "Scaling online learning platforms", "Applied machine learning"]
            
            If context is empty or contains no interests, return: []"""),
            ("user", "Context:\n{context}\n\nExtract specific interests as JSON array:")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({"context": context})
        
        try:
            content = response.content
            if isinstance(content, str):
                import json
                # Extract JSON array from response
                if "[" in content and "]" in content:
                    start_idx = content.find("[")
                    end_idx = content.rfind("]") + 1
                    json_str = content[start_idx:end_idx]
                    interests = json.loads(json_str)
                    if isinstance(interests, list) and len(interests) > 0:
                        return interests[:5]  # Top 5
        except Exception as e:
            self.log_step(f"Error parsing interests: {str(e)}")
        
        # Return empty if no valid interests found
        return []
    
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
        interests: List[str],
        target_company: str = "their company"
    ) -> List[str]:
        """
        Find matching points between user's proposal and target's profile.
        This is the key differentiation - hyper-personalized matching.
        """
        self.log_step("Finding proposal-to-target matching points")
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at finding relevant connections between 
            a business proposal and a target person's professional profile.
            
            TASK: Find 2-5 SPECIFIC ways the proposal could be relevant to this person.
            
            INSTRUCTIONS:
            1. Look for DIRECT connections between what's offered and their role/industry
            2. Consider how the proposal could solve problems they likely face in their position
            3. Find overlaps between proposal benefits and their professional interests
            4. Be specific but reasonable - don't require perfect evidence for every connection
            
            GOOD MATCHES examples:
            [
                "Your sales automation platform could help TamTam streamline their client outreach process",
                "The contact generation features would be valuable for their business development efforts",
                "Account research capabilities align with TamTam's need for better client intelligence"
            ]
            
            FORMATTING: Return a JSON array of 2-5 specific, actionable connection points.
            Focus on VALUE and RELEVANCE, not just perfect evidence matching.
            If you can't find ANY reasonable connections, return [].
            """),
            ("user", """PROPOSAL (what you're offering):
{proposal}

TARGET PROFILE:
Name: Working at {target_company}
Role/Industry: {target_context}

KNOWN PAIN POINTS:
{pain_points}

PROFESSIONAL INTERESTS:
{interests}

Find 2-5 specific ways your proposal could be relevant to this person's work.
Return as JSON array:""")
        ])
        
        chain = prompt | self.llm
        response = await chain.ainvoke({
            "proposal": proposal_content[:2000],  # Limit context
            "target_company": target_company,
            "target_context": target_context[:1000],
            "pain_points": ", ".join(pain_points) if pain_points else "Business growth and efficiency challenges",
            "interests": ", ".join(interests) if interests else "Professional development and business growth"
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
        
        # If no valid matches found, return empty array (don't fabricate matches)
        self.log_step("No strong proposal-to-target matches found - returning empty")
        return []
    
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
