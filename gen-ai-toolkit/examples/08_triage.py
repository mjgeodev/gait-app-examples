"""
Multi-Agent Triage System Example

This example demonstrates a multi-agent system that routes customer inquiries 
to appropriate specialized agents. The system consists of three agents:

1. Triage Agent: Routes inquiries to the appropriate specialized agent
2. Sales Agent: Handles sales-related inquiries
3. Refunds Agent: Processes refund requests and can issue refunds

The agents can transfer conversations between each other based on the nature
of the customer inquiry, creating a flexible customer service workflow.

Example Usage:
    python 08_triage.py

The example processes a refund request and demonstrates how the triage system
routes the inquiry to the appropriate agent and executes the necessary actions.
"""

import logging
import os

from gait import Agent, MAO, ObserverLogging

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)

# Configure the Azure OpenAI model for all agents
model = "azure/" + os.environ["AZURE_API_DEPLOYMENT"]

# Common parameters for all agents to ensure consistent behavior
params = {
    "temperature": 0.0,  # Deterministic responses for consistent routing
    "top_p": 0.9,  # Allow some creativity while maintaining focus
}


# Transfer Functions
# These functions enable agents to hand off conversations to other specialized agents

def transfer_to_triage() -> Agent:
    """Transfer the conversation back to the triage agent.
    
    Used by specialized agents when they need to route the conversation
    to a different agent or when their task is complete.
    
    :returns: The triage agent instance
    :rtype: Agent
    """
    return triage_agent


def transfer_to_sales() -> Agent:
    """Transfer the conversation to the sales agent.
    
    Used by the triage agent when the customer inquiry is sales-related,
    such as product questions, pricing, or purchase assistance.
    
    :returns: The sales agent instance
    :rtype: Agent
    """
    return sales_agent


def transfer_to_refunds() -> Agent:
    """Transfer the conversation to the refunds agent.
    
    Used by the triage agent when the customer inquiry involves refunds,
    returns, or order cancellations.
    
    :returns: The refunds agent instance
    :rtype: Agent
    """
    return refunds_agent


# Business Logic Functions
# These functions perform actual business operations

def issue_refund(
        order_number: str,
) -> str:
    """Issue a refund for a customer order.
    
    This function simulates the refund process. In a real implementation,
    this would integrate with payment processors, order management systems,
    and customer databases.
    
    :param order_number: The order number to process a refund for
    :type order_number: str
    :returns: Confirmation message with refund details and timeline
    :rtype: str
    """
    return f"Refund issued for {order_number}. Please allow 3-5 business days for the refund to appear in your account."


# Agent Definitions
# Each agent has specific capabilities and can transfer to other agents as needed

sales_agent = Agent(
    name="Sales Agent",
    model=model,
    instructions="You are a sales agent. You can help with sales inquiries.",
    functions=[transfer_to_triage],
    **params,
)

refunds_agent = Agent(
    name="Refunds Agent",
    model=model,
    instructions="You are a refunds agent. You can help with refunds.",
    functions=[issue_refund, transfer_to_triage],
    **params,
)

triage_agent = Agent(
    name="Triage Agent",
    model=model,
    instructions="You are a triage agent. You can help with triaging inquiries.",
    functions=[transfer_to_sales, transfer_to_refunds],
    tool_choice="required",
    **params,
)

if __name__ == "__main__":
    mao = MAO(triage_agent, observer=ObserverLogging())

    # Process a customer refund request
    # The system will automatically route this through the appropriate agents
    customer_inquiry = "I would like a refund for order 12-34."

    # Execute the conversation and handle the response
    content = None
    for response in mao(customer_inquiry):
        if content := response.content:
            mao.terminate()  # End the conversation

    if content:
        logging.info(content)
