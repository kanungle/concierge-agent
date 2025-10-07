"""
Quick start example - minimal setup to get started.
"""

from concierge_agent import ConciergeAgent

# Initialize agent (make sure OPENAI_API_KEY is set in .env)
agent = ConciergeAgent()

# Define user
user_id = "john_doe"

# Store user preferences
agent.store_preference(user_id, "Prefers concise responses")
agent.store_preference(user_id, "Interested in technology and AI")

# Chat with personalized context
response = agent.chat(
    user_id=user_id,
    message="What are the latest trends I should know about?",
)

print(response)

# Future conversations will remember this context
response = agent.chat(
    user_id=user_id,
    message="Tell me more about the first trend you mentioned.",
)

print(response)
