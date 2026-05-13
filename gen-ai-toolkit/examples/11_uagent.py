#!/usr/bin/env python
"""
Bare minimum example to demo the usage of a UAgent (async).

UAgent is the unified async agent that combines local functions and MCP server tools.
"""
import asyncio
from gait import UAgent, ParamsPPrint


async def main() -> str:
    # Create a new agent
    # If the parameter model is not defined, then we will use the value of the env var LLM_MODEL_NAME.
    # Use agent as async context manager to initialize tools
    async with UAgent(
            # Pretty print the completion parameters.
            # parameters_callable=ParamsPPrint()
    ) as agent:
        # Ask the agent a question and get a response
        response = await agent(
            "Please explain in one VERY short sentence 'What is the number 42?'"
        )
        return response.content or "No Content :-("


if __name__ == "__main__":
    import warnings

    # Suppress LiteLLM async cleanup warning (safe to ignore - async resources cleanup)
    warnings.filterwarnings(
        action="ignore",
        category=RuntimeWarning,
        message="coroutine.*close_litellm_async_clients.*was never awaited"
    )
    content = asyncio.run(main())
    print(content)
