#!/usr/bin/env python
"""
Bare minimum example to demo the usage of an Agent.
"""
from gait import Agent

if __name__ == "__main__":
    # Create a new agent.
    agent = Agent(
        # If the parameter model is not defined, then we will use the value of the env var LLM_MODEL_NAME.
    )

    # Ask the agent a question and get a response.
    response = agent(
        "Please explain in one VERY short sentence 'What is the number 42?'"
    )

    # Print the response.
    print(response.content)
