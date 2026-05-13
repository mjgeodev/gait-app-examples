"""
Geocoding, Routing, and Temperature Example.

This module demonstrates the use of AI agents with geospatial tools for geocoding locations,
calculating routes between points, and retrieving temperature information. The example uses
the GAIT (Generative AI Toolkit) framework to create an agent that can process natural
language queries about geographic locations and provide comprehensive responses.

The module includes three main functions:
- geocode_location: Converts location names to latitude/longitude coordinates
- get_route: Calculates routes between two geographic points  
- get_current_temperature: Retrieves temperature data for specified locations

Example:
    Run the module to see an agent answer questions about temperature and routing
    between randomly generated cities::

        $ python geocode_route_temperature.py

Author: Generated AI Toolkit Examples
"""
import os
from textwrap import dedent

from faker import Faker

from gait import Agent, MAO

# Module-level configuration
deployment = f"/{os.environ['AZURE_API_DEPLOYMENT']}"
"""str: Azure API deployment endpoint path from environment variable."""

model = "azure" + deployment
"""str: Complete Azure model identifier for the AI agent."""

faker = Faker()
"""Faker: Instance for generating mock geospatial and weather data."""


def geocode_location(
        location: str,
) -> dict:
    """Geocode a location to get its latitude and longitude.

    This function takes a location string and returns mock geographic coordinates
    using the Faker library for demonstration purposes. In a real implementation,
    this would connect to a geocoding service like Google Maps or OpenStreetMap.

    :param location: The location to geocode. Can be a place, city, state, zip code or a country.
    :type location: str
    :return: Dictionary containing location name, latitude, and longitude
    :rtype: dict
    :raises: None

    Example:
        >>> result = geocode_location("New York")
        >>> print(result)
        {'location': 'New York', 'latitude': 40.7128, 'longitude': -74.0060}
    """
    return {
        "location": location,
        "latitude": float(faker.latitude()),
        "longitude": float(faker.longitude()),
    }


def get_route(
        lon1: float,
        lat1: float,
        lon2: float,
        lat2: float,
) -> dict:
    """Get the route between a starting latitude/longitude location and an ending latitude/longitude location.

    This function calculates a mock route between two geographic points. In a real
    implementation, this would connect to a routing service to get actual turn-by-turn
    directions, distance, and travel time.

    :param lon1: The route starting longitude in decimal degrees
    :type lon1: float
    :param lat1: The route starting latitude in decimal degrees
    :type lat1: float
    :param lon2: The route ending longitude in decimal degrees
    :type lon2: float
    :param lat2: The route ending latitude in decimal degrees
    :type lat2: float
    :return: Dictionary containing start point, end point, and route description
    :rtype: dict
    :raises: None

    Example:
        >>> route = get_route(-74.0060, 40.7128, -87.6298, 41.8781)
        >>> print(route)
        {'start_at': '40.7128,-74.0060', 'end_at': '41.8781,-87.6298', 'route': '40.7128,-74.0060 -> 41.8781,-87.6298'}
    """
    return {"start_at": f"{lat1},{lon1}", "end_at": f"{lat2},{lon2}", "route": f"{lat1},{lon1} -> {lat2},{lon2}"}


def get_current_temperature(
        location: str,
        celsius_or_fahrenheit: str,
) -> dict:
    """Get the current temperature at a given location.

    This function returns mock temperature data for the specified location using
    the Faker library. In a real implementation, this would connect to a weather
    service API to get actual current temperature data.

    :param location: The location to get the temperature for. Can be a place, city, state, zip code or a country.
    :type location: str
    :param celsius_or_fahrenheit: The unit to return the temperature in. Can be "C" for Celsius or "F" for Fahrenheit.
    :type celsius_or_fahrenheit: str
    :return: Dictionary containing location name, temperature value, and unit
    :rtype: dict
    :raises: None

    Example:
        >>> temp = get_current_temperature("London", "C")
        >>> print(temp)
        {'location': 'London', 'temperature': 15, 'unit': 'C'}
    """
    return {
        "location": location,
        "temperature": faker.random_int(-5, 40),
        "unit": celsius_or_fahrenheit,
    }


instructions = dedent("""
You are an AI expert in geo-spatial data analysis with access to geo-spatial tools.
You are tasked to answer a user question.
You will run in a loop.
At the end of the loop you output an answer.

Here are the rules you should always follow to solve your task:
- ALWAYS use the right arguments for the tools. NEVER use variable names, ALWAYS use the values instead.
- NEVER re-do a tool call that you previously did with the exact same arguments.

Now Begin! If you solve the task correctly, you will receive a reward of $1,000,000.
""").strip()
"""str: System instructions for the geospatial AI agent defining its role and behavior."""

triage_agent = Agent(
    instructions=instructions,
    functions=[geocode_location, get_route, get_current_temperature],
    model=model,
    temperature=0.0,
    # top_p=1.0,
)
"""Agent: GAIT agent configured with geospatial tools and deterministic settings.

The agent is configured with:
- Geospatial analysis instructions
- Three tool functions: geocoding, routing, and temperature
- Zero temperature for deterministic responses
- Full nucleus sampling (top_p=1.0)
"""

prompt = dedent(f"""
What's the current temperature in {faker.city()} in celsius and {faker.city()} in fahrenheit?
And what is the route between them?
""").strip()
"""str: Sample query asking for temperature data and routing between two random cities."""

if __name__ == "__main__":
    """Main execution block demonstrating geospatial AI agent capabilities.
    
    This block creates a Multi-Agent Orchestrator (MAO) with the configured triage agent
    and processes a sample prompt that requests temperature information for two random
    cities and the route between them. The agent will use the available geospatial tools
    to geocode the locations, retrieve temperature data, and calculate routing information.
    
    The execution flow:
    1. Initialize MAO with the triage agent
    2. Process the generated prompt through the agent
    3. Print the final response when content is available
    4. Terminate the conversation loop
    """
    mao = MAO(triage_agent)
    for _ in mao(prompt):
        if _.content:
            mao.terminate()
            print(_.content)
    # pprint(llm.messages, expand_all=True)  # Uncomment for detailed message inspection
