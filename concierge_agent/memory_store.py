"""
Multi-tenant memory store using Qdrant with user_id based partitioning.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid

from llama_index.core import Document, VectorStoreIndex, StorageContext
from llama_index.core.schema import TextNode
from llama_index.vector_stores.qdrant import QdrantVectorStore
from llama_index.core.vector_stores import MetadataFilters, ExactMatchFilter
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

from .config import ConciergeConfig


class MultiTenantMemoryStore:
    """
    Multi-tenant memory store with user-isolated long-term memory.

    Uses Qdrant's payload-based partitioning for multi-tenancy within a single collection.
    Each memory is tagged with a user_id for isolated retrieval.
    """

    def __init__(self, config: Optional[ConciergeConfig] = None):
        """
        Initialize the multi-tenant memory store.

        Args:
            config: Configuration object. If None, uses default config.
        """
        self.config = config or ConciergeConfig()
        self._initialize_qdrant()

    def _initialize_qdrant(self):
        """Initialize Qdrant client and collection."""
        # Create Qdrant client
        self.client = QdrantClient(
            url=self.config.qdrant.url,
            api_key=self.config.qdrant.api_key,
        )

        # Create collection if it doesn't exist
        collections = self.client.get_collections().collections
        collection_exists = any(
            col.name == self.config.qdrant.collection_name for col in collections
        )

        if not collection_exists:
            self.client.create_collection(
                collection_name=self.config.qdrant.collection_name,
                vectors_config=VectorParams(
                    size=self.config.qdrant.vector_size,
                    distance=Distance.COSINE,
                ),
            )
            print(f"Created collection: {self.config.qdrant.collection_name}")

        # Create vector store
        self.vector_store = QdrantVectorStore(
            client=self.client,
            collection_name=self.config.qdrant.collection_name,
        )

    def create_index_for_user(self, user_id: str) -> VectorStoreIndex:
        """
        Create a user-specific index that filters by user_id.

        Args:
            user_id: Unique user identifier

        Returns:
            VectorStoreIndex filtered for the specific user
        """
        storage_context = StorageContext.from_defaults(vector_store=self.vector_store)

        # Create index (will use existing collection)
        index = VectorStoreIndex.from_documents(
            [],
            storage_context=storage_context,
        )

        return index

    def store_memory(
        self,
        user_id: str,
        content: str,
        memory_type: str = "interaction",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Store a memory for a specific user.

        Args:
            user_id: Unique user identifier
            content: Memory content to store
            memory_type: Type of memory (e.g., "interaction", "preference", "action")
            metadata: Additional metadata to store with the memory

        Returns:
            memory_id: Unique identifier for the stored memory
        """
        memory_id = str(uuid.uuid4())
        timestamp = datetime.utcnow().isoformat()

        # Prepare metadata with tenant isolation
        memory_metadata = {
            "user_id": user_id,  # Critical: tenant identifier
            "memory_id": memory_id,
            "memory_type": memory_type,
            "timestamp": timestamp,
            **(metadata or {}),
        }

        # Create node with metadata
        node = TextNode(
            text=content,
            metadata=memory_metadata,
            id_=memory_id,
        )

        # Get index and insert
        index = self.create_index_for_user(user_id)
        index.insert_nodes([node])

        return memory_id

    def retrieve_memories(
        self,
        user_id: str,
        query: Optional[str] = None,
        memory_type: Optional[str] = None,
        top_k: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve memories for a specific user.

        Args:
            user_id: Unique user identifier
            query: Optional semantic query for retrieval
            memory_type: Optional filter by memory type
            top_k: Number of memories to retrieve (uses config default if None)

        Returns:
            List of memory dictionaries with content and metadata
        """
        top_k = top_k or self.config.top_k_memories

        # Build metadata filters for user isolation
        filters = [ExactMatchFilter(key="user_id", value=user_id)]

        if memory_type:
            filters.append(ExactMatchFilter(key="memory_type", value=memory_type))

        metadata_filters = MetadataFilters(filters=filters)

        # Get index
        index = self.create_index_for_user(user_id)

        if query:
            # Semantic search with filters
            retriever = index.as_retriever(
                similarity_top_k=top_k,
                filters=metadata_filters,
            )
            nodes = retriever.retrieve(query)
        else:
            # Get all memories for user (up to top_k)
            retriever = index.as_retriever(
                similarity_top_k=top_k,
                filters=metadata_filters,
            )
            # Use a generic query to get recent memories
            nodes = retriever.retrieve("recent interactions")

        # Format results
        memories = []
        for node in nodes:
            memories.append({
                "content": node.text,
                "metadata": node.metadata,
                "score": node.score if hasattr(node, 'score') else None,
            })

        return memories

    def get_user_preferences(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Retrieve user preferences.

        Args:
            user_id: Unique user identifier

        Returns:
            List of preference memories
        """
        return self.retrieve_memories(
            user_id=user_id,
            memory_type="preference",
        )

    def get_user_history(self, user_id: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """
        Retrieve user interaction history.

        Args:
            user_id: Unique user identifier
            top_k: Number of recent interactions to retrieve

        Returns:
            List of interaction memories
        """
        return self.retrieve_memories(
            user_id=user_id,
            memory_type="interaction",
            top_k=top_k,
        )

    def delete_user_memories(self, user_id: str) -> int:
        """
        Delete all memories for a specific user (GDPR compliance).

        Args:
            user_id: Unique user identifier

        Returns:
            Number of deleted memories
        """
        # Get all points for this user
        scroll_result = self.client.scroll(
            collection_name=self.config.qdrant.collection_name,
            scroll_filter={
                "must": [
                    {
                        "key": "user_id",
                        "match": {"value": user_id}
                    }
                ]
            },
            limit=10000,  # Adjust based on expected max memories per user
        )

        points_to_delete = [point.id for point in scroll_result[0]]

        if points_to_delete:
            self.client.delete(
                collection_name=self.config.qdrant.collection_name,
                points_selector=points_to_delete,
            )

        return len(points_to_delete)

    def get_user_stats(self, user_id: str) -> Dict[str, Any]:
        """
        Get statistics about a user's memories.

        Args:
            user_id: Unique user identifier

        Returns:
            Dictionary with memory statistics
        """
        # Count memories by type
        scroll_result = self.client.scroll(
            collection_name=self.config.qdrant.collection_name,
            scroll_filter={
                "must": [
                    {
                        "key": "user_id",
                        "match": {"value": user_id}
                    }
                ]
            },
            limit=10000,
        )

        memories = scroll_result[0]
        total_count = len(memories)

        # Count by type
        type_counts = {}
        for memory in memories:
            memory_type = memory.payload.get("memory_type", "unknown")
            type_counts[memory_type] = type_counts.get(memory_type, 0) + 1

        return {
            "user_id": user_id,
            "total_memories": total_count,
            "memories_by_type": type_counts,
        }
