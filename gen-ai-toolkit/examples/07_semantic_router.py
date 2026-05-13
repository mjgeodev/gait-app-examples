"""
Semantic Router Example

This example demonstrates how to use the SemanticRouter to classify user inputs
into different intent categories based on semantic similarity. The router uses
sentence embeddings to match input prompts to predefined routes with example
utterances.

The example sets up three different routes:
- Time queries: For asking about time in different locations
- FEL (Find Existing Locations) queries: For geospatial data filtering
- SQL queries: For database operations

Usage:
    python 07_semantic_router.py
"""

import logging

from gait import Route, SemanticRouter

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)

if __name__ == '__main__':
    # Define route for time-related queries
    # This route handles requests about current time in various locations
    time = Route(
        name="get_time",
        utterances=[
            "what is the time in new york city?",
            "what is the time in london?",
            "I live in Rome, what time is it?",
        ],
    )
    # Define route for FEL (Find Existing Locations) queries
    # This route handles geospatial data filtering and analysis requests
    fel = Route(
        name="fel",
        utterances=[
            "Show all wells with depth > 350 meters",
            "Show all earthquakes that are within 5 miles of an in service pipeline",
        ],
    )

    # Define route for SQL database queries
    # This route handles structured database operations and aggregations
    # Could be used as an indicator to switch to a more conversational prompt
    sql = Route(
        name="sql",
        utterances=[
            "Get the count of wells",
            "Get the average length of a pipeline that are within 2 miles of a well",
        ],
    )
    # Create the semantic router with defined routes and score threshold
    # score_threshold=0.4 means routes need at least 40% similarity to match
    router = SemanticRouter(routes=[time, fel, sql], score_threshold=0.4)

    # Test the router with an input that shouldn't match any route
    # This demonstrates how the router handles unrecognizable inputs
    test_input = "This is total nonsense"
    route_score = router(test_input)
    # Log the result to see which route (if any) was selected and its confidence score
    logging.info(f"Input: '{test_input}' -> {route_score}")

    test_input = "Show all pipeline that are within 5 miles of a well"
    route_score = router(test_input)
    # Log the result to see which route (if any) was selected and its confidence score
    logging.info(f"Input: '{test_input}' -> {route_score}")

    test_input = "I'm in Paris, what is the time Florence?"
    route_score = router(test_input)
    # Log the result to see which route (if any) was selected and its confidence score
    logging.info(f"Input: '{test_input}' -> {route_score}")
