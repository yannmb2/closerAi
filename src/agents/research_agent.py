"""
Research agent for gathering information about targets.
"""
from typing import Dict
from langchain_core.prompts import ChatPromptTemplate

from src.agents.base_agent import BaseAgent
from src.state import AgentState
from src.tools import WebScraperTool, LinkedInScraperTool, SearchTool


class ResearchAgent(BaseAgent):
    """Agent responsible for researching target information."""
    
    def __init__(self):
        super().__init__(name="ResearchAgent")
        self.web_scraper = WebScraperTool()
        self.linkedin_scraper = LinkedInScraperTool()
        self.search_tool = SearchTool()
    
    async def execute(self, state: AgentState) -> Dict:
        """
        Research target information from various sources.
        
        Args:
            state: Current workflow state
            
        Returns:
            State updates with research findings
        """
        self.log_step("Starting research phase")
        
        # Safety check for feedback scenarios where state might be incomplete
        if not state.get("target_name"):
            self.log_step("Research agent called without target_name - likely a feedback continuation issue")
            # Return empty research data - this shouldn't happen in normal flow
            return {
                "messages": ["Research Agent: Skipped research (feedback continuation)"],
                "current_step": "research",
                "target_profile": {"name": "Unknown", "company": "Unknown"},
                "linkedin_data": None,
                "website_content": None,
                "blog_posts": [],
                "recent_activities": []
            }
        
        target_name = state["target_name"]
        target_company = state["target_company"]
        linkedin_url = state.get("target_linkedin_url")
        website_url = state.get("target_website")
        
        # Initialize results
        updates = {
            "messages": [f"Research Agent: Starting research on {target_name}"],
            "current_step": "research"
        }
        
        # 1. LinkedIn research
        if linkedin_url:
            self.log_step(f"Researching LinkedIn profile: {linkedin_url}")
            linkedin_data = await self.linkedin_scraper.get_profile(linkedin_url)
            recent_posts = await self.linkedin_scraper.get_recent_posts(
                linkedin_url,
                limit=5
            )
            
            updates["linkedin_data"] = linkedin_data
            updates["recent_activities"] = [
                post["text"] for post in recent_posts if post["text"]
            ]
        
        # 2. Website research
        if website_url:
            self.log_step(f"Scraping website: {website_url}")
            website_data = await self.web_scraper.scrape_website(website_url)
            updates["website_content"] = website_data.get("content", "")
            
            # Try to extract blog posts
            blog_posts = await self.web_scraper.extract_blog_posts(
                f"{website_url}/blog"
            )
            updates["blog_posts"] = blog_posts
        
        # 3. General web search
        self.log_step("Performing web search for additional context")
        search_results = await self.search_tool.search_person(
            target_name,
            target_company
        )
        
        # Create target profile summary
        updates["target_profile"] = {
            "name": target_name,
            "company": target_company,
            "search_results": search_results[:3]
        }
        
        updates["messages"].append(
            "Research Agent: Completed research phase"
        )
        
        self.log_step("Research phase completed")
        return updates
