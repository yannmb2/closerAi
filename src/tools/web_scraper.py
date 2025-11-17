"""
Web scraping tool for extracting content from websites.
"""
from typing import Optional, Dict
import httpx
from bs4 import BeautifulSoup
from trafilatura import fetch_url, extract
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential


class WebScraperTool:
    """Tool for scraping and extracting content from websites."""
    
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10)
    )
    async def scrape_website(self, url: str) -> Dict[str, str]:
        """
        Scrape a website and extract main content.
        
        Args:
            url: Website URL to scrape
            
        Returns:
            Dictionary with extracted content and metadata
        """
        try:
            logger.info(f"Scraping website: {url}")
            
            # Use trafilatura for main content extraction
            downloaded = fetch_url(url)
            if not downloaded:
                raise ValueError(f"Failed to download content from {url}")
                
            text = extract(
                downloaded,
                include_comments=False,
                include_tables=True,
                no_fallback=False
            )
            
            # Also get metadata with BeautifulSoup
            soup = BeautifulSoup(downloaded, 'html.parser')
            
            title = soup.title.string if soup.title else ""
            description = ""
            if soup.find("meta", {"name": "description"}):
                description = soup.find("meta", {"name": "description"}).get("content", "")
                
            return {
                "url": url,
                "title": title,
                "description": description,
                "content": text or "",
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Error scraping {url}: {str(e)}")
            return {
                "url": url,
                "title": "",
                "description": "",
                "content": "",
                "success": False,
                "error": str(e)
            }
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10)
    )
    async def extract_blog_posts(self, url: str, max_posts: int = 5) -> list:
        """
        Extract recent blog posts from a website.
        
        Args:
            url: Blog URL to scrape
            max_posts: Maximum number of posts to extract
            
        Returns:
            List of blog post dictionaries
        """
        try:
            logger.info(f"Extracting blog posts from: {url}")
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url)
                response.raise_for_status()
                
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Try to find article links (this is generic, may need customization)
            articles = []
            article_tags = soup.find_all(['article', 'div'], class_=lambda x: x and 'post' in x.lower())
            
            for article in article_tags[:max_posts]:
                title_tag = article.find(['h1', 'h2', 'h3', 'a'])
                link_tag = article.find('a', href=True)
                
                if title_tag and link_tag:
                    articles.append({
                        "title": title_tag.get_text(strip=True),
                        "link": link_tag['href'],
                        "snippet": article.get_text(strip=True)[:200]
                    })
                    
            return articles
            
        except Exception as e:
            logger.error(f"Error extracting blog posts from {url}: {str(e)}")
            return []
