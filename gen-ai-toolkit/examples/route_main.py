"""
Multi-Agent Supervisor with Geocoding, Weather, and Routing

Demonstrates a supervisor agent that delegates tasks to three specialized
sub-agents (geocode, weather, route) using function-based handoffs.
Each sub-agent can transfer back to the supervisor or to a peer agent,
forming a flexible multi-agent workflow.

Usage:
    Set AZURE_API_DEPLOYMENT environment variable and run:
    python route_main.py
"""
from faker import Faker
from rich.pretty import pprint

from gait import Agent, MAO, ObserverLogging
from route_const import model
from route_geocode import GeocodeAgent
from route_route import RouteAgent
from route_weather import WeatherAgent

RULES = """
You are tasked to answer a user question.

Rules:
- ALWAYS use the right arguments for the tools. NEVER use variable names, ALWAYS use the values instead.
- NEVER re-do a tool call that you previously did with the exact same arguments.
- After completing your part, if the full question is NOT yet answered, transfer to the next appropriate agent. Do NOT respond with text — call a transfer function instead.
- Only respond with text (prefixed with 'Answer:') when ALL parts of the original question have been fully addressed.
""".strip()


def transfer_to_route_agent() -> Agent:
    """Get the route between two latitude and longitude locations."""
    return route_agent


def transfer_to_geocode_agent() -> Agent:
    """Get the latitude and longitude of a location."""
    return geocode_agent


def transfer_to_weather_agent() -> Agent:
    """Get the weather information for a location.
    The location can be a place, city, state, zip code or a country.
    """
    return weather_agent


def transfer_to_supervisor() -> Agent:
    """Transfer the conversation back to the supervisor for further assistance,
    or if the agent doesn't have enough information to proceed.
    """
    return supervisor


geocode_agent = GeocodeAgent()
route_agent = RouteAgent()
weather_agent = WeatherAgent()

for agent in [geocode_agent, route_agent, weather_agent]:
    agent.instructions = agent.instructions + "\n" + RULES

geocode_agent.functions.extend([transfer_to_supervisor, transfer_to_route_agent])
route_agent.functions.extend([transfer_to_supervisor, transfer_to_geocode_agent])
weather_agent.functions.extend([transfer_to_supervisor, transfer_to_route_agent, transfer_to_geocode_agent])

supervisor = Agent(
    name="Supervisor",
    model=model,
    instructions=RULES,
    functions=[
        transfer_to_route_agent,
        transfer_to_geocode_agent,
        transfer_to_weather_agent,
    ],
    temperature=0.0,
    top_p=1.0,
    parallel_tool_calls=False,
    tool_choice="required",
)

if __name__ == "__main__":
    faker = Faker()
    mao = MAO(supervisor, observer=ObserverLogging())
    city1 = faker.city()
    city2 = faker.city()
    prompt = f"What is the weather in {city1} and in {city2}? And what is the route between them?"
    print(f"Prompt: {prompt}")

    content = None
    for response in mao(prompt):
        if response.content:
            content = response.content

    if content:
        print(f"\n{content}")
    else:
        print("\nNo response received.")

    print("\nDialog:")
    for msg in mao.dialog:
        pprint(msg, expand_all=True)
