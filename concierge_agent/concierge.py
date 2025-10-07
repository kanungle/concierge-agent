"""
Concierge agent with personalized multi-tenant memory.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime

from llama_index.core import Settings
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.core.chat_engine import CondensePlusContextChatEngine
from llama_index.core.memory import ChatMemoryBuffer

from .memory_store import MultiTenantMemoryStore
from .config import ConciergeConfig


class ConciergeAgent:
    """
    Personalized concierge agent with multi-tenant memory.

    Each user has isolated long-term memory including preferences and past interactions.
    The agent retrieves relevant memories using user_id filtering.
    """

    def __init__(self, config: Optional[ConciergeConfig] = None):
        """
        Initialize the concierge agent.

        Args:
            config: Configuration object. If None, uses default config.
        """
        self.config = config or ConciergeConfig()
        self._setup_llm()
        self.memory_store = MultiTenantMemoryStore(self.config)
        self.active_sessions: Dict[str, Any] = {}

    def _setup_llm(self):
        """Configure LLM and embeddings."""
        # Configure OpenAI LLM
        self.llm = OpenAI(
            model=self.config.llm.model,
            temperature=self.config.llm.temperature,
            api_key=self.config.llm.openai_api_key,
        )

        # Configure embeddings
        self.embed_model = OpenAIEmbedding(
            model=self.config.llm.embedding_model,
            api_key=self.config.llm.openai_api_key,
        )

        # Set global defaults for LlamaIndex
        Settings.llm = self.llm
        Settings.embed_model = self.embed_model

    def _build_context_prompt(
        self,
        user_id: str,
        query: str,
        include_preferences: bool = True,
        include_history: bool = True,
    ) -> str:
        """
        Build context from user memories.

        Args:
            user_id: Unique user identifier
            query: User's current query
            include_preferences: Whether to include user preferences
            include_history: Whether to include interaction history

        Returns:
            Formatted context string
        """
        context_parts = []

        # Retrieve relevant memories based on query
        relevant_memories = self.memory_store.retrieve_memories(
            user_id=user_id,
            query=query,
            top_k=self.config.top_k_memories,
        )

        if relevant_memories:
            context_parts.append("## Relevant Past Interactions:")
            for mem in relevant_memories:
                timestamp = mem["metadata"].get("timestamp", "unknown")
                context_parts.append(f"- [{timestamp}] {mem['content']}")

        # Get user preferences
        if include_preferences:
            preferences = self.memory_store.get_user_preferences(user_id)
            if preferences:
                context_parts.append("\n## User Preferences:")
                for pref in preferences:
                    context_parts.append(f"- {pref['content']}")

        if context_parts:
            return "\n".join(context_parts)
        else:
            return "No previous context available for this user."

    def chat(
        self,
        user_id: str,
        message: str,
        session_id: Optional[str] = None,
        store_interaction: bool = True,
    ) -> str:
        """
        Chat with the concierge agent with personalized memory.

        Args:
            user_id: Unique user identifier
            message: User's message
            session_id: Optional session identifier (uses user_id if not provided)
            store_interaction: Whether to store this interaction in long-term memory

        Returns:
            Agent's response
        """
        session_id = session_id or user_id

        # Build personalized context
        context = self._build_context_prompt(user_id, message)

        # Create system prompt with context
        system_prompt = f"""You are a helpful personal concierge assistant.
You have access to the user's preferences and past interactions to provide personalized assistance.

{context}

Based on the above context, provide helpful and personalized responses to the user's queries.
If you notice patterns in their preferences or past interactions, use that to enhance your assistance.
"""

        # Get or create chat memory for session
        if session_id not in self.active_sessions:
            self.active_sessions[session_id] = ChatMemoryBuffer.from_defaults(
                token_limit=3000
            )

        chat_memory = self.active_sessions[session_id]

        # Generate response using LLM with context
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message},
        ]

        # Add chat history
        for msg in chat_memory.get():
            messages.insert(-1, msg.dict())

        response = self.llm.chat(messages)
        response_text = response.message.content

        # Update chat memory
        chat_memory.put({"role": "user", "content": message})
        chat_memory.put({"role": "assistant", "content": response_text})

        # Store interaction in long-term memory
        if store_interaction:
            self.store_interaction(user_id, message, response_text)

        return response_text

    def store_interaction(self, user_id: str, user_message: str, agent_response: str):
        """
        Store an interaction in long-term memory.

        Args:
            user_id: Unique user identifier
            user_message: User's message
            agent_response: Agent's response
        """
        interaction_content = f"User: {user_message}\nAssistant: {agent_response}"
        self.memory_store.store_memory(
            user_id=user_id,
            content=interaction_content,
            memory_type="interaction",
        )

    def store_preference(
        self,
        user_id: str,
        preference: str,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """
        Store a user preference.

        Args:
            user_id: Unique user identifier
            preference: Preference description
            metadata: Additional metadata
        """
        self.memory_store.store_memory(
            user_id=user_id,
            content=preference,
            memory_type="preference",
            metadata=metadata,
        )

    def store_action(
        self,
        user_id: str,
        action: str,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """
        Store a user action.

        Args:
            user_id: Unique user identifier
            action: Action description
            metadata: Additional metadata
        """
        self.memory_store.store_memory(
            user_id=user_id,
            content=action,
            memory_type="action",
            metadata=metadata,
        )

    def get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """
        Get a user's profile including stats and recent activity.

        Args:
            user_id: Unique user identifier

        Returns:
            User profile dictionary
        """
        stats = self.memory_store.get_user_stats(user_id)
        recent_history = self.memory_store.get_user_history(user_id, top_k=5)
        preferences = self.memory_store.get_user_preferences(user_id)

        return {
            "user_id": user_id,
            "stats": stats,
            "recent_interactions": recent_history,
            "preferences": preferences,
        }

    def clear_user_data(self, user_id: str) -> int:
        """
        Clear all data for a user (GDPR compliance).

        Args:
            user_id: Unique user identifier

        Returns:
            Number of deleted memories
        """
        # Clear active sessions
        sessions_to_remove = [
            sid for sid in self.active_sessions
            if sid.startswith(user_id)
        ]
        for sid in sessions_to_remove:
            del self.active_sessions[sid]

        # Delete memories
        return self.memory_store.delete_user_memories(user_id)

    def end_session(self, session_id: str):
        """
        End a chat session and clear its memory.

        Args:
            session_id: Session identifier
        """
        if session_id in self.active_sessions:
            del self.active_sessions[session_id]
