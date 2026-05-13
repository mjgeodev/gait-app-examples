---
icon: material/brain
---

# Concepts

## GAIT Deployment

A typical GAIT deployment follows this approach 
![GAIT Deployment](images/deployment.png){ width="1000" }

GAIT sits in the middle with ArcGIS Pro, MCP, and server integrations. All of this plugs directly into the ArcGIS ecosystem. 

## GAIT Architecture
GAIT uses Agents which contain multiple components

![GAIT Components](images/Components.png){ width="1000" }

### LLM
The toolkit integrates with various LLM providers through the [LiteLLM](https://github.com/BerriAI/litellm) library, providing unified access to multiple AI providers and models

### Messages
Message utilities provide standardized message creation functions for different conversation roles:

- `s_message()` - Creates system messages
- `u_message()` - Creates user messages  
- `a_message()` - Creates assistant messages
- `t_message()` - Creates tool/function call messages
- `i_message()` - Creates user messages with image content for vision models

The `MessageType` and `MessageRole` types define the structure and roles for conversation messages.

### Agent
The `Agent` class is the core component for creating LLM-powered agents. It handles:

- Model configuration and parameter management
- Function/tool integration and execution
- Conversation history management
- Response generation and processing
- Error handling for tool execution

Agents can be configured with custom models, functions, and instructions, making them flexible for various use cases.

### Multi Agent Orchestrator (MOA)
The `MAO` (Multi Agent Orchestrator) class manages multi-agent conversations and handoffs:

- Orchestrates conversations between multiple agents
- Handles agent transitions and handoffs
- Supports both synchronous and asynchronous execution
- Manages conversation state across agent switches
- Provides iteration control and termination logic

### Dialog
Dialog classes manage conversation history and message storage:

- `Dialog` - Abstract base class for conversation management
- `DialogInMemory` - In-memory conversation storage
- `DialogSlidingWindow` - Conversation storage with a sliding window to limit memory usage

Dialogs support message addition, iteration, cloning, and context management.

**Note**: Dialog instances are session-based and stateful, maintaining conversation history and context throughout a session, unlike Agents which are stateless and application-based with respect to their instantiation.

### Tools
Tools can be easily added to agents to extend their capabilities using two main approaches:

#### Function-based Tools with Sphinx Docstrings

Functions registered with Agent instances must have well-defined Sphinx-compliant docstrings:

```python
def calculate_percentage(value: float, percentage: float) -> float:
    """Calculate what percentage of a value is.

    :param value: The value to calculate the percentage of.
    :param percentage: The percent value. Has to be between 0 and 100.
    :return: The percentage value.
    """
    return value * percentage / 100.0
```

The docstring parser extracts parameter descriptions and converts them to OpenAI tool schema using the `function_to_tool()` utility.

#### Pydantic BaseModel Callable Tools

Pydantic BaseModel subclasses can be registered as callable tools by:

1. **Defining the BaseModel with field descriptions:**
```python
class GetLatLon(BaseModel):
    """Get the latitude and longitude of a given location."""
    
    location: str = Field(
        ...,
        description="A location, can be a place, city, state, zipcode, state or country."
    )
```

2. **Implementing `__call__` method:**
```python
def __call__(self, *args, **kwargs):
    return {"location": self.location, "longitude": lon, "latitude": lat}
```

3. **Registering the class (not instance) with Agent:**
```python
agent = Agent(
    model="azure/gpt-4.1",
    functions=[GetLatLon, GetRoute, GetCurrentTemperature]  # Class references
)
```

### ScratchPad

A scratchpad is a key–value store for temporary data that persists across steps in a workflow. In LLMs, it’s used to hold intermediate results or large objects outside the message text, allowing prompts to reference data by key instead of embedding details. This keeps context manageable while preserving access to needed information.

#### Usage 

**Creating a Scratchpad:**
```python
s = Scratchpad.instance()  # Create an in-memory implementation
```

**Setting and Getting Values:**
```python
# Set value using dictionary syntax
s["foo"] = "bar"

# Get value using attribute access
value = s.foo  # Returns "bar"

# Set value using attribute access
s.bar = "foo"

# Get value using dictionary syntax
value = s["bar"]  # Returns "foo"
```

**Handling Missing Values:**
```python
# Missing attributes return None
missing_value = s.missing  # Returns None
```

**Iterating Over Contents:**
```python
for key, value in s:
    print(f"{key} = {value}")
```

### Observer

Observer classes provide monitoring and logging capabilities for agent activities:

- `Observer` - Abstract base class for synchronous observation
- `AObserver` - Abstract base class for asynchronous observation
- `ObserverNoop` - No-operation observer (default)
- `ObserverLogging` - Standard logging observer
- `ObserverLoguru` - Loguru-based logging observer

### Flow

Flow is a programming model for building structured agent workflows that execute chains of Nodes linked by actions. 

#### Example Flow 
![GAIT Flow](images/flow.png){ width="1000" }

This is an example of a base flow that comes prebuilt with FastAPI. 

- It starts with the router which decides where a users question is routed based on prompt examples called utterances. 
- If the router determines the users prompt is a non spatial question, it will route to the general ChatAgent node for general questions.
- If the router determines the users prompt is a spatial question, it will route to the FEL node.
- If the router determine the users prompt is a question about statistics, it will route the summ stat node. 

Users have the ability to write their own custom nodes and agents (Ex: if you wanted an agent to fetch weather data from an external API). See `examples/BaronWeather` for more details.

## Model Context Protocol (MCP)

MCP agents are AI agents that use the Model Context Protocol (MCP) to securely connect a language model to external tools, data sources, and services.

- Request structured context (files, APIs, databases)
- Execute actions (read, write, query, automate) with clear boundaries
- Keep tool access explicit, auditable, and secure

For example you can write custom python functions that call an external weather api and turn the functions into an MCP agent. The agent then can be invoked by an LLM to perform advanced workflows (like fetching specific weather conditions) with a single prompt. 

## Knowledge Base System

Generated by the GAITAdmin toolbox's "Prepare Existing Locations" tool, the knowledge base contains:

### Layer Metadata (.json files)
- Layer names, aliases, spatial types, display names
- Field metadata: names, aliases, data types, value ranges (min/max)
- Domain codes and hints
- Sample values (configurable max values per field)

### FEL Training Examples
- FEL0: Routing examples directing queries to FEL1 or FEL2
- FEL1: Single-layer query examples with WHERE clauses
- FEL2: Two-layer spatial relationship examples with distance/relationship parameters

### Vector Embeddings (.npz files)
- Semantic vectors for query matching and routing