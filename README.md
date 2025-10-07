# Concierge Agent - Multi-Tenant Personalized AI Assistant

A production-ready multi-tenant concierge/copilot system with isolated long-term memory using Qdrant and LlamaIndex. Each user has their own personalized memory space for preferences, past interactions, and actions.

## Features

- **Multi-Tenant Architecture**: Isolated memory per user using Qdrant's payload-based partitioning
- **Personalized Responses**: Retrieves user-specific context (preferences, history) for tailored interactions
- **Long-Term Memory**: Stores and retrieves user preferences, interactions, and actions
- **Session Management**: Support for multiple concurrent sessions per user
- **GDPR Compliant**: Easy user data deletion for privacy compliance
- **Production Ready**: Built with LlamaIndex and Qdrant for scalability

## Architecture

```
┌─────────────────┐
│  User Request   │
└────────┬────────┘
         │
         ▼
┌─────────────────────────┐
│  ConciergeAgent         │
│  - LLM (GPT-4)          │
│  - Session Management   │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│  MultiTenantMemoryStore │
│  - User ID Filtering    │
│  - Semantic Search      │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│  Qdrant Vector DB       │
│  - Single Collection    │
│  - Payload Partitioning │
└─────────────────────────┘
```

### How Multi-Tenancy Works

The system uses a **single Qdrant collection** with **payload-based partitioning**:

1. Every memory (vector) is tagged with a `user_id` in its metadata payload
2. Queries automatically filter by `user_id` using Qdrant's metadata filters
3. This ensures complete data isolation between users
4. Efficient and scalable - no need for separate collections per user

## Installation

### Prerequisites

- Python 3.9+
- Qdrant (local or cloud)
- OpenAI API key

### Setup

1. **Clone the repository**:
```bash
git clone <your-repo-url>
cd concierge-agent
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
# Or using Poetry:
poetry install
```

3. **Set up Qdrant**:

   **Option A: Local Qdrant (Docker)**
   ```bash
   docker run -p 6333:6333 qdrant/qdrant
   ```

   **Option B: Qdrant Cloud**
   - Sign up at [cloud.qdrant.io](https://cloud.qdrant.io)
   - Get your cluster URL and API key

4. **Configure environment**:
```bash
cp .env.example .env
```

Edit `.env`:
```env
OPENAI_API_KEY=sk-your-key-here
QDRANT_URL=http://localhost:6333
# For Qdrant Cloud:
# QDRANT_URL=https://your-cluster.qdrant.io
# QDRANT_API_KEY=your-api-key
```

## Quick Start

```python
from concierge_agent import ConciergeAgent

# Initialize agent
agent = ConciergeAgent()

# Define user
user_id = "alice"

# Store user preferences
agent.store_preference(user_id, "Prefers vegetarian restaurants")
agent.store_preference(user_id, "Likes Italian cuisine")

# Chat with personalized context
response = agent.chat(
    user_id=user_id,
    message="Can you recommend a restaurant for dinner?",
)
print(response)
# Agent will suggest Italian vegetarian restaurants based on stored preferences
```

## Usage Examples

### Basic Multi-User Example

```python
from concierge_agent import ConciergeAgent

agent = ConciergeAgent()

# User 1
user1 = "alice"
agent.store_preference(user1, "Loves sci-fi books")
response = agent.chat(user1, "Recommend a book for me")
# Will suggest sci-fi books

# User 2 (completely isolated)
user2 = "bob"
agent.store_preference(user2, "Prefers mystery novels")
response = agent.chat(user2, "Recommend a book for me")
# Will suggest mystery books - has no access to Alice's preferences
```

### Advanced Features

#### Multiple Sessions Per User

```python
# User has separate sessions for different contexts
session1 = f"{user_id}_work"
session2 = f"{user_id}_personal"

# Work-related conversation
agent.chat(user_id, "Schedule a meeting", session_id=session1)

# Personal conversation (separate context)
agent.chat(user_id, "Plan vacation", session_id=session2)
```

#### Track User Actions

```python
# Store user actions for history
agent.store_action(
    user_id="alice",
    action="Booked flight to Paris",
    metadata={"date": "2024-05-15", "destination": "Paris"}
)

# Later, agent can reference this action
response = agent.chat(
    user_id="alice",
    message="What should I pack for my trip?"
)
# Agent knows about the Paris trip
```

#### Get User Profile

```python
profile = agent.get_user_profile(user_id)
print(f"Total memories: {profile['stats']['total_memories']}")
print(f"Preferences: {len(profile['preferences'])}")
print(f"Recent interactions: {len(profile['recent_interactions'])}")
```

#### GDPR Compliance - Delete User Data

```python
# Delete all user data
deleted_count = agent.clear_user_data(user_id)
print(f"Deleted {deleted_count} memories for user {user_id}")
```

## How It Works

### Memory Storage

The system stores three types of memories:

1. **Preferences**: User preferences and characteristics
   ```python
   agent.store_preference(user_id, "Prefers morning meetings")
   ```

2. **Interactions**: Conversation history
   ```python
   # Automatically stored when using agent.chat()
   ```

3. **Actions**: User actions and events
   ```python
   agent.store_action(user_id, "Completed onboarding")
   ```

### Memory Retrieval

When a user sends a message:

1. **Semantic Search**: Find relevant memories using vector similarity
2. **Metadata Filtering**: Only search within user's memories (`user_id` filter)
3. **Context Building**: Build personalized context from retrieved memories
4. **LLM Generation**: Generate response using context + current message

### Multi-Tenancy Implementation

```python
# In memory_store.py
filters = [ExactMatchFilter(key="user_id", value=user_id)]
metadata_filters = MetadataFilters(filters=filters)

retriever = index.as_retriever(
    similarity_top_k=top_k,
    filters=metadata_filters,  # Ensures user isolation
)
```

## Project Structure

```
concierge-agent/
├── concierge_agent/
│   ├── __init__.py          # Package exports
│   ├── config.py            # Configuration management
│   ├── memory_store.py      # Multi-tenant memory storage
│   └── concierge.py         # Main agent implementation
├── examples/
│   ├── quick_start.py       # Minimal example
│   ├── basic_usage.py       # Basic multi-user demo
│   └── advanced_usage.py    # Advanced features demo
├── requirements.txt         # Python dependencies
├── pyproject.toml          # Poetry configuration
├── .env.example            # Environment template
└── README.md               # This file
```

## Configuration

Customize behavior via `ConciergeConfig`:

```python
from concierge_agent.config import ConciergeConfig, QdrantConfig, LLMConfig

config = ConciergeConfig(
    qdrant=QdrantConfig(
        url="http://localhost:6333",
        collection_name="my_collection",
    ),
    llm=LLMConfig(
        model="gpt-4-turbo-preview",
        temperature=0.7,
    ),
    top_k_memories=5,  # Number of memories to retrieve
)

agent = ConciergeAgent(config=config)
```

## Running Examples

```bash
# Quick start (minimal example)
python examples/quick_start.py

# Basic multi-user demo
python examples/basic_usage.py

# Advanced features (sessions, actions, isolation)
python examples/advanced_usage.py
```

## API Reference

### ConciergeAgent

#### `chat(user_id, message, session_id=None, store_interaction=True)`
Chat with the agent using personalized context.

**Parameters:**
- `user_id` (str): Unique user identifier
- `message` (str): User's message
- `session_id` (str, optional): Session identifier
- `store_interaction` (bool): Whether to store in long-term memory

**Returns:** Agent's response (str)

#### `store_preference(user_id, preference, metadata=None)`
Store a user preference.

#### `store_action(user_id, action, metadata=None)`
Store a user action.

#### `get_user_profile(user_id)`
Get user's complete profile including stats and history.

#### `clear_user_data(user_id)`
Delete all data for a user (GDPR compliance).

### MultiTenantMemoryStore

#### `store_memory(user_id, content, memory_type, metadata=None)`
Store any type of memory for a user.

#### `retrieve_memories(user_id, query=None, memory_type=None, top_k=None)`
Retrieve user's memories with optional semantic search.

#### `delete_user_memories(user_id)`
Delete all memories for a user.

#### `get_user_stats(user_id)`
Get statistics about user's memories.

## Best Practices

### 1. User ID Management
```python
# Use consistent, unique user IDs
user_id = f"org_{org_id}_user_{user_id}"
```

### 2. Preference Management
```python
# Store structured preferences with metadata
agent.store_preference(
    user_id,
    "Prefers email notifications",
    metadata={"category": "notifications", "channel": "email"}
)
```

### 3. Session Management
```python
# Create meaningful session IDs
session_id = f"{user_id}_{context}_{timestamp}"

# End sessions when done
agent.end_session(session_id)
```

### 4. Error Handling
```python
try:
    response = agent.chat(user_id, message)
except Exception as e:
    print(f"Error: {e}")
    # Handle appropriately
```

## Scaling Considerations

### For High-Volume Applications

1. **Qdrant Cloud**: Use Qdrant Cloud for managed scaling
2. **Connection Pooling**: Reuse agent instances across requests
3. **Async Operations**: Use async/await for concurrent requests (future enhancement)
4. **Memory Limits**: Implement memory cleanup policies for inactive users

### Performance Tips

- Set appropriate `top_k_memories` values (default: 5)
- Use session management to reduce context size
- Implement caching for frequently accessed user preferences
- Monitor Qdrant collection size and add indexing as needed

## Troubleshooting

### Common Issues

**Issue**: "Collection not found"
```python
# Solution: The collection is created automatically on first use
# Make sure Qdrant is running and accessible
```

**Issue**: "No memories found for user"
```python
# Solution: Check that user_id is consistent
agent.store_preference(user_id, "test preference")
memories = agent.memory_store.retrieve_memories(user_id)
print(memories)  # Should see the preference
```

**Issue**: "OpenAI API key not found"
```python
# Solution: Set in .env file or environment variable
export OPENAI_API_KEY=sk-your-key-here
```

## Security & Privacy

- **Data Isolation**: User data is strictly isolated via `user_id` filtering
- **GDPR Compliance**: Built-in user data deletion capabilities
- **API Keys**: Store API keys in environment variables, never in code
- **Access Control**: Implement authentication before exposing agent endpoints

## Future Enhancements

- [ ] Async/await support for better performance
- [ ] LangChain integration examples
- [ ] Memory compression for long-term users
- [ ] Analytics dashboard for memory insights
- [ ] Fine-grained access control (teams, organizations)
- [ ] Export user data (GDPR portability)

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new features
4. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- GitHub Issues: [Create an issue]
- Documentation: This README
- Examples: See `examples/` directory

## Acknowledgments

Built with:
- [LlamaIndex](https://github.com/run-llama/llama_index) - Data framework for LLM applications
- [Qdrant](https://qdrant.tech/) - Vector database for multi-tenant memory
- [OpenAI](https://openai.com/) - LLM and embeddings

---

**Built for production use. Start building personalized AI experiences today!**
