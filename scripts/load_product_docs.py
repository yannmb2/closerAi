"""
Utility script to populate Pinecone with product documentation.
"""
import asyncio
from pathlib import Path
from typing import List, Dict
from loguru import logger

from src.tools import VectorStoreTool
from src.config import settings


class ProductDocsLoader:
    """Load and index product documentation."""
    
    def __init__(self):
        self.vector_store = VectorStoreTool()
    
    async def load_from_directory(self, docs_path: str):
        """
        Load product docs from a directory and index them.
        
        Args:
            docs_path: Path to directory containing product docs
        """
        logger.info(f"Loading product docs from: {docs_path}")
        
        docs_dir = Path(docs_path)
        if not docs_dir.exists():
            logger.error(f"Directory not found: {docs_path}")
            return
        
        # Find all markdown/text files
        doc_files = list(docs_dir.glob("**/*.md")) + list(docs_dir.glob("**/*.txt"))
        
        logger.info(f"Found {len(doc_files)} documents")
        
        texts = []
        metadatas = []
        
        for doc_file in doc_files:
            try:
                content = doc_file.read_text(encoding='utf-8')
                
                # Split into chunks (simple chunking)
                chunks = self._chunk_text(content)
                
                for i, chunk in enumerate(chunks):
                    texts.append(chunk)
                    metadatas.append({
                        "source": str(doc_file),
                        "filename": doc_file.name,
                        "chunk_id": i,
                        "doc_type": "product_docs"
                    })
                    
            except Exception as e:
                logger.error(f"Error loading {doc_file}: {str(e)}")
        
        if texts:
            logger.info(f"Indexing {len(texts)} chunks...")
            await self.vector_store.add_documents(
                texts=texts,
                metadatas=metadatas,
                namespace="product_docs"
            )
            logger.info("Indexing complete!")
        else:
            logger.warning("No documents to index")
    
    def _chunk_text(self, text: str, chunk_size: int = 500) -> List[str]:
        """
        Split text into chunks.
        
        Args:
            text: Text to chunk
            chunk_size: Target size for each chunk (in words)
        
        Returns:
            List of text chunks
        """
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)
        
        return chunks
    
    async def load_sample_data(self):
        """Load sample product data for testing."""
        logger.info("Loading sample product data...")
        
        sample_docs = [
            {
                "content": """
                Our AI-powered sales automation platform helps teams close deals faster.
                Features include: automated email sequences, lead scoring, CRM integration,
                and intelligent follow-up recommendations. Perfect for B2B sales teams
                looking to increase efficiency and conversion rates.
                """,
                "metadata": {
                    "source": "product_overview",
                    "category": "automation",
                    "doc_type": "product_docs"
                }
            },
            {
                "content": """
                Advanced analytics dashboard provides real-time insights into your
                sales pipeline. Track key metrics, identify bottlenecks, and optimize
                your outreach strategy. Includes customizable reports and forecasting
                tools to help you make data-driven decisions.
                """,
                "metadata": {
                    "source": "analytics_features",
                    "category": "analytics",
                    "doc_type": "product_docs"
                }
            },
            {
                "content": """
                Seamless integration with popular CRM systems including Salesforce,
                HubSpot, and Pipedrive. Sync contacts, deals, and activities automatically.
                Two-way sync ensures your data is always up-to-date across all platforms.
                Setup takes less than 5 minutes.
                """,
                "metadata": {
                    "source": "integrations",
                    "category": "integrations",
                    "doc_type": "product_docs"
                }
            },
            {
                "content": """
                Personalization at scale: Our AI analyzes prospect data to generate
                highly personalized outreach messages. Uses natural language processing
                to understand context and create relevant, engaging content. Increase
                response rates by up to 3x compared to generic templates.
                """,
                "metadata": {
                    "source": "personalization_features",
                    "category": "personalization",
                    "doc_type": "product_docs"
                }
            },
            {
                "content": """
                Enterprise-grade security and compliance. SOC 2 Type II certified,
                GDPR compliant, and supports SSO/SAML. Your data is encrypted at rest
                and in transit. Dedicated support team available 24/7 for enterprise
                customers.
                """,
                "metadata": {
                    "source": "security_compliance",
                    "category": "security",
                    "doc_type": "product_docs"
                }
            }
        ]
        
        texts = [doc["content"].strip() for doc in sample_docs]
        metadatas = [doc["metadata"] for doc in sample_docs]
        
        await self.vector_store.add_documents(
            texts=texts,
            metadatas=metadatas,
            namespace="product_docs"
        )
        
        logger.info(f"Loaded {len(texts)} sample documents")


async def main():
    """Main function to load product docs."""
    loader = ProductDocsLoader()
    
    # Load sample data for testing
    await loader.load_sample_data()
    
    # Optionally load from directory
    # await loader.load_from_directory("./docs/product")
    
    logger.info("Product docs loading complete!")


if __name__ == "__main__":
    asyncio.run(main())
