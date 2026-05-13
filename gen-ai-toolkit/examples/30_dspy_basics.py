# -*- coding: utf-8 -*-
"""DSPy basics: ChainOfThought reasoning and ReAct with tools.

Demonstrates DSPy fundamentals using a local Ollama model:
- ChainOfThought for step-by-step reasoning
- ReAct agent with custom tool integration
- History inspection via dspy.inspect_history

Requires:
    pip install dspy
    ollama pull llama3.1:8b
"""

import dspy


def calculate_percentage(value: float, percentage: float) -> float:
    """Calculate what percentage of a value is.

    :param value: The base value.
    :param percentage: The percentage to calculate (e.g. 40 for 40%).
    :return: The calculated percentage value.
    """
    return value * percentage / 100.0


def subtract(a: float, b: float) -> float:
    """Subtract b from a.

    :param a: The number to subtract from.
    :param b: The number to subtract.
    :return: The result of a minus b.
    """
    return a - b


def main():
    # Configure the language model (Ollama local)
    lm = dspy.LM(
        "ollama_chat/llama3.1:8b",
        api_base="http://localhost:11434",
        api_key="ollama",
        temperature=0.0,
        max_tokens=1024,
    )
    dspy.configure(lm=lm)

    # --- ChainOfThought: step-by-step reasoning ---
    print("=== ChainOfThought ===")
    math = dspy.ChainOfThought("question -> answer: float")
    result = math(question="12 - 8 + 9")
    print(f"Question: 12 - 8 + 9")
    print(f"Reasoning: {result.reasoning}")
    print(f"Answer: {result.answer}")

    # --- ReAct: agent with tools ---
    print("\n=== ReAct with Tools ===")
    react = dspy.ReAct(
        "question -> answer: float",
        tools=[calculate_percentage, subtract],
    )
    result = react(
        question="If I have 15 apples and give away 40%, how many are left?"
    )
    print(f"Question: If I have 15 apples and give away 40%, how many are left?")
    print(f"Answer: {result.answer}")

    # --- Inspect history ---
    print("\n=== Last 3 LM Interactions ===")
    dspy.inspect_history(n=3)


if __name__ == "__main__":
    main()
