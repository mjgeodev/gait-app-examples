"""Async Flow example: nodes with async execution and conditional routing.

Demonstrates:
- Creating async Node subclasses with aexec() using NodeNoop
- Keeping node state on the scratchpad (nodes are stateless, app-scoped)
- Conditional routing based on async node results
- Running a flow with flow.acall()
"""

import asyncio

from gait import Dialog, Flow, Node, NodeNoop, Observer, Scratchpad


class Router(NodeNoop):
    """Route to different handlers based on a counter stored in the scratchpad."""

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        counter = await scratchpad.get_async("counter", 0) + 1
        await scratchpad.set_async("counter", counter)
        await observer.acall(f"Iteration {counter}", category="router")
        return "odd" if (counter & 1) == 1 else "even"


class OddHandler(NodeNoop):
    """Handle odd iterations."""

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        counter = await scratchpad.get_async("counter", 0)
        await scratchpad.set_async("last_result", f"odd-{counter}")
        await observer.acall(f"Handled odd iteration {counter}", category="odd")
        return Node.DEFAULT


class EvenHandler(NodeNoop):
    """Handle even iterations."""

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        counter = await scratchpad.get_async("counter", 0)
        await scratchpad.set_async("last_result", f"even-{counter}")
        await observer.acall(f"Handled even iteration {counter}", category="even")
        return Node.DEFAULT


async def main() -> None:
    router = Router()
    odd = OddHandler()
    even = EvenHandler()

    router - "odd" >> odd
    router - "even" >> even

    # Run 4 times to see alternating routing.
    # The scratchpad carries state between calls — nodes stay stateless.
    flow = Flow(start=router)
    for _ in range(4):
        await flow.acall()
        print(f"Result: {flow.last_result}")
        print("---")


if __name__ == "__main__":
    asyncio.run(main())
