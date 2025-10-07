"""
Unit tests for MultiTenantMemoryStore.
"""

import pytest
from concierge_agent import MultiTenantMemoryStore
from concierge_agent.config import ConciergeConfig


@pytest.fixture
def memory_store():
    """Create a memory store instance for testing."""
    config = ConciergeConfig()
    return MultiTenantMemoryStore(config)


def test_store_and_retrieve_memory(memory_store):
    """Test storing and retrieving a memory."""
    user_id = "test_user_1"
    content = "User prefers dark mode"

    # Store memory
    memory_id = memory_store.store_memory(
        user_id=user_id,
        content=content,
        memory_type="preference",
    )

    assert memory_id is not None

    # Retrieve memories
    memories = memory_store.retrieve_memories(
        user_id=user_id,
        memory_type="preference",
    )

    assert len(memories) > 0
    assert any(content in mem["content"] for mem in memories)


def test_user_isolation(memory_store):
    """Test that users cannot access each other's memories."""
    user_a = "user_a"
    user_b = "user_b"

    # Store memory for user A
    memory_store.store_memory(
        user_id=user_a,
        content="User A's secret preference",
        memory_type="preference",
    )

    # Store memory for user B
    memory_store.store_memory(
        user_id=user_b,
        content="User B's secret preference",
        memory_type="preference",
    )

    # Retrieve user A's memories
    user_a_memories = memory_store.retrieve_memories(user_id=user_a)

    # Should not contain user B's data
    for mem in user_a_memories:
        assert "User B" not in mem["content"]
        assert mem["metadata"]["user_id"] == user_a


def test_memory_types(memory_store):
    """Test filtering by memory type."""
    user_id = "test_user_types"

    # Store different types
    memory_store.store_memory(user_id, "Preference 1", memory_type="preference")
    memory_store.store_memory(user_id, "Action 1", memory_type="action")
    memory_store.store_memory(user_id, "Interaction 1", memory_type="interaction")

    # Retrieve only preferences
    prefs = memory_store.retrieve_memories(
        user_id=user_id,
        memory_type="preference",
    )

    assert len(prefs) >= 1
    assert all(mem["metadata"]["memory_type"] == "preference" for mem in prefs)


def test_delete_user_memories(memory_store):
    """Test deleting all user memories."""
    user_id = "test_user_delete"

    # Store some memories
    memory_store.store_memory(user_id, "Memory 1", memory_type="preference")
    memory_store.store_memory(user_id, "Memory 2", memory_type="action")

    # Verify memories exist
    stats_before = memory_store.get_user_stats(user_id)
    assert stats_before["total_memories"] >= 2

    # Delete memories
    deleted_count = memory_store.delete_user_memories(user_id)
    assert deleted_count >= 2

    # Verify deletion
    stats_after = memory_store.get_user_stats(user_id)
    assert stats_after["total_memories"] == 0


def test_user_stats(memory_store):
    """Test getting user statistics."""
    user_id = "test_user_stats"

    # Store memories
    memory_store.store_memory(user_id, "Pref 1", memory_type="preference")
    memory_store.store_memory(user_id, "Pref 2", memory_type="preference")
    memory_store.store_memory(user_id, "Action 1", memory_type="action")

    # Get stats
    stats = memory_store.get_user_stats(user_id)

    assert stats["user_id"] == user_id
    assert stats["total_memories"] >= 3
    assert "preference" in stats["memories_by_type"]
    assert "action" in stats["memories_by_type"]
    assert stats["memories_by_type"]["preference"] >= 2
    assert stats["memories_by_type"]["action"] >= 1


def test_semantic_search(memory_store):
    """Test semantic search for relevant memories."""
    user_id = "test_user_search"

    # Store memories with different content
    memory_store.store_memory(
        user_id,
        "User loves Italian food, especially pasta and pizza",
        memory_type="preference"
    )
    memory_store.store_memory(
        user_id,
        "User prefers working in the morning",
        memory_type="preference"
    )

    # Search for food-related memories
    memories = memory_store.retrieve_memories(
        user_id=user_id,
        query="What kind of food does the user like?",
        top_k=1,
    )

    assert len(memories) >= 1
    # The food-related memory should be more relevant
    assert "Italian" in memories[0]["content"] or "food" in memories[0]["content"].lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
