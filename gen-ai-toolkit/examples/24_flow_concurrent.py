"""Flow CNode example: concurrent execution of independent worker nodes.

Demonstrates:
- CNode coordinating parallel execution of multiple worker nodes
- Routing based on SUCCESS / FAILURE / EXCEPTION results
- Inspecting CNode.RESULTS in the scratchpad
- Error handling with CNode
"""

import asyncio

from gait import CNode, Dialog, Flow, Node, NodeNoop, Observer, Scratchpad


# NodeNoop provides a default exec() so we only need to implement aexec().
class Worker(NodeNoop):
    """A worker node that simulates async work."""

    def __init__(self, name: str, duration: float, fail: bool = False) -> None:
        super().__init__()
        self._name = name
        self._duration = duration
        self._fail = fail

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        if self._fail:
            raise RuntimeError(f"{self._name} encountered an error!")
        await asyncio.sleep(self._duration)
        await scratchpad.set_async(self._name, f"completed in {self._duration}s")
        await observer.acall(f"{self._name} done ({self._duration}s)", category="worker")
        return Node.DEFAULT


class OnSuccess(NodeNoop):
    """Terminal node for successful execution."""

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        await observer.acall("All workers completed successfully!", category="success")
        return Node.DEFAULT


class OnFailure(NodeNoop):
    """Terminal node for failed execution."""

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        results = await scratchpad.get_async(CNode.RESULTS, [])
        for i, result in enumerate(results):
            if isinstance(result, BaseException):
                await observer.acall(f"Worker {i} failed: {result}", category="failure")
        return Node.DEFAULT


async def run_cnode_flow(workers: list[NodeNoop], label: str) -> None:
    print(f"\n{'=' * 60}")
    print(f"  {label}")
    print(f"{'=' * 60}")

    cnode = CNode(*workers)
    success = OnSuccess()
    failure = OnFailure()

    cnode - CNode.SUCCESS >> success
    cnode - CNode.FAILURE >> failure
    cnode - CNode.EXCEPTION >> failure

    flow = Flow(start=cnode)
    await flow.acall()

    # CNode handles exceptions internally via gather(return_exceptions=True),
    # so flow.exception is None. Inspect scratchpad[CNode.RESULTS] instead.
    results = flow.get(CNode.RESULTS, [])
    exceptions = [r for r in results if isinstance(r, BaseException)]
    if exceptions:
        print(f"Worker exceptions: {exceptions}")


class FailingNode(NodeNoop):
    """A node that raises directly (outside CNode) to demonstrate flow.exception."""

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        raise ValueError("Something went wrong in the node!")


async def main() -> None:
    # Scenario 1: All workers succeed
    await run_cnode_flow(
        workers=[Worker("fetch", 0.1), Worker("parse", 0.2), Worker("store", 0.1)],
        label="All workers succeed",
    )

    # Scenario 2: One worker raises an exception (handled by CNode)
    await run_cnode_flow(
        workers=[Worker("fetch", 0.1), Worker("validate", 0.1, fail=True), Worker("store", 0.1)],
        label="One worker fails with exception",
    )

    # Scenario 3: A node outside CNode raises — flow.exception is populated
    print(f"\n{'=' * 60}")
    print(f"  Node raises outside CNode (flow.exception)")
    print(f"{'=' * 60}")
    flow = Flow(start=FailingNode())
    await flow.acall()
    if flow.exception:
        print(f"flow.exception = {flow.exception!r}")


if __name__ == "__main__":
    asyncio.run(main())
