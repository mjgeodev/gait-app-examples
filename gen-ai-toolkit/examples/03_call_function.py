"""
Function Calling Example

Demonstrates an agent that calls a custom function to get temperature
data for a location. Shows function registration, tool calling, and
dialog inspection.

Dependencies:
    pip install faker

Usage:
    python 03_call_function.py
"""
import random

from faker import Faker
from rich.pretty import pprint

from gait import Agent, MAO, ObserverLoguru


def get_temperature_at_location(location: str) -> dict:
    """Get temperature in Fahrenheit at a location.

    A location can be a landmark, city, state, zipcode, country or a region.

    :param location: The location where to get the temperature.
    :return: Dictionary containing location, temperature, and unit.
    """
    temp = int(random.uniform(-5, 40) * 10.0) / 10.0
    return {
        "location": location,
        "temperature": temp,
        "unit": "F",
    }


if __name__ == "__main__":
    fake = Faker()

    agent = Agent(
        model="azure/gpt-4.1",
        functions=[get_temperature_at_location],
        temperature=0.0,
    )

    mao = MAO(agent, observer=ObserverLoguru())

    city = fake.city()
    query = f"Get the temperature in Celsius at {city}."
    print(f"Query: {query}")
    print("=" * 60)

    content = None
    for response in mao(query, iterations=5):
        if content := response.content:
            mao.terminate()

    if content:
        print(f"Response: {content}")
    else:
        print("No response received")

    # Inspect complete dialog history
    print("\nDialog History:")
    print("=" * 60)
    for message in mao.dialog:
        pprint(message, expand_all=True)
        print("-" * 40)
