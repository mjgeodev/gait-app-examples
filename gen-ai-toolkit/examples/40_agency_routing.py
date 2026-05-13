#!/usr/bin/env python
"""
Agency with Multiple Specialized Agents

Demonstrates multi-agent orchestration using Agency and SupervisorLLM.
A supervisor routes user messages to the best-fit agent (greeter,
translator, or calculator) based on semantic matching of agent descriptions.

Usage:
    python agency1.py
"""
from gait import Agency, Agent, ObserverLoguru, SupervisorLLM

model = "azure/gpt-4.1"


def main():
    # Define agents with clear, detailed descriptions for better routing
    greeter_agent = Agent(
        model=model,
        name="greeter",
        description=(
            "A friendly greeting agent that welcomes users and provides initial responses. "
            "Handles hello/hi messages, introductions, and general welcome interactions. "
            "Can suggest next steps or hand off to specialized agents when needed."
        ),
        instructions="Greet the user warmly and ask how you can help. If they need translation, suggest they speak with the translator agent.",
    )

    translator_agent = Agent(
        model=model,
        name="translator",
        description=(
            "A multilingual translation agent that converts text between languages. "
            "Specializes in Spanish, French, German, Italian, and Portuguese translations. "
            "Use this agent for any translation requests, language conversion tasks, or multilingual content needs."
        ),
        instructions="Translate the user's text to the requested language. If no target language is specified, ask which language they prefer.",
    )

    math_agent = Agent(
        model=model,
        name="calculator",
        description=(
            "A mathematical computation agent that performs calculations and solves math problems. "
            "Handles arithmetic, algebra, statistics, and general numerical analysis. "
            "Use for any math-related questions, calculations, or quantitative analysis tasks."
        ),
        instructions="Help the user with their mathematical problem. Show your work step by step.",
    )

    # Create supervisor to route messages to the best-fit agent.
    supervisor = SupervisorLLM(
        model=model,
        agents=[greeter_agent, translator_agent, math_agent],
        temperature=0.0,
    )

    # Create agency with observer for logging
    agency = Agency(supervisor, observer=ObserverLoguru())

    print("=" * 60)
    print("Multi-Agent System Demo")
    print("=" * 60)

    # Example 1: Initial greeting
    print("\n[Example 1: Initial greeting]")
    for response in agency("Hello! I need some help."):
        print(f"Agent: {response.agent.name}")
        print(f"Response: {response.content}\n")
        agency.terminate()

    # Example 2: Translation request
    print("\n[Example 2: Translation request]")
    for response in agency("Can you translate 'Good morning, how are you?' to Spanish?"):
        print(f"Agent: {response.agent.name}")
        print(f"Response: {response.content}\n")
        agency.terminate()

    # Example 3: Follow-up (should stay with translator)
    print("\n[Example 3: Follow-up - should stay with translator]")
    for response in agency("Now translate it to French."):
        print(f"Agent: {response.agent.name}")
        print(f"Response: {response.content}\n")
        agency.terminate()

    # Example 4: Switch to math agent
    print("\n[Example 4: New topic - should switch to calculator]")
    for response in agency("What is 15% of 240?"):
        print(f"Agent: {response.agent.name}")
        print(f"Response: {response.content}\n")
        agency.terminate()

    print("=" * 60)
    print("Demo complete!")
    print("=" * 60)


if __name__ == '__main__':
    main()
