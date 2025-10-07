"""
Basic usage example of the multi-tenant concierge agent.
"""

from concierge_agent import ConciergeAgent

def main():
    # Initialize the concierge agent
    agent = ConciergeAgent()

    # Simulate two different users
    user1_id = "user_alice"
    user2_id = "user_bob"

    print("=" * 60)
    print("Multi-Tenant Concierge Agent Demo")
    print("=" * 60)

    # --- User 1 (Alice) interactions ---
    print("\n### User 1: Alice")
    print("-" * 60)

    # First interaction - store preference
    print("\n[Alice] Setting preferences...")
    agent.store_preference(
        user_id=user1_id,
        preference="Prefers vegetarian restaurants",
    )
    agent.store_preference(
        user_id=user1_id,
        preference="Likes Italian cuisine",
    )

    # Chat with Alice
    print("\n[Alice] First conversation:")
    response = agent.chat(
        user_id=user1_id,
        message="Can you recommend a good restaurant for dinner tonight?",
    )
    print(f"Agent: {response}")

    # Another interaction
    print("\n[Alice] Follow-up conversation:")
    response = agent.chat(
        user_id=user1_id,
        message="Actually, I'd prefer something near downtown.",
    )
    print(f"Agent: {response}")

    # --- User 2 (Bob) interactions ---
    print("\n\n### User 2: Bob")
    print("-" * 60)

    # Bob's preferences (different from Alice)
    print("\n[Bob] Setting preferences...")
    agent.store_preference(
        user_id=user2_id,
        preference="Enjoys steakhouses and BBQ",
    )
    agent.store_preference(
        user_id=user2_id,
        preference="Prefers outdoor seating when available",
    )

    # Chat with Bob
    print("\n[Bob] First conversation:")
    response = agent.chat(
        user_id=user2_id,
        message="I'm looking for a place to eat tonight. Any suggestions?",
    )
    print(f"Agent: {response}")

    # --- Demonstrate memory isolation ---
    print("\n\n### Memory Isolation Test")
    print("-" * 60)

    # Alice asks again - should remember her vegetarian preference
    print("\n[Alice] Asking again (should remember vegetarian preference):")
    response = agent.chat(
        user_id=user1_id,
        message="What about tomorrow night? Any recommendations?",
    )
    print(f"Agent: {response}")

    # --- View user profiles ---
    print("\n\n### User Profiles")
    print("-" * 60)

    print("\n[Alice's Profile]")
    alice_profile = agent.get_user_profile(user1_id)
    print(f"Stats: {alice_profile['stats']}")
    print(f"Number of preferences: {len(alice_profile['preferences'])}")
    print(f"Number of recent interactions: {len(alice_profile['recent_interactions'])}")

    print("\n[Bob's Profile]")
    bob_profile = agent.get_user_profile(user2_id)
    print(f"Stats: {bob_profile['stats']}")
    print(f"Number of preferences: {len(bob_profile['preferences'])}")
    print(f"Number of recent interactions: {len(bob_profile['recent_interactions'])}")

    print("\n" + "=" * 60)
    print("Demo completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
