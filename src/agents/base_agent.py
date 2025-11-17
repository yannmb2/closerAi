"""
Base agent class for all agents in the system.
"""
from abc import ABC, abstractmethod
from typing import Dict
from langchain_openai import ChatOpenAI
from loguru import logger

from src.config import settings
from src.state import AgentState


class BaseAgent(ABC):
    """Base class for all agents."""
    
    def __init__(self, name: str, model_name: str = None):
        self.name = name
        self.llm = ChatOpenAI(
            model=model_name or settings.openai_model,
            temperature=settings.temperature,
            openai_api_key=settings.openai_api_key
        )
        logger.info(f"Initialized {self.name}")
    
    @abstractmethod
    async def execute(self, state: AgentState) -> Dict:
        """
        Execute the agent's main task.
        
        Args:
            state: Current workflow state
            
        Returns:
            Dictionary with state updates
        """
        pass
    
    def log_step(self, message: str):
        """Log agent step."""
        logger.info(f"[{self.name}] {message}")
