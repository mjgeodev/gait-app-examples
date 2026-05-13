---
icon: material/api
---

# API Reference

## Agent Class

The Agent class is the primary interface for creating AI-powered spatial analysis capabilities.

```python
from gait import Agent

class Agent:
    def __init__(
        self,
        model: str,
        functions: List[Callable] = None,
        instructions: str = None,
        temperature: float = 0.1,
        max_tokens: int = None,
        observer: Observer = None
    )
```

**Parameters:**

- `model`: LLM model identifier (e.g., "azure/gpt-4", "gpt-4", "claude-3-sonnet")
- `functions`: List of callable functions/tools available to the agent
- `instructions`: System instructions defining agent behavior and expertise
- `temperature`: Randomness in responses (0.0 = deterministic, 1.0 = creative)
- `max_tokens`: Maximum tokens in response
- `observer`: Observer instance for monitoring and logging