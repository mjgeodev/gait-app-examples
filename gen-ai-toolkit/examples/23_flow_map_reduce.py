"""Flow MapReduce example: parallel execution with PNode.

Demonstrates:
- Creating a PNode subclass with _prep, _exec, _post
- Parallel async execution of items
- Reducing results in the _post phase
- Running with flow.acall()
"""

import asyncio
from typing import Iterable

from gait import Dialog, Flow, Node, Observer, PNode, Scratchpad


class MapReduce(PNode):
    """Parallel map-reduce: square each number, then sum the results."""

    async def _prep(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> Iterable:
        """Prepare items to process in parallel."""
        count = await scratchpad.get_async("count", 0)
        return range(1, count + 1)

    async def _exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            item: int,
            dialog: Dialog | None = None,
    ) -> int:
        """Map: square each item."""
        await observer.acall(f"{item}^2 = {item ** 2}", category="map")
        return item ** 2

    async def _post(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            exec_resp: Iterable,
            dialog: Dialog | None = None,
    ) -> str:
        """Reduce: sum all squared values."""
        result = sum(exec_resp)
        await scratchpad.set_async("result", result)
        await observer.acall(f"Sum of squares = {result}", category="reduce")
        return Node.DEFAULT


async def main() -> None:
    # PNode is async-only — must use flow.acall(), not flow()
    flow = Flow(start=MapReduce())
    await flow.acall(count=10)
    print(f"\nSum of squares 1..10 = {flow.result}")
    # Verify: 1 + 4 + 9 + 16 + 25 + 36 + 49 + 64 + 81 + 100 = 385
    assert flow.result == sum(i ** 2 for i in range(1, 11))
    print("Verified!")


if __name__ == "__main__":
    asyncio.run(main())
