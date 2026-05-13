# GenAIToolkit Components

![Architecture Overview](media/Components.png)

## LLM

The toolkit integrates with various LLM providers through the [LiteLLM](https://github.com/BerriAI/litellm) library, providing unified access to multiple AI providers and models:

- **Provider Support**: Integrates with major LLM providers including OpenAI, Azure, Anthropic, Google, Ollama, and many others
- **Model Composition**: An LLM is composed of a provider (e.g., OpenAI, Azure, Anthropic) and a specific model (e.g., gpt-4.1, claude-sonnet, gemini-pro)
- **Message Passing System**: LLMs operate as message passing systems, processing sequences of messages with different roles (system, user, assistant, tool)
- **Unified Interface**: LiteLLM provides a consistent API across different providers, allowing seamless switching between models
- **Function Calling**: Supports tool/function calling capabilities across compatible models
- **Model Management**: The Agent class handles model interactions, parameter configuration, and response processing
- **Provider-Agnostic**: Write once, run on any supported LLM provider without code changes

## Messages

Message utilities provide standardized message creation functions for different conversation roles:
- `s_message()` - Creates system messages
- `u_message()` - Creates user messages  
- `a_message()` - Creates assistant messages
- `t_message()` - Creates tool/function call messages
- `i_message()` - Creates user messages with image content for vision models

The `MessageType` and `MessageRole` types define the structure and roles for conversation messages.

## Agent

The `Agent` class is the core component for creating LLM-powered agents. It handles:
- Model configuration and parameter management
- Function/tool integration and execution
- Conversation history management
- Response generation and processing
- Error handling for tool execution

Agents can be configured with custom models, functions, and instructions, making them flexible for various use cases.

## Multi Agent Orchestrator (MOA)

The `MAO` (Multi Agent Orchestrator) class manages multi-agent conversations and handoffs:
- Orchestrates conversations between multiple agents
- Handles agent transitions and handoffs
- Supports both synchronous and asynchronous execution
- Manages conversation state across agent switches
- Provides iteration control and termination logic

## Dialog

Dialog classes manage conversation history and message storage:
- `Dialog` - Abstract base class for conversation management
- `DialogInMemory` - In-memory conversation storage
- `DialogSlidingWindow` - Conversation storage with a sliding window to limit memory usage

Dialogs support message addition, iteration, cloning, and context management.

**Note**: Dialog instances are session-based and stateful, maintaining conversation history and context throughout a session, unlike Agents which are stateless and application-based with respect to their instantiation.

## Tools

The tools module provides pre-built integrations:
- `current_time` - Get current date and time
- `DuckDuckGoSearch` - Web search capabilities
- `YFinance` - Financial data retrieval

Tools can be easily added to agents to extend their capabilities using two main approaches:

### Function-based Tools with Sphinx Docstrings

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

### Pydantic BaseModel Callable Tools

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

### Tool Features

- **Scratchpad Integration**: Functions can access the scratchpad by including `__SCRATCHPAD__` in their signature
- **State Management**: Callable classes can maintain internal state between calls
- **Error Handling**: Exceptions in tools are caught and converted to error messages
- **Mixed Registration**: Agents support mixing regular functions, callable instances, and BaseModel classes
- **Return Type Handling**: Functions can return primitives, dicts, lists, or Pydantic models
- **Schema Conversion**: `function_to_tool()` and `pydantic_to_tool()` utilities convert tools to OpenAI schema

## ScratchPad

The `Scratchpad` system provides key-value storage for sharing data between function calls and agents:
- `Scratchpad` - Abstract base class for data storage
- `ScratchpadInMemory` - In-memory key-value storage

Scratchpads enable persistent state management across agent interactions and function executions.

### Purpose and Design

A scratchpad is a conceptual and practical tool used to store temporary data that needs to persist across different stages or states within a process. It acts as a placeholder for various 'things', such as computational results, references, or other relevant information, which may be needed later in the workflow. The scratchpad functions similarly to a Python dictionary, allowing data to be stored and retrieved efficiently using unique keys.

### LLM Context Management

In the context of a Large Language Model (LLM), a scratchpad becomes especially valuable. It serves as a repository for items that need to be referenced within messages to maintain context or to keep track of intermediate results, without cluttering the message content itself. For instance, when handling a geometric point with x and y coordinates, you can instruct the LLM to buffer this data via a tool call, effectively offloading the detailed geometry from the main message. Instead of embedding the full point geometry directly into the message—potentially enlarging the message and introducing mostly irrelevant data—you can store the buffered geometry in the scratchpad using a specific key. Then, in the message, you include only a reference key to this data.

### Usage Patterns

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

### Key Features

- **Dual Access Patterns**: Values can be set and retrieved using both dictionary notation (`s["key"]`) and attribute access (`s.key`)
- **Graceful Missing Value Handling**: Accessing non-existent keys returns `None` instead of raising exceptions
- **Iterable Interface**: Supports iteration over key-value pairs for inspection and debugging
- **LLM Integration**: Functions can access the scratchpad by including `__SCRATCHPAD__` in their signature

**Note**: ScratchPad instances are session-based and stateful, maintaining data and state throughout a session, unlike Agents which are stateless and application-based with respect to their instantiation.

## Observer

Observer classes provide monitoring and logging capabilities for agent activities:
- `Observer` - Abstract base class for synchronous observation
- `ObserverNoop` - No-operation observer (default)
- `ObserverLogging` - Standard logging observer
- `ObserverLoguru` - Loguru-based logging observer

Observers track agent lifecycle events, function calls, content generation, and exceptions.

## Agency

The `Agency` class provides operator-based agent routing and management:
- Routes conversations to appropriate agents using an Operator
- Manages agent handoffs and transitions
- Handles iteration control and termination
- Integrates with Dialog, Scratchpad, and Observer systems

## Operator

The `Operator` system handles intelligent agent routing:
- `Operator` - Abstract base class for agent routing
- `OperatorLiteLLM` - LLM-based agent selection and routing

Operators analyze conversation context to determine the most appropriate agent to handle each request.

## Flow

Flow-based programming model for building structured agent workflows that execute chains of nodes linked by actions:

- `Flow` - Synchronous flow execution
- `AFlow` - Asynchronous flow execution  
- `FlowObserver` - Flow monitoring and logging (Console, Loguru, Noop variants)
- State management and transitions between workflow steps
- Mermaid diagram visualization with `display_markdown()`

### Key Characteristics

- **Stateless Chain**: Node chains are stateless and created at application startup
- **Stateful Execution**: Flow execution is stateful, passing a Scratchpad between nodes
- **Cheap Creation**: Flows are inexpensive to create for each execution
- **Dynamic Attributes**: Flow instances support dynamic attribute access to scratchpad values

### Usage Patterns

**Basic Sequential Flow:**
```python
class ProcessNode(Node):
    def exec(self, sp: Scratchpad) -> str:
        sp.result = "processed"
        return Node.DEFAULT

(start := ProcessNode()) >> EndNode()
flow = Flow(start)
flow(input_data="example")  # Arguments go to scratchpad
```

**Conditional Routing:**
```python
class RouterNode(Node):
    def exec(self, sp: Scratchpad) -> str:
        return "path_a" if sp.condition else "path_b"

router = RouterNode()
router - "path_a" >> NodeA()
router - "path_b" >> NodeB()
```

**Iterative Loops:**
```python
class LoopNode(Node):
    def exec(self, sp: Scratchpad) -> str:
        sp.counter += 1
        return "continue" if sp.counter < sp.max else Node.DEFAULT

loop = LoopNode()
loop - "continue" >> loop  # Self-reference creates loop
```

## Nodes

Node-based workflow building blocks for Flow systems with different execution patterns:

- `Node` - Abstract base class for synchronous workflow nodes
- `ANode` - Abstract base class for asynchronous workflow nodes  
- `PNode` - Parallel execution node for concurrent MapReduce operations
- Transition management and action-based routing between nodes

### Node Types

**Synchronous Nodes (`Node`):**
- Implement `exec(scratchpad: Scratchpad) -> str` method
- Return action strings to route to next node or `Node.DEFAULT` for linear flow
- Can maintain internal state between executions
- Terminal nodes don't need to return actions

**Asynchronous Nodes (`ANode`):**
- Implement `async exec(scratchpad: Scratchpad) -> str` method
- Support async operations within node execution
- Used with `AFlow` for asynchronous workflow execution

**Parallel Nodes (`PNode`):**
- Implement three async methods for MapReduce pattern:
  - `_prep()` - Prepare items for parallel processing
  - `_exec()` - Process individual items concurrently  
  - `_post()` - Reduce/aggregate results
- Automatic parallelization using `asyncio.gather()`

### Node Linking Syntax

- `>>` operator - Default transition to next node
- `-` operator - Action-based transition: `node - "action" >> target_node`
- Self-referencing - Create loops: `node - "continue" >> node`
- Multiple actions - One node can route to multiple targets based on different actions

## FEL System (Find Existing Location)

The FEL system provides a three-layer abstraction for spatial and semantic search across multiple backends:

### Query Abstractions

- **FEL0** - Two-layer relationship queries: `layer1` and `layer2` parameters
- **FEL1** - Single layer queries with optional WHERE clause: `layer` and `where` parameters
- **FEL2** - Full spatial queries: `layer`, `where`, `geometry`, and `distance` parameters

Each level can be converted to the next using `to_fel1()`, `to_fel2()` methods.

### Search Implementations

- **FELEmb0/1/2** - Embedding-based semantic search at different abstraction levels
- **FELLLM0/1/2** - LLM-based search with customizable system prompts
- **FELChroma** / **FELFAISS** - Vector store backends for semantic search
- **FEL*ToDuckDB** / **FEL*ToSQL** - SQL generation for database backends

### FEL Infrastructure

- **FELFlow** - Flow-based FEL query processing
- **FELEmb** / **FELEmb0** / **FELEmb1** / **FELEmb2** - Embedding-based FEL search
- **Layer** / **Layers** - FEL layer configuration and metadata management
- **FELColumn** - Column metadata representation

## Semantic Routing

The `SemanticRouter` system enables intelligent intent-based message routing:

- **SemanticRouter** - Main router for intent classification and message routing
- **Route** / **RouteScore** - Route definitions and similarity scoring
- **RouterEncoder** - Abstract interface for encoding messages
- **RouterEncoderFastembed** - Local embedding-based encoding (fast, offline)
- **RouterEncoderLiteLLM** - LLM-based encoding for more sophisticated understanding
- **RouterIndex** - Route index management for efficient matching

## Chat Module

High-level chat nodes that combine agents with FEL and flow-based processing:

- **ChatAgent** - Core chat agent node for conversational flows
- **ChatRouter** - Routes conversations based on context
- **ChatEmb0/1/2** - Embedding-based search at different FEL abstraction levels
- **ChatLLM0/1/2** - LLM-based processing at different FEL abstraction levels
- **ChatDataFEL**, **ChatDataTable**, **ChatDataText** - Response data types
- **ChatResponse** - Unified chat response wrapper

## Summary Statistics

Statistical computation and aggregation system:

- **SummaryStatistic** - Base statistical entity and definitions
- **SummaryStatisticGenerator** - Generates statistics from data
- **SummaryStatisticAgent** - Agent-based statistic retrieval
- **SummStatLLM** - LLM-assisted statistical reasoning
- **SummaryStatisticIndex** / **SummaryStatisticIndexLocal** - Search indexes for statistics
- **SummaryStatisticEncoder** - Embedding generation for statistics

## Feedback System

User feedback collection and management:

- **Feedback** - Abstract base class for feedback storage
- **FeedbackCSV** - File-based feedback storage
- **FeedbackStore** - Database-backed feedback (SQL)
- **FeedbackManager** - Unified feedback management interface

## Database Integrations

Backend support for query execution and data retrieval:

- **IdrisDuckDB** - DuckDB integration for efficient SQL queries (primary backend)
- **IdrisPostGIS** - PostGIS/PostgreSQL with geospatial support
- **IdrisSparkSQL** - Apache Spark for distributed queries
- **IdrisDatabricks** - Databricks platform integration

## Model Context Protocol (MCP)

Integration with Claude's Model Context Protocol:

- **MCPAgent** - Agent with MCP server integration
- **MCPServer** - Abstract MCP server base
- **MCPServerStdio** - Standard input/output MCP server
- **MCPServerSSE** - Server-Sent Events MCP server

## Architecture Overview

The following diagram illustrates the relationship between core components, showing how an Agent integrates with static properties (LLM, Tools) and runtime components (Scratchpad, Dialog):

```mermaid
classDiagram
    class Agent {
        -model: string
        -name: string
        -description: string
        -instructions: string
        -functions: List[Callable]
        -params: dict
        +__call__(dialog, scratchpad, observer)
    }

    class LLM {
        <<interface>>
        +provider: string
        +model_name: string
        +completion(messages, tools)
    }

    class Tools {
        <<static>>
        +current_time()
        +DuckDuckGoSearch()
        +YFinance()
        +custom_functions()
    }

    class Observer {
        <<runtime>>
        +on_start()
        +on_content()
        +on_function()
        +on_observation()
        +on_exception()
        +on_end()
    }

    class Dialog {
        <<runtime>>
        +messages: List[MessageType]
        +add_message()
        +iterate()
    }

    class Scratchpad {
        <<runtime>>
        +get(key)
        +set(key, value)
        +reset()
    }

    Agent --> LLM : uses_static
    Agent --> Tools : has_static
    Agent --> Dialog : receives_runtime
    Agent --> Scratchpad : receives_runtime
    Agent --> Observer : receives_runtime

    LLM --> LiteLLM : integrates
    Tools --> FunctionSchemas : converts_to
    Dialog --> MessageHistory : maintains
    Scratchpad --> SessionState : stores
```

## Integration Patterns

### Agent + Flow + FEL

Combine agents with flow-based workflows and spatial search:

```python
# Flow nodes can use agents and FEL for complex reasoning
class ReasoningNode(Node):
    def __init__(self, agent: Agent, fel: FELFlow):
        self.agent = agent
        self.fel = fel

    def exec(self, sp: Scratchpad) -> str:
        # Use FEL to find relevant data
        results = self.fel(query=sp.user_query)
        sp.fel_results = results

        # Use agent to reason about results
        response = self.agent(dialog=sp.dialog, scratchpad=sp)
        sp.response = response
        return Node.DEFAULT
```

### Semantic Routing + Chat

Route conversations to appropriate chat flows based on intent:

```python
# Router selects appropriate chat flow
router = SemanticRouter(routes=[
    Route(name="geo_query", description="Geographic/spatial queries"),
    Route(name="general_qa", description="General question answering"),
])

# Chat flows handle specific domains
geo_chat = ChatFlow(fel_backend=FELEmb0(...))
qa_chat = ChatFlow(agent=general_agent)

# Route message to appropriate handler based on semantic similarity
```

### Feedback Loop

Collect and analyze user feedback for improvement:

```python
feedback_mgr = FeedbackManager(backend=FeedbackStore(db_url))

# Store feedback after chat interaction
feedback_mgr.add({
    "session_id": session_id,
    "user_query": query,
    "response": response,
    "rating": user_rating
})

# Analyze patterns for system improvement
```
