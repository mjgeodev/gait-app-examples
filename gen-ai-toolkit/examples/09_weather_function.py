"""
Weather Function Agent Example

This example demonstrates how to create an AI agent with custom function capabilities.
The agent can call a weather function to get temperature and precipitation information
for any location, helping users make decisions like whether they need an umbrella.

Key features:
- Custom function integration with AI agents
- Simulated weather data generation
- Interactive conversation flow
- Rich formatting for dialog display

Example Usage:
    python 09_weather_function.py

The example generates a random city, asks the agent if an umbrella is needed,
and displays both the agent's response and the complete conversation history.
"""

import random

from faker import Faker
from rich.pretty import pprint

from gait import Agent, MAO


def get_weather(location: str) -> dict:
    """Get the temperature in Fahrenheit and whether it's raining at a location.
    
    This function simulates a weather API by generating random weather data
    for any given location. In a real implementation, this would integrate
    with actual weather services like OpenWeatherMap, AccuWeather, or similar.

    :param location: The location to get the temperature for. Can be a place, 
                    city, state, zip code or a country.
    :type location: str
    :returns: Weather information including temperature, unit, and precipitation status
    :rtype: dict
    
    .. note::
        This is a simulation function that generates random weather data.
        Temperature ranges from -5°F to 40°F, and rain status is randomly determined.
    """
    return {
        "location": location,
        "temperature": int(random.uniform(-5, 40) * 10.0) / 10.0,
        "unit": "F",
        "raining": random.choice(["Yes", "No"]),
    }


if __name__ == "__main__":
    faker = Faker()
    
    # Create an agent with weather function capability
    # Using local Ollama model with low temperature for consistent responses
    agent = Agent(
        model="ollama_chat/ministral-3:latest",  # Local LLM via Ollama
        functions=[get_weather],              # Weather function available to agent
        temperature=0.1,                     # Low temperature for consistent responses
    )
    
    # Initialize Multi-Agent Orchestrator
    mao = MAO(agent)
    
    # Generate a random city for the weather query
    city = faker.city()
    
    # Ask the agent about umbrella necessity for the generated city
    # The agent will automatically call get_weather() to get current conditions
    query = f"Do I need an umbrella? I'm in {city}."
    
    # Process the conversation and get the agent's response
    for response in mao(query):
        if response.content:
            mao.terminate()              # End the conversation
            print(response.content)      # Display the agent's advice
    
    # Display the complete conversation history with rich formatting
    # This shows all messages, function calls, and responses
    print("\n" + "="*50)
    print("Complete Conversation Dialog:")
    print("="*50)
    for dialog_item in mao.dialog:
        pprint(dialog_item, expand_all=True)
