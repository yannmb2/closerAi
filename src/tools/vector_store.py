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
            if not self.pc:
                logger.warning("Pinecone not initialized - cannot delete namespace")
                return
                
            index = self.pc.Index(self.index_name)
            index.delete(delete_all=True, namespace=namespace)
            logger.info(f"Deleted namespace: {namespace}")
        except Exception as e:
            logger.error(f"Error deleting namespace: {str(e)}")
    
    async def store_proposal_for_session(
        self,
        proposal_text: str,
        session_id: str,
        chunk_size: int = 500
    ) -> bool:
        """
        Store proposal document in Pinecone for a specific session.
        The proposal is chunked and stored in a session-specific namespace.
        
        Args:
            proposal_text: The full proposal text content
            session_id: Unique session/thread ID
            chunk_size: Size of text chunks (default 500 chars)
            
        Returns:
            True if successful, False otherwise
        """
        if not self.vector_store:
            logger.warning("Vector store not available - skipping proposal storage")
            return False
            
        try:
            namespace = f"proposal_session_{session_id}"
            logger.info(f"Storing proposal in namespace: {namespace}")
            
            # Chunk the proposal text for better retrieval
            chunks = self._chunk_text(proposal_text, chunk_size)
            
            # Create metadata for each chunk
            metadatas = [
                {
                    "session_id": session_id,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "type": "proposal"
                }
                for i in range(len(chunks))
            ]
            
            # Store in Pinecone
            await self.add_documents(
                texts=chunks,
                metadatas=metadatas,
                namespace=namespace
            )
            
            logger.info(f"Successfully stored {len(chunks)} proposal chunks for session {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error storing proposal: {str(e)}")
            return False
    
    async def query_proposal_for_session(
        self,
        query: str,
        session_id: str,
        k: int = 3
    ) -> List[str]:
        """
        Query the stored proposal for a specific session.
        Used during feedback iterations to maintain context.
        
        Args:
            query: Search query (e.g., specific aspect to focus on)
            session_id: Session/thread ID
            k: Number of chunks to retrieve
            
        Returns:
            List of relevant proposal text chunks
        """
        if not self.vector_store:
            logger.warning("Vector store not available")
            return []
            
        try:
            namespace = f"proposal_session_{session_id}"
            
            results = await self.similarity_search(
                query=query,
                k=k,
                namespace=namespace,
                filter={"type": "proposal"}
            )
            
            return [doc.page_content for doc in results]
            
        except Exception as e:
            logger.error(f"Error querying proposal: {str(e)}")
            return []
    
    async def delete_proposal_for_session(self, session_id: str):
        """
        Delete the proposal for a specific session.
        Called when email is sent successfully.
        
        Args:
            session_id: Session/thread ID to clean up
        """
        namespace = f"proposal_session_{session_id}"
        logger.info(f"Deleting proposal for session: {session_id}")
        await self.delete_namespace(namespace)
    
    def _chunk_text(self, text: str, chunk_size: int = 500) -> List[str]:
        """
        Split text into chunks for better vector retrieval.
        
        Args:
            text: Text to chunk
            chunk_size: Target size of each chunk in characters
            
        Returns:
            List of text chunks
        """
        # Split by paragraphs first
        paragraphs = text.split('\n\n')
        chunks = []
        current_chunk = ""
        
        for para in paragraphs:
            if len(current_chunk) + len(para) < chunk_size:
                current_chunk += para + "\n\n"
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = para + "\n\n"
        
        # Add the last chunk
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        # If chunks are still too large, split by sentences
        final_chunks = []
        for chunk in chunks:
            if len(chunk) > chunk_size * 1.5:
                sentences = chunk.split('. ')
                sub_chunk = ""
                for sentence in sentences:
                    if len(sub_chunk) + len(sentence) < chunk_size:
                        sub_chunk += sentence + ". "
                    else:
                        if sub_chunk:
                            final_chunks.append(sub_chunk.strip())
                        sub_chunk = sentence + ". "
                if sub_chunk:
                    final_chunks.append(sub_chunk.strip())
            else:
                final_chunks.append(chunk)
        
        return final_chunks if final_chunks else [text]
