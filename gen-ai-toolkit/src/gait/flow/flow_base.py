from __future__ import annotations

#
# Enable the implementation of a flow-based programming model
# https://www.anthropic.com/engineering/building-effective-agents
#
import traceback
from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass
from typing import Any, ClassVar, ItemsView

from ..dialog import Dialog
from ..license import requires_license
from ..observer import Observer
from ..scratchpad import Scratchpad


class Transition:
    """Represents a transition between nodes in a flow.

    Used to define conditional transitions based on actions returned
    by node execution. Supports the >> operator for clean syntax.
    """

    def __init__(
            self,
            action: str,
            orig: "Node",
    ) -> None:
        """Initialize a transition object.

        This object is used to define the transition from one node to another.

        :param action: The action that triggers the transition.
        :param orig: The original node.
        """
        self.action = action
        self.orig = orig

    def __rshift__(
            self,
            dest: "Node",
    ) -> "Node":
        """Set the destination node for this transition using the >> operator.

        :param dest: The destination node for the transition.
        :return: The destination node.
        """
        self.orig.set_action_node(self.action, dest)
        return dest


class Node(ABC):
    """Abstract base class for nodes in a flow-based programming model.

    Nodes represent individual units of execution that can be connected
    to form a flow. Each node executes some logic and returns an action
    that determines the next node to execute.
    """
    DEFAULT: ClassVar[str] = "default"

    def __init__(
            self,
            **kwargs,
    ) -> None:
        """Initialize a node object.
        """
        self._action_node_dict: dict[str, "Node"] = {}

    def __repr__(
            self,
    ) -> str:
        """Return a detailed string representation of the node.

        Returns the class name and a list of action/node pairs.

        :return: A string in the format "ClassName(actions={action1: NodeName1, action2: NodeName2, ...})".
        """
        actions = {action: node.__class__.__name__ for action, node in self._action_node_dict.items()}
        return f"{self.__class__.__name__}({actions=})"

    def __str__(
            self,
    ) -> str:
        """Return the class name of the node.

        :return: The class name.
        """
        return self.__class__.__name__

    def set_action_node(
            self,
            action: str,
            node: "Node",
    ) -> None:
        """Set the action and the node for the transition.

        :param action: The action that triggers the transition.
        :param node: The node to transition to.
        """
        self._action_node_dict[action] = node

    def get_action_node_items(
            self,
    ) -> ItemsView[str, "Node"]:
        """Get the action/node tuple items.
        """
        return self._action_node_dict.items()

    @abstractmethod
    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Execute the node and return the action.

        Synchronous execution. Subclasses can override this for sync execution,
        or override aexec() for async execution.

        :param scratchpad: A scratchpad instance.
        :param observer: An Observer instance.
        :param dialog: An optional Dialog instance.

        :return: The action that triggers the next node.
        """
        pass

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Asynchronously execute the node and return the action.

        Default implementation calls exec() synchronously. Subclasses can
        override this for true async execution.

        :param scratchpad: A scratchpad instance.
        :param observer: An Observer instance.
        :param dialog: An optional Dialog instance.

        :return: The action that triggers the next node.
        """
        return self.exec(scratchpad, observer, dialog)

    @requires_license("flow")
    def __call__(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> "Node | None":
        """Invoke the node and return the next node.

        :param scratchpad: A scratchpad instance.
        :param observer: An Observer instance.
        :param dialog: An optional Dialog instance.

        :return: The next node is based on the action returned by the `exec` method.
        """
        action = self.exec(scratchpad, observer, dialog)
        return self._action_node_dict.get(action, None)

    @requires_license("flow")
    async def acall(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> "Node | None":
        """Asynchronously invoke the node and return the next node.

        :param scratchpad: A scratchpad instance.
        :param observer: An Observer instance.
        :param dialog: An optional Dialog instance.

        :return: The next node based on the action returned by the `aexec` method.
        """
        action = await self.aexec(scratchpad, observer, dialog)
        return self._action_node_dict.get(action, None)

    def __rshift__(
            self,
            node: "Node",
    ) -> "Node":
        """Define the default transition from this node to another node.

        :param node: The destination node for the default transition.
        :return: The destination node.
        """
        self._action_node_dict[Node.DEFAULT] = node
        return node

    def __sub__(
            self,
            action: str,
    ) -> Transition:
        """Define a transition from this node to another node based on an action.

        :param action: The action that triggers the transition.
        :return: A transition object.
        """
        if not isinstance(action, str):
            raise TypeError("Action must be a string")
        return Transition(action, self)

    @classmethod
    def instance(
            cls,
    ) -> "Node":
        """Create an instance of Node.

        :return: An instance of NodeNoop.
        """
        return NodeNoop()


class NodeNoop(Node):
    """Noop implementation of Node"""

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Execute the node and return the action."""
        return Node.DEFAULT


@dataclass(slots=True, frozen=True)
class FlowState:
    """Immutable state snapshot of a flow execution.

    Contains the current node and scratchpad state, allowing flows
    to be paused, saved and resumed later.

    :param node: The current node in the flow.
    :param scratchpad: The current scratchpad state.
    """
    node: Node
    scratchpad: Scratchpad


class FlowABC(ABC):
    """Abstract base class for flow execution engines.

    Flows orchestrate the execution of connected nodes, managing state
    transitions and providing a scratchpad for data sharing between nodes.
    Supports both synchronous and asynchronous execution patterns.
    """

    def __init__(
            self,
            start: Node,
            scratchpad: Scratchpad | None = None,
            observer: Observer | None = None,
            dialog: Dialog | None = None,
            **kwargs,
    ) -> None:
        """Initialize a flow object.

        :param start: The starting node of the flow.
        :param scratchpad: The scratchpad object to use. If None, a new in-memory instance is created.
        :param observer: The flow observer for monitoring execution. If None, no observer is used.
        :param dialog: An optional Dialog instance to pass to nodes during execution.
        :param kwargs: Additional key-value pairs to store in the scratchpad.
        """
        self.scratchpad = scratchpad
        self.observer = observer
        self.dialog = dialog
        self.start = start
        self._prev = start
        self._curr = None
        self._put_kwargs(**kwargs)

    def _put_kwargs(
            self,
            **kwargs,
    ) -> None:
        """Put key-value pairs into the scratchpad.
        """
        for key, value in kwargs.items():
            self.scratchpad[key] = value

    @abstractmethod
    def __call__(
            self,
            **kwargs,
    ) -> "FlowABC":
        """Invoke the flow.

        :param kwargs: Additional key-value pairs to store in the scratchpad before execution.
        :return: The flow instance after execution.
        """
        pass

    def dump_state(
            self,
    ) -> FlowState:
        """Dump the current state of the flow.

        :return: The current state of the flow.
        """
        return FlowState(self._prev, self.scratchpad)

    def load_state(
            self,
            state: FlowState,
    ) -> None:
        """Load the state of the flow.

        :param state: The state to load.
        """
        self._curr = state.node
        self.scratchpad = state.scratchpad


class Flow(FlowABC):
    """Create a flow class for synchronous execution.
    """
    _INTERNAL_ATTRS: ClassVar[frozenset[str]] = frozenset({
        'scratchpad', 'observer', 'dialog', 'start', '_prev', '_curr', '_exception',
    })

    def __init__(
            self,
            start: Node,
            scratchpad: Scratchpad | None = None,
            observer: Observer | None = None,
            dialog: Dialog | None = None,
            **kwargs,
    ) -> None:
        """Initialize a flow object.

        :param start: The starting node of the flow.
        :param scratchpad: The scratchpad object to use. If None, a new in-memory instance is created.
        :param observer: The observer to use. If None, a new ObserverNoop instance is created.
        :param dialog: An optional Dialog instance to pass to nodes during execution.
        """
        self._exception: Exception | None = None
        super().__init__(
            start=start,
            scratchpad=scratchpad or Scratchpad.instance(),
            observer=observer or Observer.instance(),
            dialog=dialog or Dialog.instance(),
            **kwargs
        )

    def __getattr__(
            self,
            name: str,
    ) -> Any:
        """Get a value from the scratchpad by attribute access.

        :param name: The key.
        :return: The value.
        """
        try:
            return self.scratchpad[name]
        except KeyError:
            raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")

    def __setattr__(
            self,
            name: str,
            value: Any,
    ) -> None:
        """Put a key-value pair into the scratchpad by attribute access.

        :param name: The key.
        :param value: The value.
        """
        if name in self._INTERNAL_ATTRS:
            object.__setattr__(self, name, value)
        else:
            self.scratchpad[name] = value

    def __setitem__(
            self,
            key: str,
            value: Any,
    ) -> None:
        """Put a key-value pair into the scratchpad.

        :param key: The key.
        :param value: The value.
        """
        self.scratchpad[key] = value

    def __getitem__(
            self,
            key: str,
    ) -> Any:
        """Get a value from the scratchpad.

        :param key: The key.
        :return: The value.
        """
        return self.scratchpad[key]

    def get(
            self,
            key: str,
            default: Any | None = None,
    ) -> Any:
        """Get a value from the scratchpad.

        :param key: The key.
        :param default: The default value if the key does not exist.
        """
        return self.scratchpad.get(key, default)

    @property
    def exception(
            self,
    ) -> Exception | None:
        """Return the exception that terminated the flow, or None if it completed successfully."""
        return self._exception

    def __call__(
            self,
            **kwargs,
    ) -> FlowABC:
        """Invoke the flow synchronously.

        :param kwargs: Additional key-value pairs to store in the scratchpad before execution.
        :return: The flow instance after execution.
        """
        self._exception = None
        self.observer("🚀 started", category="flow_start")
        try:
            self._put_kwargs(**kwargs)
            if self._curr is None:
                self._curr = self.start
            while self._curr:
                self._prev = self._curr
                self.observer(f"🔄 {self._curr.__class__.__name__} started", category="node_start")
                try:
                    self._curr = self._curr(self.scratchpad, self.observer, self.dialog)
                except Exception as e:
                    self._exception = e
                    self.observer(
                        f"❌ {self._curr.__class__.__name__} raised {type(e).__name__}: {str(e)}",
                        category="exception")
                    self.observer(traceback.format_exc(),
                        category="traceback")
                    # terminate the loop
                    self._curr = None
                finally:
                    self.observer(f"✓ {self._prev.__class__.__name__} ended", category="node_end")
        finally:
            self.observer("✅ completed", category="flow_end")
        return self

    async def acall(
            self,
            **kwargs,
    ) -> FlowABC:
        """Invoke the flow asynchronously.

        Supports both synchronous and asynchronous nodes. Nodes are invoked via
        their acall() method, which handles both sync and async exec() implementations.

        :param kwargs: Additional key-value pairs to store in the scratchpad before execution.
        :return: The flow instance after execution.
        """
        self._exception = None
        await self.observer.acall("🚀 started", category="flow_start")
        try:
            self._put_kwargs(**kwargs)
            if self._curr is None:
                self._curr = self.start
            while self._curr:
                self._prev = self._curr
                await self.observer.acall(f"🔄 {self._curr.__class__.__name__} started", category="node_start")
                try:
                    self._curr = await self._curr.acall(self.scratchpad, self.observer, self.dialog)
                except Exception as e:
                    self._exception = e
                    await self.observer.acall(
                        f"❌ {self._curr.__class__.__name__} raised {type(e).__name__}: {str(e)}",
                        category="exception")
                    await self.observer.acall(traceback.format_exc(),
                        category="traceback")
                    # terminate the loop
                    self._curr = None
                finally:
                    await self.observer.acall(f"✓ {self._prev.__class__.__name__} ended", category="node_end")
        finally:
            await self.observer.acall("✅ completed", category="flow_end")
        return self
