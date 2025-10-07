"""
Advanced usage examples demonstrating multi-session and action tracking.
"""

from concierge_agent import ConciergeAgent
from datetime import datetime

def simulate_travel_concierge():
    """Simulate a travel concierge with multiple users and sessions."""

    agent = ConciergeAgent()

    print("=" * 70)
    print("Advanced Example: Travel Concierge with Multi-Session Support")
    print("=" * 70)

    # User: Sarah (frequent traveler)
    sarah_id = "user_sarah"

    print("\n### Day 1: Initial Trip Planning")
    print("-" * 70)

    # Store Sarah's travel preferences
    agent.store_preference(
        sarah_id,
        "Prefers boutique hotels over chain hotels",
        metadata={"category": "accommodation"}
    )
    agent.store_preference(
        sarah_id,
        "Likes to visit museums and historical sites",
        metadata={"category": "activities"}
    )
    agent.store_preference(
        sarah_id,
        "Budget-conscious but willing to splurge on experiences",
        metadata={"category": "budget"}
    )

    # Session 1: Trip planning
    session1 = f"{sarah_id}_session_planning"

    print("\n[Sarah - Planning Session]")
    response = agent.chat(
        user_id=sarah_id,
        session_id=session1,
        message="I'm planning a trip to Paris for 5 days. Can you help me plan?",
    )
    print(f"Agent: {response}")

    # Store booking action
    agent.store_action(
        sarah_id,
        "Booked flight to Paris, departing May 15, returning May 20",
        metadata={
            "action_type": "booking",
            "destination": "Paris",
            "dates": "2024-05-15 to 2024-05-20"
        }
    )

    print("\n[Sarah - Accommodation Planning]")
    response = agent.chat(
        user_id=sarah_id,
        session_id=session1,
        message="What kind of hotel should I book?",
    )
    print(f"Agent: {response}")

    # End planning session
    agent.end_session(session1)

    print("\n### Day 2: Different Session - Activity Planning")
    print("-" * 70)

    # Session 2: Activities (new session, but same user)
    session2 = f"{sarah_id}_session_activities"

    print("\n[Sarah - Activities Session]")
    response = agent.chat(
        user_id=sarah_id,
        session_id=session2,
        message="What museums should I visit in Paris?",
    )
    print(f"Agent: {response}")

    # Store another action
    agent.store_action(
        sarah_id,
        "Reserved tickets for Louvre Museum and Musée d'Orsay",
        metadata={
            "action_type": "booking",
            "category": "museum_tickets"
        }
    )

    print("\n### Day 3: Pre-Trip Questions")
    print("-" * 70)

    # Session 3: Pre-trip questions
    session3 = f"{sarah_id}_session_pretrip"

    print("\n[Sarah - Pre-trip Session]")
    response = agent.chat(
        user_id=sarah_id,
        session_id=session3,
        message="Can you remind me what I've already booked for my Paris trip?",
    )
    print(f"Agent: {response}")

    # View comprehensive user profile
    print("\n### Sarah's Complete Profile")
    print("-" * 70)
    profile = agent.get_user_profile(sarah_id)

    print(f"\nStatistics:")
    print(f"  Total memories: {profile['stats']['total_memories']}")
    print(f"  By type: {profile['stats']['memories_by_type']}")

    print(f"\nPreferences ({len(profile['preferences'])}):")
    for i, pref in enumerate(profile['preferences'], 1):
        category = pref['metadata'].get('category', 'general')
        print(f"  {i}. [{category}] {pref['content']}")

    print(f"\nRecent Interactions ({len(profile['recent_interactions'])}):")
    for i, interaction in enumerate(profile['recent_interactions'], 1):
        print(f"  {i}. {interaction['content'][:100]}...")


def simulate_multi_tenant_isolation():
    """Demonstrate strict tenant isolation."""

    agent = ConciergeAgent()

    print("\n\n" + "=" * 70)
    print("Multi-Tenant Isolation Demo")
    print("=" * 70)

    # Create two users with similar queries but different contexts
    user_a = "company_a_user"
    user_b = "company_b_user"

    # Company A user preferences
    print("\n### Company A User Setup")
    agent.store_preference(user_a, "Works in healthcare industry")
    agent.store_preference(user_a, "Interested in HIPAA-compliant solutions")
    agent.store_action(
        user_a,
        "Reviewed patient management software options",
        metadata={"industry": "healthcare"}
    )

    # Company B user preferences
    print("\n### Company B User Setup")
    agent.store_preference(user_b, "Works in e-commerce industry")
    agent.store_preference(user_b, "Needs high-traffic scalability solutions")
    agent.store_action(
        user_b,
        "Evaluated payment gateway integrations",
        metadata={"industry": "ecommerce"}
    )

    # Same query from both users
    query = "What software solutions would you recommend for my business?"

    print("\n### Same Query, Different Contexts")
    print("-" * 70)

    print(f"\n[Company A User asks]: {query}")
    response_a = agent.chat(user_a, query)
    print(f"Agent: {response_a}")

    print(f"\n[Company B User asks]: {query}")
    response_b = agent.chat(user_b, query)
    print(f"Agent: {response_b}")

    print("\n### Verification: User A cannot access User B's data")
    print("-" * 70)

    # Verify isolation
    user_a_memories = agent.memory_store.retrieve_memories(
        user_id=user_a,
        query="e-commerce",
        top_k=10
    )

    print(f"\nSearching User A's memories for 'e-commerce': {len(user_a_memories)} results")
    if user_a_memories:
        print("  (Should only find results if User A has e-commerce context)")
    else:
        print("  ✓ No e-commerce results found (correct isolation)")


def cleanup_demo():
    """Demonstrate GDPR compliance - data deletion."""

    agent = ConciergeAgent()

    print("\n\n" + "=" * 70)
    print("GDPR Compliance Demo: Data Deletion")
    print("=" * 70)

    test_user = "test_user_delete"

    # Create some data
    print(f"\n[Creating test data for {test_user}]")
    agent.store_preference(test_user, "Test preference 1")
    agent.store_preference(test_user, "Test preference 2")
    agent.chat(test_user, "Hello, this is a test message")

    # Check stats
    stats_before = agent.memory_store.get_user_stats(test_user)
    print(f"Memories before deletion: {stats_before['total_memories']}")

    # Delete user data
    print(f"\n[Deleting all data for {test_user}]")
    deleted_count = agent.clear_user_data(test_user)
    print(f"Deleted {deleted_count} memories")

    # Verify deletion
    stats_after = agent.memory_store.get_user_stats(test_user)
    print(f"Memories after deletion: {stats_after['total_memories']}")
    print("✓ User data successfully deleted" if stats_after['total_memories'] == 0 else "✗ Deletion failed")


if __name__ == "__main__":
    simulate_travel_concierge()
    simulate_multi_tenant_isolation()
    cleanup_demo()

    print("\n" + "=" * 70)
    print("All advanced examples completed!")
    print("=" * 70)
