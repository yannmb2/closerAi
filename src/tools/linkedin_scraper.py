"""
LinkedIn scraper tool for extracting profile and activity data using Apify.
"""
from typing import Optional, Dict, List
from apify_client import ApifyClient
from loguru import logger

from src.config import settings


class LinkedInScraperTool:
    """Tool for scraping LinkedIn profiles and posts using Apify."""
    
    def __init__(self, apify_token: Optional[str] = None):
        """
        Initialize LinkedIn scraper with Apify.
        
        Args:
            apify_token: Apify API token (defaults to settings)
        """
        self.client = None
        token = apify_token or settings.apify_api_token
        
        if token:
            try:
                self.client = ApifyClient(token)
                logger.info("Apify client initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize Apify client: {str(e)}")
    
    async def get_profile(self, profile_url: str) -> Dict:
        """
        Extract LinkedIn profile information using Apify.
        
        Args:
            profile_url: LinkedIn profile URL
            
        Returns:
            Dictionary with profile information
        """
        if not self.client:
            logger.warning("Apify client not initialized. Returning empty profile.")
            return self._empty_profile()
            
        try:
            logger.info(f"Fetching LinkedIn profile via Apify: {profile_url}")
            
            # Prepare Actor input
            run_input = {
                "profileUrls": [profile_url]
            }
            
            # Run the Actor and wait for it to finish
            run = self.client.actor("dev_fusion/linkedin-profile-scraper").call(
                run_input=run_input
            )
            
            # Fetch results from the dataset
            items = list(self.client.dataset(run["defaultDatasetId"]).iterate_items())
            
            if not items:
                logger.warning("No profile data returned from Apify")
                return self._empty_profile()
            
            profile = items[0]  # Get first profile
            
            # Extract and format the data
            return {
                "name": profile.get('fullName', ''),
                "headline": profile.get('headline', ''),
                "summary": profile.get('summary', ''),
                "location": profile.get('location', ''),
                "industry": profile.get('industry', ''),
                "experience": self._extract_experience_apify(
                    profile.get('positions', [])
                ),
                "education": self._extract_education_apify(
                    profile.get('schools', [])
                ),
                "skills": profile.get('skills', []),
                "profile_url": profile_url
            }
            
        except Exception as e:
            logger.error(f"Error fetching LinkedIn profile from Apify: {str(e)}")
            return self._empty_profile()
    
    async def get_recent_posts(self, profile_url: str, limit: int = 10) -> List[Dict]:
        """
        Extract recent LinkedIn posts from a profile using Apify.
        
        Args:
            profile_url: LinkedIn profile URL
            limit: Maximum number of posts to retrieve
            
        Returns:
            List of post dictionaries
        """
        if not self.client:
            logger.warning("Apify client not initialized. Returning empty posts.")
            return []
            
        try:
            logger.info(f"Fetching LinkedIn posts via Apify for: {profile_url}")
            
            # The profile scraper may include recent posts
            # If not available, return empty list
            # Note: You may need a different Apify actor for posts specifically
            
            run_input = {
                "profileUrls": [profile_url]
            }
            
            run = self.client.actor("dev_fusion/linkedin-profile-scraper").call(
                run_input=run_input
            )
            
            items = list(self.client.dataset(run["defaultDatasetId"]).iterate_items())
            
            if not items:
                return []
            
            profile = items[0]
            posts = profile.get('posts', [])
            
            return [
                {
                    "text": post.get('text', ''),
                    "likes": post.get('totalReactionCount', 0),
                    "comments": post.get('commentsCount', 0),
                    "timestamp": post.get('postedAt', '')
                }
                for post in posts[:limit]
            ]
            
        except Exception as e:
            logger.error(f"Error fetching LinkedIn posts from Apify: {str(e)}")
            return []
    
    def _extract_experience_apify(self, positions: List) -> List[Dict]:
        """Extract relevant experience information from Apify data."""
        return [
            {
                "title": pos.get('title', ''),
                "company": pos.get('companyName', ''),
                "description": pos.get('description', ''),
                "duration": f"{pos.get('start', '')} - {pos.get('end', 'Present')}"
            }
            for pos in positions[:3]  # Get top 3 experiences
        ]
    
    def _extract_education_apify(self, schools: List) -> List[Dict]:
        """Extract education information from Apify data."""
        return [
            {
                "school": school.get('schoolName', ''),
                "degree": school.get('degreeName', ''),
                "field": school.get('fieldOfStudy', ''),
                "year": school.get('end', '')
            }
            for school in schools
        ]
    
    def _empty_profile(self) -> Dict:
        """Return empty profile structure."""
        return {
            "name": "",
            "headline": "",
            "summary": "",
            "location": "",
            "industry": "",
            "experience": [],
            "education": [],
            "skills": [],
            "profile_url": ""
        }
