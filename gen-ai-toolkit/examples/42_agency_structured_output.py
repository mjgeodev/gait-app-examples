#!/usr/bin/env python
"""
Single-Agent Structured Output with MAO

Demonstrates extracting structured data from natural language using a
single agent with a Pydantic response_format. The agent parses truck
specifications into a TruckInfo model. Uses MAO for the agent loop.

Usage:
    python agency3.py
"""
import json
import logging

import litellm
from pydantic import BaseModel, Field

from gait import Agent, MAO


model = "azure/gpt-4.1-mini"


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


def main() -> None:
    litellm.enable_json_schema_validation = True
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(message)s',
        datefmt='%H:%M:%S',
    )

    extraction_agent = Agent(
        model=model,
        name="truck_extractor",
        description=(
            "A data extraction agent that identifies and extracts truck specifications from user input. "
            "Specializes in extracting weight (in tons), height (in meters), and number of axles."
        ),
        instructions=(
            "Extract the truck's weight, height, and number of axles from the user's message. "
            "If any information is missing, ask the user to provide it."
        ),
        response_format=TruckInfo,
        temperature=0.0,
    )

    mao = MAO(extraction_agent)
    for response in mao("I have a truck that weighs 25 tons, is 4.5 meters tall, and has 6 axles."):
        if response.content:
            truck_info = TruckInfo.model_validate_json(response.content)
            print(f"Extracted: weight={truck_info.weight}t, height={truck_info.height}m, axles={truck_info.num_axles}")
            mao.terminate()


if __name__ == "__main__":
    main()
