"""
Agency Example 2: Truck Toll Calculator with Entity Extraction

This example demonstrates:
1. An entity extraction agent that uses structured output (Pydantic response format)
2. A calculation agent that uses a tool function for reliable math
3. Agent handoff via SupervisorLLM routing
"""

import json
import logging

import litellm
from pydantic import BaseModel, Field

from gait import Agency, Agent, ObserverLoguru, SupervisorLLM

model = "azure/gpt-4.1-mini"


# Define Pydantic model for structured truck data extraction
class TruckInfo(BaseModel):
    """Structured information about a truck for toll calculation."""

    weight: float = Field(
        ...,
        description="Truck weight in tons",
        gt=0,
    )
    height: float = Field(
        ...,
        description="Truck height in meters",
        gt=0,
    )
    num_axles: int = Field(
        ...,
        description="Number of axles on the truck",
        ge=2,
        le=10,
    )


def calculate_toll(weight: float, height: float, num_axles: int) -> str:
    """Calculate the highway toll cost for a truck.

    :param weight: Truck weight in tons.
    :param height: Truck height in meters.
    :param num_axles: Number of axles on the truck.
    :return: Toll breakdown and total cost.
    """
    base_rate = 20.0
    weight_surcharge = weight * 5.0
    height_surcharge = max(0.0, height - 3.0) * 10.0
    axle_surcharge = max(0, num_axles - 2) * 8.0
    total = base_rate + weight_surcharge + height_surcharge + axle_surcharge
    return (
        f"Toll Breakdown:\n"
        f"  Base rate:          ${base_rate:.2f}\n"
        f"  Weight ({weight}t × $5):  ${weight_surcharge:.2f}\n"
        f"  Height ({height}m, ${height_surcharge:.2f} above 3m): ${height_surcharge:.2f}\n"
        f"  Axles ({num_axles}, ${axle_surcharge:.2f} beyond 2): ${axle_surcharge:.2f}\n"
        f"  Total:              ${total:.2f}"
    )


def main():
    litellm.enable_json_schema_validation = True
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(message)s',
        datefmt='%H:%M:%S',
    )

    # Agent 1: Entity Extraction Agent with structured output
    extraction_agent = Agent(
        model=model,
        name="truck_extractor",
        description=(
            "A data extraction agent that identifies and extracts truck specifications from user input. "
            "Specializes in extracting weight (in tons), height (in meters), and number of axles. "
            "Returns structured data in a standardized format. "
            "Use this agent when users provide truck information or describe vehicle specifications."
        ),
        instructions=(
            "Extract the truck's weight, height, and number of axles from the user's message. "
            "If any information is missing, ask the user to provide it. "
            "Once you have all three pieces of information, provide the structured data."
        ),
        response_format=TruckInfo,
        temperature=0.0,
    )

    # Agent 2: Toll Calculation Agent with a tool function
    calculator_agent = Agent(
        model=model,
        name="toll_calculator",
        description=(
            "A toll fee calculation agent that computes highway toll costs based on truck specifications. "
            "Use this agent after truck information has been extracted to compute toll costs."
        ),
        instructions=(
            "Use the calculate_toll tool with the truck's weight, height, and axle count "
            "from the conversation to compute the toll. Present the result clearly."
        ),
        functions=[calculate_toll],
    )

    # Create supervisor to route messages between extraction and calculation agents.
    supervisor = SupervisorLLM(
        model=model,
        agents=[extraction_agent, calculator_agent],
    )

    # Create agency with observer for logging
    agency = Agency(supervisor, observer=ObserverLoguru())

    print("=" * 70)
    print("Truck Toll Calculator - Multi-Agent System")
    print("=" * 70)

    # Example: Complete truck information provided
    print("\n[Example: Complete information provided]")
    print("User: I have a truck that weighs 25 tons, is 4.5 meters tall, and has 6 axles.")
    print("-" * 70)

    for response in agency(
            "I have a truck that weighs 25 tons, is 4.5 meters tall, and has 6 axles. What is the toll cost?"
    ):
        print(f"\n[Agent: {response.agent.name}]")

        # Parse structured output from extraction agent
        if response.agent == extraction_agent and response.content:
            try:
                truck_info = TruckInfo.model_validate_json(response.content)
                print(f"Extracted: weight={truck_info.weight}t, height={truck_info.height}m, axles={truck_info.num_axles}")
            except Exception:
                print(f"Response: {response.content}")

        elif response.content:
            print(f"Response: {response.content}")

        if response.agent == calculator_agent:
            agency.terminate()

    print("\n" + "=" * 70)
    print("Demo complete!")
    print("=" * 70)


if __name__ == '__main__':
    main()
