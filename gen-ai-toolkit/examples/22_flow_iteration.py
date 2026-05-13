"""Flow iteration example: self-referencing node for loops.

Demonstrates:
- Linking a node to itself to create a loop
- Using scratchpad for loop state (counter, limit)
- Bootstrapping scratchpad values via flow(key=value)
"""

from enum import StrEnum

from gait import Dialog, Flow, Node, Observer, Scratchpad


class Actions(StrEnum):
    NEXT = "next"


class IteratorNode(Node):
    """A node that loops until a condition is met."""

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        scratchpad.n += 1
        scratchpad.total += scratchpad.n
        observer(f"n={scratchpad.n}, running total={scratchpad.total}", category="iteration")
        return Actions.NEXT if scratchpad.n < scratchpad.limit else Node.DEFAULT


def main() -> None:
    # Create node and link to itself for looping
    start = IteratorNode()
    start - Actions.NEXT >> start

    # Run flow: sum 1..10
    flow = Flow(start)
    flow(n=0, total=0, limit=10)
    print(f"\nSum of 1..10 = {flow.total}")

    # Run flow: sum 1..100
    flow = Flow(start)
    flow(n=0, total=0, limit=100)
    print(f"Sum of 1..100 = {flow.total}")


if __name__ == "__main__":
    main()
