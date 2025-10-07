"""
Unit tests for ConciergeAgent.
"""

import pytest
from concierge_agent import ConciergeAgent
from concierge_agent.config import ConciergeConfig


@pytest.fixture
def agent():
    """Create a concierge agent instance for testing."""
    config = ConciergeConfig()
    return ConciergeAgent(config)


def test_store_preference(agent):
    """Test storing user preferences."""
    user_id = "test_user_pref"

    agent.store_preference(
        user_id=user_id,
        preference="Prefers concise responses",
    )

    # Verify preference was stored
    profile = agent.get_user_profile(user_id)
    assert len(profile["preferences"]) >= 1


def test_store_action(agent):
    """Test storing user actions."""
    user_id = "test_user_action"

    agent.store_action(
        user_id=user_id,
        action="Completed onboarding",
        metadata={"step": "welcome"}
    )

    # Verify action was stored
    stats = agent.memory_store.get_user_stats(user_id)
    assert stats["total_memories"] >= 1


def test_get_user_profile(agent):
    """Test getting user profile."""
    user_id = "test_user_profile"

    # Add some data
    agent.store_preference(user_id, "Preference 1")
    agent.store_action(user_id, "Action 1")

    # Get profile
    profile = agent.get_user_profile(user_id)

    assert profile["user_id"] == user_id
    assert "stats" in profile
    assert "preferences" in profile
    assert "recent_interactions" in profile


def test_clear_user_data(agent):
    """Test clearing user data."""
    user_id = "test_user_clear"

    # Add data
    agent.store_preference(user_id, "Test preference")
    agent.chat(user_id, "Test message", store_interaction=True)

    # Clear data
    deleted_count = agent.clear_user_data(user_id)
    assert deleted_count >= 2

    # Verify data is gone
    profile = agent.get_user_profile(user_id)
    assert profile["stats"]["total_memories"] == 0


def test_session_management(agent):
    """Test session management."""
    user_id = "test_user_session"
    session1 = f"{user_id}_session1"
    session2 = f"{user_id}_session2"

    # Create sessions
    agent.chat(user_id, "Message in session 1", session_id=session1)
    agent.chat(user_id, "Message in session 2", session_id=session2)

    # Sessions should be tracked
    assert session1 in agent.active_sessions
    assert session2 in agent.active_sessions

    # End session
    agent.end_session(session1)
    assert session1 not in agent.active_sessions
    assert session2 in agent.active_sessions


def test_multi_user_isolation(agent):
    """Test that different users get different responses based on their context."""
    user_a = "user_a_isolation"
    user_b = "user_b_isolation"

    # Set different preferences
    agent.store_preference(user_a, "Loves science fiction")
    agent.store_preference(user_b, "Prefers romance novels")

    # Both users ask for book recommendations
    # Note: Actual responses would differ based on LLM, but memories should be isolated

    profile_a = agent.get_user_profile(user_a)
    profile_b = agent.get_user_profile(user_b)

    # Verify isolation
    assert any("science fiction" in str(p).lower() for p in profile_a["preferences"])
    assert any("romance" in str(p).lower() for p in profile_b["preferences"])

    # User A should not have User B's preferences
    assert not any("romance" in str(p).lower() for p in profile_a["preferences"])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
