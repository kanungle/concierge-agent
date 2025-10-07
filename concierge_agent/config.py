"""
Configuration for the concierge agent.
"""

import os
from typing import Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()


class QdrantConfig(BaseModel):
    """Qdrant vector store configuration."""

    url: str = Field(default_factory=lambda: os.getenv("QDRANT_URL", "http://localhost:6333"))
    api_key: Optional[str] = Field(default_factory=lambda: os.getenv("QDRANT_API_KEY"))
    collection_name: str = Field(default_factory=lambda: os.getenv("COLLECTION_NAME", "concierge_memory"))
    vector_size: int = 1536  # OpenAI ada-002 embedding size
    distance_metric: str = "Cosine"


class LLMConfig(BaseModel):
    """LLM configuration."""

    openai_api_key: str = Field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    model: str = Field(default="gpt-4-turbo-preview")
    embedding_model: str = Field(default="text-embedding-ada-002")
    temperature: float = Field(default=0.7)


class ConciergeConfig(BaseModel):
    """Main concierge agent configuration."""

    qdrant: QdrantConfig = Field(default_factory=QdrantConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    top_k_memories: int = Field(default=5, description="Number of memories to retrieve per query")
    session_timeout_hours: int = Field(default=24, description="Session timeout in hours")
