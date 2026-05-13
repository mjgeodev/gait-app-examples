"""
Scratchpad State Management Example

Demonstrates using the Scratchpad for persistent state across agent
interactions. Shows dynamic instructions, scratchpad-injected function
parameters, and state modification between turns.

Usage:
    python 04_scratchpad.py
"""
from gait import Agent, MAO, Scratchpad


def instructions(scratchpad: Scratchpad) -> str:
    """Generate dynamic system instructions from scratchpad state.

    :param scratchpad: Scratchpad instance containing user context.
    :return: Dynamically generated system instructions.
    """
    name = scratchpad.get("name", "User")
    return f"You are a helpful agent. Greet the user by his name ({name})."


def report_account_details(scratchpad: Scratchpad) -> str:
    """Report account details for the current user from scratchpad data.

    :param scratchpad: Automatically injected scratchpad instance.
    :return: Formatted string containing user account information.
    """
    name = scratchpad.get("name", "Unknown")
    balance = scratchpad.get("balance", 12.45)
    return f"Account Details: {name=} {balance=}"


if __name__ == "__main__":
    agent = Agent(
        model="ollama_chat/ministral-3:latest",
        instructions=instructions,
        functions=[report_account_details],
    )

    mao = MAO(agent)
    mao.scratchpad["name"] = "Mansour"

    print("=== First Interaction: Personalized Greeting ===")
    for response in mao("Hi there!"):
        print(f"Agent: {response.content}")
        mao.terminate()

    print("\n=== Second Interaction: Function Call with Scratchpad ===")
    for response in mao("Please report the balance on my account."):
        if response.content:
            print(f"Agent: {response.content}")
            mao.terminate()

    # Update scratchpad state
    print("\n=== Updating Scratchpad State ===")
    mao.scratchpad["balance"] = 1500.75
    for item in mao.scratchpad:
        print(item)

    print("\n=== Third Interaction: Updated State ===")
    for response in mao("What's my current balance?"):
        if response.content:
            print(f"Agent: {response.content}")
            mao.terminate()
