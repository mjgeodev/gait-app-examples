from __future__ import annotations

import asyncio

from .flow_base import Node, NodeNoop
from ..dialog import Dialog
from ..observer import Observer
from ..scratchpad import Scratchpad


class CNode(NodeNoop):
    """A node that coordinates parallel execution of multiple coroutines."""
    SUCCESS: str = "SUCCESS"
    FAILURE: str = "FAILURE"
    EXCEPTION: str = "EXCEPTION"
    RESULTS: str = "RESULTS"

    def __init__(
            self,
            *nodes: Node,
            **kwargs,
    ):
        """Initialize a node that runs concurrent tasks.

        :param nodes: The nodes to execute concurrently.
        """
        if not nodes:
            raise ValueError("At least one worker node is required")

        super().__init__(**kwargs)
        self.nodes = nodes

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        for node in self.nodes:
            await observer.acall(f"🔄 Node {node.__class__.__name__} started", category="node_start")
        # Create tasks with better task management
        tasks = [
            asyncio.create_task(node.aexec(scratchpad, observer, dialog),
                name=node.__class__.__name__
            )
            for node in self.nodes
        ]
        # Execute with exception handling
        results = await asyncio.gather(*tasks, return_exceptions=True)
        has_exception = False
        for node, result in zip(self.nodes, results):
            if isinstance(result, BaseException):
                has_exception = True
                await observer.acall(f"❌ Node {node.__class__.__name__} raised {type(result).__name__}: {str(result)}", category="node_exception")
            else:
                await observer.acall(f"✓ Node {node.__class__.__name__} ended", category="node_end")
        await scratchpad.set_async(CNode.RESULTS, results)

        # Determine flow path: exceptions take priority over non-default actions
        if has_exception:
            return CNode.EXCEPTION
        if all(r == Node.DEFAULT for r in results):
            return CNode.SUCCESS
        return CNode.FAILURE
