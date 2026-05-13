#!/usr/bin/env python
"""
Bare Minimum Agent with Ollama

Same as 01_bare_minimum.py but uses a local Ollama model instead of
a cloud-hosted LLM. Make sure you have pulled the model first:

    ollama pull ministral-3:latest

You can swap the model for any Ollama-supported model from https://ollama.com/search.

Usage:
    python 01_bare_minimum_ollama.py
"""
from gait import Agent

if __name__ == "__main__":
    # Create a new agent.
    # Here we are assuming that you have executed: ollama pull ministral-3:latest
    # You can use any ollama model from https://ollama.com/search
    agent = Agent(model="ollama_chat/ministral-3:latest")

    # Ask the agent a question and get a response.
    response = agent(
        "Please explain in one VERY short sentence 'What is the number 42?'"
    )

    # Print the response.
    print(response.content)
