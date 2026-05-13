"""
Agent Handoff Example

This example demonstrates how to implement agent handoff functionality using the
GAIT toolkit. The system includes a dispatcher agent that analyzes the input
language and transfers the conversation to the appropriate language-specific agent.

The example showcases:
- Multi-agent orchestration (MAO) with observer pattern
- Language-based agent routing
- Function calling for agent transfers
- Azure OpenAI model integration

Components:
- Starting Agent: Analyzes input language and decides which agent to transfer to
- Spanish Agent: Handles Spanish-language conversations
- English Agent: Handles English-language conversations

Usage:
    Set AZURE_API_DEPLOYMENT environment variable and run:
    python 02_agent_handoff.py
"""

import logging
import os

from gait import Agent, MAO, ObserverLogging

# Configure logging specifically for ObserverLogging to track agent interactions
# This allows us to see the handoff process and agent communications
observer_logger = logging.getLogger('ObserverLogging')
observer_logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
observer_logger.addHandler(handler)

# Configure Azure OpenAI model from environment variable
model = "azure/" + os.environ["AZURE_API_DEPLOYMENT"]

# Create specialized language agents
# Spanish agent - handles all Spanish-language conversations
agent_es = Agent(
    name="Spanish Agent",
    instructions="You only speak Spanish.",
    model=model,
    temperature=0.7,  # Higher temperature for more natural conversation
)

# English agent - handles all English-language conversations
agent_en = Agent(
    name="English Agent",
    instructions="You only speak English.",
    model=model,
    temperature=0.7,  # Higher temperature for more natural conversation
)


def transfer_to_spanish_agent() -> Agent:
    """Transfer Spanish-speaking users to the Spanish agent.
    
    This function is called by the dispatcher when Spanish input is detected.
    
    :return: The Spanish language agent
    :rtype: Agent
    """
    return agent_es


def transfer_to_english_agent() -> Agent:
    """Transfer English-speaking users to the English agent.
    
    This function is called by the dispatcher when English input is detected.
    
    :return: The English language agent
    :rtype: Agent
    """
    return agent_en  # Fixed: was incorrectly returning agent_es


# Create the dispatcher agent that routes based on language
# This agent analyzes input and decides which specialized agent to transfer to
agent = Agent(
    name="Starting Agent",
    instructions="You are tasked to decide what agent to handoff the dialog based on the input language.",
    model=model,
    functions=[transfer_to_spanish_agent, transfer_to_english_agent],
    temperature=0.0,  # Low temperature for consistent routing decisions
)

if __name__ == "__main__":
    # Create MAO (Multi-Agent Orchestrator) with the dispatcher agent and observer
    # The observer logs all agent interactions for debugging and monitoring
    mao = MAO(agent, observer=ObserverLogging())

    # Test with Spanish input to demonstrate language detection and handoff
    test_input = "Hola. ¿Como estás?"  # "Hello. How are you?" in Spanish

    # Process the input through the agent system
    content = None
    for response in mao(test_input):
        if response.content:
            # Terminate the conversation once we get a response
            mao.terminate()
            content = response.content
            break

    # Display the final response from the appropriate language agent
    if content:
        print(f"Response: {content}")
    else:
        print("No response received")
