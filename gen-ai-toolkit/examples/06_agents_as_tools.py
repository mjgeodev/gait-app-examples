"""
Agents as Tools Example

Demonstrates an advanced pattern where agent factory functions are
registered as tools on an orchestrator agent. The orchestrator delegates
translation tasks to specialized sub-agents created on demand.

Usage:
    python 06_agents_as_tools.py
"""

import os

from gait import Agent, MAO, ObserverLoguru

model = "azure/" + os.environ["AZURE_API_DEPLOYMENT"]


def translate_to_spanish(message: str) -> Agent:
    """Create a Spanish translation agent.

    :param message: The text message to be translated.
    :return: Specialized Spanish translation agent.
    """
    return Agent(
        model=model,
        name="spanish_agent",
        instructions="You are a Spanish translation expert. Translate the user's message to Spanish. Provide only the translation.",
    )


def translate_to_french(message: str) -> Agent:
    """Create a French translation agent.

    :param message: The text message to be translated.
    :return: Specialized French translation agent.
    """
    return Agent(
        model=model,
        name="french_agent",
        instructions="You are a French translation expert. Translate the user's message to French. Provide only the translation.",
    )


def translate_to_italian(message: str) -> Agent:
    """Create an Italian translation agent.

    :param message: The text message to be translated.
    :return: Specialized Italian translation agent.
    """
    return Agent(
        model=model,
        name="italian_agent",
        instructions="You are an Italian translation expert. Translate the user's message to Italian. Provide only the translation.",
    )


orchestrator_agent = Agent(
    name="orchestrator_agent",
    model=model,
    instructions=(
        "You are a translation orchestrator. Delegate translation tasks to "
        "the specialized tools. Never translate text yourself."
    ),
    functions=[translate_to_spanish, translate_to_french, translate_to_italian],
)

if __name__ == "__main__":
    print("Multi-Language Translation Service")
    print("=" * 50)
    print("Available languages: Spanish, French, Italian")
    print("=" * 50)

    mao = MAO(orchestrator_agent, observer=ObserverLoguru())

    msg = input("\nWhat would you like translated, and to which languages? ")
    if not msg.strip():
        print("Please provide a translation request.")
        exit(1)

    print("\nProcessing your translation request...")
    print("-" * 30)

    content = None
    for response in mao(msg):
        if content := response.content:
            mao.terminate()

    if content:
        print(f"\nTranslation Results:\n{content}")
    else:
        print("\nNo translation results received.")

    print(f"\nTotal messages: {len(list(mao.dialog))}")
