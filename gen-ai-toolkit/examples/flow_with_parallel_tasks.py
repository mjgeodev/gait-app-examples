"""
Asynchronous flow example where a CNode coordinates parallel execution of multiple worker nodes,
routing to a terminal node on success or an error handler on failure.
"""

import asyncio

from gait import CNode, Flow, Node, NodeNoop, Scratchpad, Observer, Dialog


class WorkerNode(NodeNoop):
    """A worker node that performs some async work with timeout protection."""

    def __init__(self, name: str, work_duration: float, timeout: float = 10.0):
        """
        :param name: The name of the node.
        :param work_duration: The duration of the work in seconds.
        :param timeout: Maximum time allowed for work execution.
        """
        super().__init__()
        self.name = name
        self.work_duration = work_duration
        self.timeout = timeout

    async def aexec(
        self,
        scratchpad: Scratchpad,
        observer: Observer,
        dialog: Dialog | None = None,
    ) -> str:
        print(f"{self.name} starting work...")
        try:
            await asyncio.wait_for(asyncio.sleep(self.work_duration), timeout=self.timeout)
            result = f"{self.name} completed work in {self.work_duration:.2f}s"
            print(result)
            await scratchpad.set_async(f"result_{self.name.lower()}", {"status": "success", "result": result})
            return Node.DEFAULT
        except asyncio.TimeoutError:
            error_msg = f"{self.name} timed out after {self.timeout}s"
            print(f"  {error_msg}")
            await scratchpad.set_async(f"result_{self.name.lower()}", {"status": "timeout", "error": error_msg})
            return "error"
        except Exception as e:
            error_msg = f"{self.name} failed: {e}"
            print(f"  {error_msg}")
            await scratchpad.set_async(f"result_{self.name.lower()}", {"status": "error", "error": error_msg})
            return "error"


class TerminalNode(NodeNoop):
    """Terminal node that summarizes execution results."""

    async def aexec(
        self,
        scratchpad: Scratchpad,
        observer: Observer,
        dialog: Dialog | None = None,
    ) -> str:
        print("TerminalNode: Processing final results...")
        results = {k: v for k, v in scratchpad.items() if k.startswith("result_") and isinstance(v, dict)}
        successful = [v for v in results.values() if v.get("status") == "success"]
        failed = [v for v in results.values() if v.get("status") != "success"]

        print(f"\n  Successful: {len(successful)}")
        print(f"  Failed: {len(failed)}")
        for r in successful:
            print(f"    {r.get('result')}")
        for r in failed:
            print(f"    {r.get('error')}")

        total = len(results)
        rate = (len(successful) / total * 100) if total > 0 else 0
        print(f"\n  Success Rate: {rate:.0f}% ({len(successful)}/{total})")
        return Node.DEFAULT


class ErrorHandlerNode(NodeNoop):
    """Node to handle errors and provide recovery information."""

    async def aexec(
        self,
        scratchpad: Scratchpad,
        observer: Observer,
        dialog: Dialog | None = None,
    ) -> str:
        print("\n  ERROR RECOVERY MODE")
        results = {k: v for k, v in scratchpad.items() if k.startswith("result_") and isinstance(v, dict)}
        failed = sum(1 for v in results.values() if v.get("status") == "error")
        timed_out = sum(1 for v in results.values() if v.get("status") == "timeout")
        print(f"  Failed tasks: {failed}, Timeouts: {timed_out}")
        return Node.DEFAULT


async def main():
    print("=== Asynchronous Flow with Parallel Tasks (CNode) ===\n")

    # Create worker nodes with different work durations and timeouts
    worker1 = WorkerNode("FastWorker", 0.8, timeout=5.0)
    worker2 = WorkerNode("NormalWorker", 1.5, timeout=8.0)
    worker3 = WorkerNode("SlowWorker", 2.0, timeout=10.0)

    # CNode coordinates parallel execution and routes based on results
    coordinator = CNode(worker1, worker2, worker3)
    terminal_node = TerminalNode()
    error_handler = ErrorHandlerNode()

    # Set up flow routing
    coordinator - CNode.SUCCESS >> terminal_node
    coordinator - CNode.FAILURE >> error_handler
    coordinator - CNode.EXCEPTION >> error_handler
    error_handler >> terminal_node

    # Create and run the flow
    flow = Flow(start=coordinator)
    print("Starting flow execution...\n")
    await flow.acall()

    print(f"\nFlow execution completed!")
    if CNode.RESULTS in flow:
        print(f"CNode results: {flow[CNode.RESULTS]}")


if __name__ == "__main__":
    asyncio.run(main())
