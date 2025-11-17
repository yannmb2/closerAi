"""
Pinecone vector store tool for RAG operations.
"""
from typing import List, Dict, Optional
from pinecone import Pinecone, ServerlessSpec
from langchain_openai import OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_core.documents import Document
from loguru import logger

from src.config import settings


class VectorStoreTool:
    """Tool for managing vector store operations with Pinecone."""
    
    def __init__(self):
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=settings.openai_api_key,
            model="text-embedding-3-small"
        )
        
        self.vector_store = None
        self.pc = None
        self.index_name = settings.pinecone_index_name
        
        # Only initialize Pinecone if API key is configured
        if settings.pinecone_api_key:
            try:
                # Initialize Pinecone
                self.pc = Pinecone(api_key=settings.pinecone_api_key)
                
                # Create index if it doesn't exist
                self._ensure_index_exists()
                
                # Initialize vector store
                self.vector_store = PineconeVectorStore(
                    index_name=self.index_name,
                    embedding=self.embeddings,
                    pinecone_api_key=settings.pinecone_api_key
                )
                logger.info("Vector store initialized successfully")
            except Exception as e:
                logger.warning(f"Could not initialize vector store: {e}")
                logger.info("Continuing without vector store - RAG features will be limited")
        else:
            logger.warning("Pinecone API key not configured - vector store disabled")
    
    def _ensure_index_exists(self):
        """Ensure Pinecone index exists, create if not."""
        try:
            existing_indexes = [index.name for index in self.pc.list_indexes()]
            
            if self.index_name not in existing_indexes:
                logger.info(f"Creating Pinecone index: {self.index_name}")
                
                # Use a valid region - default to us-east-1
                region = settings.pinecone_environment or "us-east-1"
                
                # Common valid regions: us-east-1, us-west-2, eu-west-1
                self.pc.create_index(
                    name=self.index_name,
                    dimension=settings.embedding_dimension,
                    metric="cosine",
                    spec=ServerlessSpec(
                        cloud="aws",
                        region=region
                    )
                )
                logger.info(f"Index created successfully in region: {region}")
            else:
                logger.info(f"Using existing Pinecone index: {self.index_name}")
                
        except Exception as e:
            logger.error(f"Error ensuring index exists: {str(e)}")
            logger.warning("Continuing without vector store - some features will be limited")
            # Don't raise - allow the app to continue without vector store
    
    async def add_documents(
        self,
        texts: List[str],
        metadatas: Optional[List[Dict]] = None,
        namespace: str = "default"
    ) -> List[str]:
        """
        Add documents to the vector store.
        
        Args:
            texts: List of text content to add
            metadatas: Optional list of metadata dictionaries
            namespace: Pinecone namespace to use
            
        Returns:
            List of document IDs
        """
        try:
            logger.info(f"Adding {len(texts)} documents to vector store")
            
            documents = [
                Document(page_content=text, metadata=metadata or {})
                for text, metadata in zip(texts, metadatas or [{}] * len(texts))
            ]
            
            ids = self.vector_store.add_documents(
                documents=documents,
                namespace=namespace
            )
            
            logger.info(f"Successfully added {len(ids)} documents")
            return ids
            
        except Exception as e:
            logger.error(f"Error adding documents: {str(e)}")
            raise
    
    async def similarity_search(
        self,
        query: str,
        k: int = 5,
        namespace: str = "default",
        filter: Optional[Dict] = None
    ) -> List[Document]:
        """
        Search for similar documents.
        
        Args:
            query: Search query
            k: Number of results to return
            namespace: Pinecone namespace to search
            filter: Optional metadata filter
            
        Returns:
            List of relevant documents
        """
        if not self.vector_store:
            logger.warning("Vector store not available - returning empty results")
            return []
            
        try:
            logger.info(f"Searching for: {query[:50]}...")
            
            results = self.vector_store.similarity_search(
                query=query,
                k=k,
                namespace=namespace,
                filter=filter
            )
            
            logger.info(f"Found {len(results)} relevant documents")
            return results
            
        except Exception as e:
            logger.error(f"Error during similarity search: {str(e)}")
            return []
    
    async def search_product_features(
        self,
        query: str,
        k: int = 5
    ) -> List[Dict]:
        """
        Search for relevant product features based on query.
        
        Args:
            query: Search query (e.g., target's needs or pain points)
            k: Number of results
            
        Returns:
            List of product feature matches
        """
        results = await self.similarity_search(
            query=query,
            k=k,
            namespace="product_docs"
        )
        
        return [
            {
                "content": doc.page_content,
                "metadata": doc.metadata,
                "relevance": "high"  # Could calculate actual score
            }
            for doc in results
        ]
    
    async def delete_namespace(self, namespace: str):
        """Delete all vectors in a namespace."""
        try:
            index = self.pc.Index(self.index_name)
            index.delete(delete_all=True, namespace=namespace)
            logger.info(f"Deleted namespace: {namespace}")
        except Exception as e:
            logger.error(f"Error deleting namespace: {str(e)}")
