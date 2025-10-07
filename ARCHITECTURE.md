# Architecture Documentation

## System Overview

The Concierge Agent is a multi-tenant personalized AI assistant built with LlamaIndex and Qdrant. It provides isolated, long-term memory for each user, enabling personalized interactions based on user preferences, history, and actions.

## Core Components

### 1. ConciergeAgent (`concierge.py`)

The main agent class that orchestrates user interactions.

**Responsibilities:**
- Managing chat sessions
- Building personalized context from user memories
- Generating LLM responses with context
- Storing interactions in long-term memory
- Managing user preferences and actions

**Key Methods:**
- `chat()`: Main interaction method with context retrieval
- `store_preference()`: Store user preferences
- `store_action()`: Track user actions
- `get_user_profile()`: Retrieve user information
- `clear_user_data()`: GDPR compliance

### 2. MultiTenantMemoryStore (`memory_store.py`)

Handles all memory storage and retrieval with multi-tenant isolation.

**Responsibilities:**
- Managing Qdrant vector database
- Storing memories with user_id tagging
- Retrieving memories with user isolation
- Semantic search within user's data
- User data deletion

**Key Methods:**
- `store_memory()`: Store any memory type
- `retrieve_memories()`: Retrieve with filtering
- `delete_user_memories()`: Complete data deletion
- `get_user_stats()`: User memory statistics

### 3. Configuration (`config.py`)

Centralized configuration management using Pydantic.

**Configuration Classes:**
- `QdrantConfig`: Vector database settings
- `LLMConfig`: LLM and embedding settings
- `ConciergeConfig`: Main configuration

## Multi-Tenancy Architecture

### Design Pattern: Payload-Based Partitioning

Instead of creating separate collections per user, we use a **single collection** with **metadata filtering**:

```python
# Each memory is tagged with user_id
memory_metadata = {
    "user_id": user_id,  # Tenant identifier
    "memory_type": "preference",
    "timestamp": "2024-01-01T00:00:00",
    # ... other metadata
}

# Retrieval is filtered by user_id
filters = [ExactMatchFilter(key="user_id", value=user_id)]
```

### Why This Approach?

**Advantages:**
1. **Scalable**: Single collection handles millions of users efficiently
2. **Cost-effective**: No per-user infrastructure overhead
3. **Maintainable**: Simplified collection management
4. **Fast**: Qdrant's filtering is highly optimized

**Security:**
- User data isolation via metadata filters
- No cross-user data leakage
- GDPR compliant deletion

## Data Flow

### 1. Storing a Memory

```
User Input
    │
    ▼
ConciergeAgent.store_preference()
    │
    ▼
MultiTenantMemoryStore.store_memory()
    │
    ├─ Create TextNode with metadata
    ├─ Tag with user_id
    └─ Embed with OpenAI
    │
    ▼
Qdrant Collection
    └─ Store vector + payload
```

### 2. Chat with Context Retrieval

```
User Message
    │
    ▼
ConciergeAgent.chat()
    │
    ├─ Build context from memories
    │   │
    │   ▼
    │   MultiTenantMemoryStore.retrieve_memories()
    │       │
    │       ├─ Embed query (OpenAI)
    │       ├─ Filter by user_id
    │       ├─ Semantic search (Qdrant)
    │       └─ Return top-k memories
    │
    ├─ Build system prompt with context
    ├─ Add chat history
    └─ Generate response (LLM)
    │
    ▼
Store interaction in memory
    │
    ▼
Return response to user
```

## Memory Types

The system supports three primary memory types:

### 1. Preferences
- User characteristics and preferences
- Static or slowly changing
- Examples: "Prefers vegetarian food", "Works in healthcare"

### 2. Interactions
- Conversation history
- User-assistant exchanges
- Stored automatically during chat

### 3. Actions
- User actions and events
- Examples: "Booked flight", "Completed onboarding"
- Include metadata for rich context

## Vector Storage Schema

### Qdrant Collection Structure

```python
{
    "id": "uuid-v4",
    "vector": [0.1, 0.2, ...],  # 1536 dimensions (OpenAI ada-002)
    "payload": {
        "user_id": "alice",           # Tenant identifier
        "memory_id": "uuid-v4",
        "memory_type": "preference",
        "timestamp": "2024-01-01T00:00:00",
        "text": "Prefers Italian cuisine",
        # ... custom metadata
    }
}
```

### Metadata Fields

**Required:**
- `user_id`: User identifier (tenant isolation)
- `memory_type`: Type of memory
- `timestamp`: Creation time

**Optional:**
- `session_id`: Session identifier
- `category`: Custom categorization
- Any custom fields via metadata parameter

## Session Management

### Session Architecture

```
User (alice)
    ├─ Session 1: "alice_work"
    │   └─ ChatMemoryBuffer (short-term)
    │
    ├─ Session 2: "alice_personal"
    │   └─ ChatMemoryBuffer (short-term)
    │
    └─ Long-term Memory (shared across sessions)
        ├─ Preferences
        ├─ Interactions
        └─ Actions
```

### Memory Hierarchy

1. **Short-term (Session Memory)**
   - Stored in `ChatMemoryBuffer`
   - Cleared when session ends
   - Context for current conversation

2. **Long-term (Qdrant)**
   - Persistent across sessions
   - Semantic search enabled
   - Survives restarts

## Scalability Considerations

### Current Implementation

- **Users**: Supports millions (single collection)
- **Memories per user**: Thousands to millions
- **Concurrent sessions**: Limited by Python GIL

### Optimization Strategies

**For Production:**

1. **Async/Await**
   ```python
   # Future enhancement
   async def chat_async(user_id, message):
       # Non-blocking operations
   ```

2. **Connection Pooling**
   ```python
   # Reuse agent instances
   agent_pool = [ConciergeAgent() for _ in range(10)]
   ```

3. **Caching**
   ```python
   # Cache frequently accessed preferences
   @lru_cache(maxsize=1000)
   def get_user_preferences(user_id):
       # ...
   ```

4. **Batch Operations**
   ```python
   # Store multiple memories at once
   memory_store.store_memories_batch(user_id, memories)
   ```

### Qdrant Scaling

**Vertical Scaling:**
- Increase CPU/RAM for single instance
- Good for up to ~10M vectors

**Horizontal Scaling (Qdrant Cloud):**
- Distributed collections
- Automatic sharding
- For 10M+ vectors

## Security & Privacy

### Data Isolation

**Mechanism:**
- Every query includes `user_id` filter
- Qdrant enforces filter at index level
- No way to bypass filter in API

**Verification:**
```python
# All retrievals MUST include user_id filter
filters = [ExactMatchFilter(key="user_id", value=user_id)]
# This is enforced in MultiTenantMemoryStore
```

### GDPR Compliance

**Right to be Forgotten:**
```python
agent.clear_user_data(user_id)
# Deletes all vectors with matching user_id
```

**Data Portability:**
```python
# Future enhancement
profile = agent.export_user_data(user_id)
# Returns all user data in portable format
```

### API Key Management

**Best Practices:**
- Store in environment variables
- Use secret management (AWS Secrets Manager, etc.)
- Rotate regularly
- Never commit to git

## Error Handling

### Connection Failures

```python
try:
    agent.chat(user_id, message)
except ConnectionError:
    # Qdrant unavailable
    # Fall back to stateless mode or retry
```

### Missing Dependencies

```python
try:
    from llama_index import ...
except ImportError:
    # Install dependencies
    raise RuntimeError("Run: pip install -r requirements.txt")
```

### User Not Found

```python
# Graceful handling
memories = retrieve_memories(user_id)
if not memories:
    # First time user - no context
    return default_response()
```

## Monitoring & Observability

### Key Metrics to Track

1. **Memory Usage**
   - Memories per user
   - Total collection size
   - Growth rate

2. **Performance**
   - Query latency
   - Retrieval time
   - LLM response time

3. **User Activity**
   - Active users
   - Interactions per user
   - Session duration

### Logging Strategy

```python
import logging

logger = logging.getLogger(__name__)

# Log important events
logger.info(f"User {user_id} created")
logger.info(f"Stored memory for {user_id}")
logger.warning(f"No memories found for {user_id}")
logger.error(f"Failed to store memory: {error}")
```

## Testing Strategy

### Unit Tests

- Test each component in isolation
- Mock Qdrant connections
- Verify user isolation
- Check GDPR compliance

### Integration Tests

- Test with real Qdrant instance
- Verify end-to-end flows
- Test multi-user scenarios
- Validate semantic search

### Performance Tests

- Load testing with many users
- Concurrent session handling
- Memory retrieval at scale

## Future Enhancements

### Planned Features

1. **Async Support**
   - Non-blocking operations
   - Better concurrency

2. **Advanced Analytics**
   - User behavior patterns
   - Memory usage insights
   - Conversation quality metrics

3. **Memory Compression**
   - Summarize old interactions
   - Reduce storage costs
   - Maintain relevance

4. **Multi-modal Memories**
   - Store images, audio
   - Rich user context

5. **Team/Organization Support**
   - Shared memories within teams
   - Hierarchical access control

## References

- [LlamaIndex Documentation](https://docs.llamaindex.ai/)
- [Qdrant Documentation](https://qdrant.tech/documentation/)
- [OpenAI API Reference](https://platform.openai.com/docs/)
- [Multi-Tenancy Patterns](https://qdrant.tech/documentation/guides/multiple-partitions/)
