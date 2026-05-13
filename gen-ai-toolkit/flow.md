# Flow System Architecture

The Flow module provides a declarative, state-machine-based workflow execution engine with support for synchronous and asynchronous operations. It's designed for building complex multi-step processes with conditional routing, parallel execution, and error handling.

---

## Quick Concepts

**Flows** are task orchestrators that execute a chain of **Nodes** in sequence:

```python
from gait.flow import Node, Flow, FlowObserverConsole
from gait.scratchpad import ScratchpadInMemory

# Define nodes
start = MyStartNode()
process = MyProcessNode()
end = MyEndNode()

# Chain nodes with >> operator
(start >> process >> end)

# Execute flow
flow = Flow(start=start, scratchpad=ScratchpadInMemory(), observer=FlowObserverConsole())
flow()
```

**Key design principles:**
- **Declarative**: Define workflows as a chain of nodes
- **Stateful**: Scratchpad carries session data between nodes
- **Observable**: Hooks into flow/node lifecycle events
- **Composable**: Nodes can coordinate, fork, or run in parallel

---

## Class Hierarchy

```mermaid
classDiagram
    %% Abstract Base Classes
    class ABC {
        <<abstract>>
    }

    class OnMessage {
        <<abstract>>
        +on_message(message: Any) void
    }

    %% Observer Classes
    class FlowObserver {
        <<abstract>>
        +on_flow_start(flow: FlowABC) None|Awaitable[None]
        +on_flow_end(flow: FlowABC) None|Awaitable[None]
        +on_node_start(node: Node) None|Awaitable[None]
        +on_node_end(node: Node) None|Awaitable[None]
        +on_node_exception(node: Node, exception: Exception) None|Awaitable[None]
        +instance() FlowObserver
    }

    class FlowObserverNoop {
        +on_flow_start(flow: FlowABC) None
        +on_flow_end(flow: FlowABC) None
        +on_node_start(node: Node) None
        +on_node_end(node: Node) None
        +on_node_exception(node: Node, exception: Exception) None
        +on_message(message: Any) None
    }

    class Observer {
        <<abstract>>
        +__call__(message: str, category: str) None
        +acall(message: str, category: str) None
        +instance() Observer
    }

    class ObserverNoop {
        +__call__(message: str, category: str) None
        +acall(message: str, category: str) None
    }

    class ObserverConsole {
        +__call__(message: str, category: str) None
        +acall(message: str, category: str) None
    }

    class ObserverLogging {
        -logger: Logger
        +__call__(message: str, category: str) None
        +acall(message: str, category: str) None
    }

    class ObserverLoguru {
        -logger: Logger
        +__call__(message: str, category: str) None
        +acall(message: str, category: str) None
    }

    %% Node Classes
    class Transition {
        +action: str
        +orig: Node
        +__init__(action: str, orig: Node)
        +__rshift__(dest: Node) Node
    }

    class Node {
        <<abstract>>
        +DEFAULT: str
        -_action_node_dict: Dict[str, Node]
        +set_action_node(action: str, node: Node) void
        +exec(scratchpad: Scratchpad, on_message: OnMessage) str|Awaitable[str]
        +__call__(scratchpad: Scratchpad, on_message: OnMessage) Optional[Node]|Awaitable[Optional[Node]]
        +__rshift__(node: Node) Node
        +__sub__(action: str) Transition
    }

    class ANode {
        <<abstract>>
        +exec(scratchpad: Scratchpad, on_message: OnMessage) str|Awaitable[str]
        +__call__(scratchpad: Scratchpad, on_message: OnMessage) Optional[Node]
    }

    class CNode {
        +SUCCESS: str
        +FAILURE: str
        +EXCEPTION: str
        +RESULTS: str
        +nodes: tuple[ANode]
        +__init__(*nodes: ANode)
        +exec(scratchpad: Scratchpad, observer: Observer) str
    }

    class PNode {
        <<abstract>>
        +_prep(scratchpad: Scratchpad, on_message: OnMessage) Iterable
        +_exec(scratchpad: Scratchpad, on_message: OnMessage, item: Any) Any
        +_post(scratchpad: Scratchpad, on_message: OnMessage, exec_resp: Iterable) str
        +exec(scratchpad: Scratchpad, on_message: OnMessage) str
    }

    %% Flow Classes
    class FlowState {
        +node: Node
        +scratchpad: Scratchpad
    }

    class FlowABC {
        <<abstract>>
        +scratchpad: Scratchpad
        +observer: Observer
        +start: Node
        -_prev: Node
        -_curr: Node
        +__init__(start: Node, scratchpad: Scratchpad, observer: Observer, **kwargs)
        +__getattr__(name: str) Any
        +__setattr__(name: str, value: Any) void
        +__setitem__(key: str, value: Any) void
        +__getitem__(key: str) Any
        -_put_kwargs(**kwargs) void
        +__call__(**kwargs) FlowABC
        +dump_state() FlowState
        +load_state(state: FlowState) void
    }

    class Flow {
        +__init__(start: Node, scratchpad: Scratchpad, observer: Observer, **kwargs)
        +__call__(**kwargs) FlowABC
    }

    class AFlow {
        +__init__(start: Node, scratchpad: Scratchpad, observer: Observer, **kwargs)
        +__call__(**kwargs) FlowABC
    }

    %% Inheritance relationships
    ABC <|-- OnMessage
    ABC <|-- Observer
    ABC <|-- Node
    ABC <|-- ANode
    ABC <|-- PNode
    ABC <|-- FlowABC

    Observer <|-- ObserverNoop
    Observer <|-- ObserverConsole
    Observer <|-- ObserverLogging
    Observer <|-- ObserverLoguru

    Node <|-- ANode
    ANode <|-- CNode
    ANode <|-- PNode

    FlowABC <|-- Flow
    FlowABC <|-- AFlow

    %% Composition relationships
    Node --> Transition : creates
    Transition --> Node : references
    FlowABC --> Node : contains
    FlowABC --> Observer : uses
    FlowState --> Node : contains
    CNode --> ANode : coordinates
```

---

## Component Reference

### Nodes

Nodes are the building blocks of flows. They execute logic and route to the next node based on their return value.

**Node** - Synchronous or async node base class
- `exec()`: Execute the node's core logic; return an action string for routing
- `__call__()`: Called by the flow; handles routing based on `exec()` result
- `__rshift__(>>)`: Operator to chain nodes sequentially
- `__sub__(-)`: Operator to define conditional routes (e.g., `node - "error" >> error_handler`)

**ANode** - Async-first base class
- Use when nodes need to perform async operations
- Signature: `async exec()` and `async __call__()`

**CNode** - Coordination node for parallel async operations
- Executes multiple async nodes concurrently
- Returns action based on overall success/failure
- Stores results in scratchpad under `RESULTS` key

**PNode** - Parallel processing node with MapReduce pattern
- `_prep()`: Prepare data for batch processing
- `_exec()`: Process individual items (can be overridden per implementation)
- `_post()`: Aggregate results after all items processed
- Useful for bulk operations on collections

### Flow Execution

**Flow** - Synchronous flow executor
- Use for flows where all nodes are synchronous or can block
- Traces execution path through node chain
- Returns final FlowState after completion

**AFlow** - Asynchronous flow executor
- Use for flows with async nodes
- Manages async context for all nodes
- Returns final FlowState after completion

**FlowABC** - Abstract base shared by Flow and AFlow
- Provides dict-like interface to scratchpad: `flow["key"] = value`
- Provides attribute access to scratchpad: `flow.key = value`
- `dump_state()`: Serialize flow state for persistence
- `load_state()`: Restore flow from saved state

### Observers

Observers monitor flow execution lifecycle using a unified pattern with both sync and async support. Implement custom observers by inheriting from `Observer` base class.

**Observer** (unified for sync and async):
- `__call__(message, category)`: Synchronous observer callback
- `acall(message, category)`: Asynchronous observer callback (awaitable)
- Categories: `flow_start`, `flow_end`, `node_start`, `node_end`, `node_exception`
- Returns `None`

**Built-in implementations:**
- `ObserverNoop`: No-op observer (default, minimal overhead)
- `ObserverConsole`: Prints messages to console for debugging
- `ObserverLogging`: Structured logging via Python logging module
- `ObserverLoguru`: Structured logging with loguru library
- `ObserverLangfuse`: Integration with Langfuse observability platform

**Usage:**
```python
# Create observer
observer = ObserverConsole()

# Use in Flow (sync)
flow = Flow(start=node, observer=observer)
flow(prompt="...")

# Use in AFlow (async)
aflow = AFlow(start=anode, observer=observer)
await aflow(prompt="...")
```

The same observer instance works for both `Flow` and `AFlow` - the framework automatically calls `__call__()` for sync flows and `acall()` for async flows.

---

## Patterns & Usage

### Basic Sequential Flow

```python
from gait.flow import Node, Flow
from gait.scratchpad import ScratchpadInMemory

class StepA(Node):
    async def exec(self, scratchpad, on_message):
        scratchpad["step_a_result"] = "done"
        return Node.DEFAULT

class StepB(Node):
    async def exec(self, scratchpad, on_message):
        result = scratchpad["step_a_result"]
        scratchpad["step_b_result"] = f"processed: {result}"
        return Node.DEFAULT

# Chain and execute
start = StepA()
start >> StepB()

flow = Flow(start=start, scratchpad=ScratchpadInMemory())
flow()
```

### Conditional Routing

```python
class Router(Node):
    async def exec(self, scratchpad, on_message):
        if some_condition:
            return "success"
        else:
            return "error"

class SuccessHandler(Node):
    async def exec(self, scratchpad, on_message):
        scratchpad["status"] = "succeeded"
        return Node.DEFAULT

class ErrorHandler(Node):
    async def exec(self, scratchpad, on_message):
        scratchpad["status"] = "failed"
        return Node.DEFAULT

router = Router()
router - "success" >> SuccessHandler()
router - "error" >> ErrorHandler()

flow = Flow(start=router, scratchpad=ScratchpadInMemory())
flow()
```

### Loops

```python
class LoopNode(Node):
    async def exec(self, scratchpad, on_message):
        count = scratchpad.get("count", 0)
        if count < 3:
            scratchpad["count"] = count + 1
            return "continue"  # Routes back to self
        return Node.DEFAULT

end = EndNode()

loop = LoopNode()
loop - "continue" >> loop  # Self-reference for looping
loop >> end

flow = Flow(start=loop, scratchpad=ScratchpadInMemory())
flow()
```

### Parallel Async Execution (CNode)

```python
from gait.flow import CNode, ANode

class Task1(ANode):
    async def exec(self, scratchpad, on_message):
        await asyncio.sleep(1)
        return "success"

class Task2(ANode):
    async def exec(self, scratchpad, on_message):
        await asyncio.sleep(0.5)
        return "success"

coordinator = CNode(Task1(), Task2())

flow = AFlow(start=coordinator, scratchpad=ScratchpadInMemory())
await flow()
```

### Batch Processing (PNode)

```python
from gait.flow import PNode

class BatchProcessor(PNode):
    def _prep(self, scratchpad, on_message):
        # Prepare items for processing
        return [1, 2, 3, 4, 5]

    def _exec(self, scratchpad, on_message, item):
        # Process individual item
        return item * 2

    def _post(self, scratchpad, on_message, results):
        # Aggregate results
        scratchpad["batch_results"] = list(results)
        return Node.DEFAULT

flow = Flow(start=BatchProcessor(), scratchpad=ScratchpadInMemory())
flow()
```

---

## Key Design Patterns

| Pattern | Implementation |
|---------|----------------|
| **Observer** | FlowObserver hierarchy for monitoring execution |
| **State Machine** | Node-based transitions with action routing |
| **Template Method** | PNode's `_prep()`, `_exec()`, `_post()` pattern |
| **Strategy** | Different flow engines (sync vs async) |
| **Builder** | Fluent API with `>>` and `-` operators |

---

## Utilities

**flow_to_mermaid()** - Visualize flow structures as Mermaid diagrams

```python
from gait.flow import flow_to_mermaid

diagram = flow_to_mermaid(start_node)
print(diagram)  # Mermaid syntax for rendering
```

---

## State Management

Scratchpad is the session-level state container shared across all nodes in a flow.

```python
flow = Flow(start=start_node, scratchpad=ScratchpadInMemory())

# Dict-like access
flow["key"] = "value"
value = flow["key"]

# Attribute access (syntactic sugar)
flow.key = "value"
value = flow.key

# Persist and restore state
state = flow.dump_state()
# ... do something ...
flow2 = Flow(start=start_node, scratchpad=ScratchpadInMemory())
flow2.load_state(state)
```

---

## Debugging & Observability

Use observers to trace flow execution:

```python
from gait.flow import FlowObserverLoguru

observer = FlowObserverLoguru(level="DEBUG")
flow = Flow(start=start_node, scratchpad=ScratchpadInMemory(), observer=observer)
flow()
```

Observer hooks provide visibility into:
- Flow start/completion
- Node execution timing
- Exceptions and error handling
- Custom messages via `on_message()`
