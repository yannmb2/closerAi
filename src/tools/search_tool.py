"""
Search tool for finding information using Google Search API.
"""
from typing import List, Dict
import httpx
from loguru import logger

from src.config import settings


class SearchTool:
    """Tool for performing web searches using Serper API."""
    
    def __init__(self):
        self.api_key = settings.serper_api_key
        self.base_url = "https://google.serper.dev/search"
    
    async def search(
        self,
        query: str,
        num_results: int = 5,
        search_type: str = "search"
    ) -> List[Dict]:
        """
        Perform a web search.
        
        Args:
            query: Search query
            num_results: Number of results to return
            search_type: Type of search ('search', 'news', 'images')
            
        Returns:
            List of search results
        """
        if not self.api_key:
            logger.warning("Serper API key not configured")
            return []
            
        try:
            logger.info(f"Searching for: {query}")
            
            headers = {
                "X-API-KEY": self.api_key,
                "Content-Type": "application/json"
            }
            
            payload = {
                "q": query,
                "num": num_results
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.base_url,
                    json=payload,
                    headers=headers,
                    timeout=30.0
                )
                response.raise_for_status()
                data = response.json()
            
            results = []
            for item in data.get("organic", [])[:num_results]:
                results.append({
                    "title": item.get("title", ""),
                    "link": item.get("link", ""),
                    "snippet": item.get("snippet", "")
                })
            
            logger.info(f"Found {len(results)} search results")
            return results
            
        except Exception as e:
            logger.error(f"Error performing search: {str(e)}")
            return []
    
    async def search_company(self, company_name: str) -> List[Dict]:
        """Search for company information."""
        query = f"{company_name} company news recent"
        return await self.search(query, num_results=5)
    
    async def search_person(self, person_name: str, company: str = "") -> List[Dict]:
        """Search for person information."""
        query = f"{person_name} {company}".strip()
        return await self.search(query, num_results=5)
