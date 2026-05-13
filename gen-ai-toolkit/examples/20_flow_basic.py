"""Basic Flow example: linear node chain with conditional routing.

Demonstrates:
- Creating custom Node subclasses with exec()
- Chaining nodes with >> (sequential) and - "action" >> (conditional)
- Running a sync Flow
- Accessing scratchpad state after execution
- Visualizing the flow with flow_to_mermaid
"""

from gait import Dialog, Flow, Node, Observer, Scratchpad, flow_to_mermaid


class Classify(Node):
    """Classify input text as 'greeting' or 'question'."""

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        text = scratchpad.get("text", "").lower()
        observer(f"Classifying: {text}", category="classify")
        if any(w in text for w in ("hello", "hi", "hey")):
            scratchpad.classification = "greeting"
            return "greeting"
        scratchpad.classification = "question"
        return "question"


class HandleGreeting(Node):
    """Handle greeting inputs."""

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        scratchpad.response = "Hello! Nice to meet you."
        observer(scratchpad.response, category="response")
        return Node.DEFAULT


class HandleQuestion(Node):
    """Handle question inputs."""

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        scratchpad.response = f"That's a great question about: {scratchpad.text}"
        observer(scratchpad.response, category="response")
        return Node.DEFAULT


def main() -> None:
    # Create nodes
    classify = Classify()
    greeting = HandleGreeting()
    question = HandleQuestion()

    # Wire conditional routing
    classify - "greeting" >> greeting
    classify - "question" >> question

    # Visualize the flow (display=False for non-notebook contexts)
    print(flow_to_mermaid(classify, display=False))

    # Run with a greeting
    flow = Flow(classify)
    flow(text="Hello there!")
    print(f"\nResult: {flow.response}")
    print(f"Classification: {flow.classification}")

    # Run with a question
    flow = Flow(classify)
    flow(text="What is the weather today?")
    print(f"\nResult: {flow.response}")
    print(f"Classification: {flow.classification}")


if __name__ == "__main__":
    main()
