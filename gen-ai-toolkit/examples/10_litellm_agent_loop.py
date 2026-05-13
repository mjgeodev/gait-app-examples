"""
LiteLLM Agent Loop Example with BM25 Tool Filtering

This example demonstrates how to build a simple agent loop using LiteLLM directly.
The agent receives user messages, uses BM25 to filter and select the most relevant
tools from a larger set, then performs tool calling and continues the loop until
no more tools need to be called and a final answer is generated.

Key features demonstrated:
- BM25-based tool selection/filtering before LLM invocation
- Direct LiteLLM usage for tool calling
- Agentic loop pattern (plan -> execute -> observe -> repeat)
- Multiple tool definitions with proper JSON schema
- Conversation history management
- Handling tool call responses

Dependencies:
- litellm: For LLM interaction
- bm25s: For BM25-based tool filtering (fast Scipy-based implementation)

Installation:
    pip install litellm bm25s

Environment Variables:
    AZURE_API_URL: Azure OpenAI API base URL
    AZURE_API_KEY: Azure OpenAI API key
"""
import json
import os
import random
import warnings
from typing import List

import bm25s
import litellm

warnings.filterwarnings(
    'ignore',
    message='.*Pydantic serializer warnings.*',
    category=UserWarning
)


def get_weather(
        location: str,
) -> dict:
    """Get the current weather at a location.

    :param location: The city or location to get weather for.
    :return: Weather information including temperature and conditions.
    """
    conditions = ["sunny", "cloudy", "rainy", "partly cloudy", "snowy"]
    temp = round(random.uniform(20, 85), 1)
    return {
        "location": location,
        "temperature_f": temp,
        "conditions": random.choice(conditions),
    }


def get_time(
        timezone: str,
) -> dict:
    """Get the current time in a specified timezone.

    :param timezone: The timezone to get the time for (e.g., 'America/New_York', 'UTC').
    :return: Current time information.
    """
    from datetime import datetime, UTC
    # Simplified: just return current UTC time with timezone label
    now = datetime.now(UTC)
    return {
        "timezone": timezone,
        "current_time": now.strftime("%Y-%m-%d %H:%M:%S"),
        "note": "Time shown in UTC for simplicity",
    }


def calculate(
        expression: str,
) -> dict:
    """Evaluate a mathematical expression.

    :param expression: A mathematical expression to evaluate (e.g., '2 + 2', '10 * 5').
    :return: The result of the calculation.
    """
    import ast
    try:
        result = ast.literal_eval(expression)
        return {"expression": expression, "result": result}
    except (ValueError, SyntaxError):
        # literal_eval doesn't handle operators; use a simple parser
        try:
            tree = ast.parse(expression, mode="eval")
            # Only allow numeric literals and basic math operators
            for node in ast.walk(tree):
                if not isinstance(node, (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant,
                                         ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod, ast.Pow,
                                         ast.FloorDiv, ast.USub, ast.UAdd)):
                    return {"expression": expression, "error": f"Unsupported operation: {type(node).__name__}"}
            result = eval(compile(tree, "<expr>", "eval"), {"__builtins__": {}}, {})
            return {"expression": expression, "result": result}
        except Exception as e:
            return {"expression": expression, "error": str(e)}


def get_stock_price(
        symbol: str,
) -> dict:
    """Get the current stock price for a given ticker symbol.

    :param symbol: The stock ticker symbol (e.g., 'AAPL', 'GOOGL', 'MSFT').
    :return: Stock price information.
    """
    price = round(random.uniform(50, 500), 2)
    change = round(random.uniform(-5, 5), 2)
    return {
        "symbol": symbol.upper(),
        "price": price,
        "change": change,
        "change_percent": round(change / price * 100, 2),
    }


def convert_currency(
        amount: float,
        from_currency: str,
        to_currency: str,
) -> dict:
    """Convert an amount from one currency to another.

    :param amount: The amount to convert.
    :param from_currency: The source currency code (e.g., 'USD', 'EUR').
    :param to_currency: The target currency code (e.g., 'USD', 'EUR').
    :return: Conversion result.
    """
    # Simplified exchange rates for demo
    rates = {"USD": 1.0, "EUR": 0.85, "GBP": 0.73, "JPY": 110.0, "CAD": 1.25}
    from_rate = rates.get(from_currency.upper(), 1.0)
    to_rate = rates.get(to_currency.upper(), 1.0)
    converted = amount / from_rate * to_rate
    return {
        "amount": amount,
        "from_currency": from_currency.upper(),
        "to_currency": to_currency.upper(),
        "converted_amount": round(converted, 2),
    }


def search_restaurants(
        location: str,
        cuisine: str = "any",
) -> dict:
    """Search for restaurants in a given location.

    :param location: The city or area to search in.
    :param cuisine: The type of cuisine (e.g., 'italian', 'japanese', 'mexican').
    :return: List of restaurant recommendations.
    """
    cuisines = ["Italian", "Japanese", "Mexican", "Chinese", "American"]
    restaurants = [
        {"name": f"{random.choice(cuisines)} Kitchen", "rating": round(random.uniform(3.5, 5.0), 1)},
        {"name": f"The {location} Bistro", "rating": round(random.uniform(3.5, 5.0), 1)},
        {"name": f"{cuisine.title()} Delights", "rating": round(random.uniform(3.5, 5.0), 1)},
    ]
    return {
        "location": location,
        "cuisine": cuisine,
        "restaurants": restaurants,
    }


def get_directions(
        origin: str,
        destination: str,
) -> dict:
    """Get driving directions between two locations.

    :param origin: The starting location.
    :param destination: The ending location.
    :return: Directions and estimated travel time.
    """
    distance = round(random.uniform(5, 100), 1)
    duration = round(distance / 40 * 60)  # Assume 40 mph average
    return {
        "origin": origin,
        "destination": destination,
        "distance_miles": distance,
        "duration_minutes": duration,
        "route": f"Take the main highway from {origin} to {destination}",
    }


def translate_text(
        text: str,
        target_language: str,
) -> dict:
    """Translate text to a target language.

    :param text: The text to translate.
    :param target_language: The target language (e.g., 'spanish', 'french', 'german').
    :return: Translated text.
    """
    # Simplified demo - just return a placeholder
    return {
        "original_text": text,
        "target_language": target_language,
        "translated_text": f"[Translated to {target_language}]: {text}",
    }


def get_news_headlines(
        category: str = "general",
) -> dict:
    """Get the latest news headlines.

    :param category: News category (e.g., 'technology', 'sports', 'business', 'general').
    :return: List of news headlines.
    """
    headlines = [
        f"Breaking: Major {category} development announced",
        f"Latest updates in {category} sector",
        f"Experts discuss future of {category}",
    ]
    return {
        "category": category,
        "headlines": headlines,
    }


# Define the tools in OpenAI function calling format
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get the current weather at a location including temperature and conditions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "The city or location to get weather for.",
                    },
                },
                "required": ["location"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_time",
            "description": "Get the current time in a specified timezone.",
            "parameters": {
                "type": "object",
                "properties": {
                    "timezone": {
                        "type": "string",
                        "description": "The timezone to get the time for (e.g., 'America/New_York', 'UTC').",
                    },
                },
                "required": ["timezone"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Evaluate a mathematical expression and return the result.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "A mathematical expression to evaluate (e.g., '2 + 2', '10 * 5').",
                    },
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_stock_price",
            "description": "Get the current stock price for a given ticker symbol like AAPL, GOOGL, MSFT.",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": "The stock ticker symbol (e.g., 'AAPL', 'GOOGL', 'MSFT').",
                    },
                },
                "required": ["symbol"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "convert_currency",
            "description": "Convert an amount from one currency to another using exchange rates.",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {
                        "type": "number",
                        "description": "The amount to convert.",
                    },
                    "from_currency": {
                        "type": "string",
                        "description": "The source currency code (e.g., 'USD', 'EUR').",
                    },
                    "to_currency": {
                        "type": "string",
                        "description": "The target currency code (e.g., 'USD', 'EUR').",
                    },
                },
                "required": ["amount", "from_currency", "to_currency"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_restaurants",
            "description": "Search for restaurants and dining places in a given location with optional cuisine filter.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "The city or area to search in.",
                    },
                    "cuisine": {
                        "type": "string",
                        "description": "The type of cuisine (e.g., 'italian', 'japanese', 'mexican').",
                    },
                },
                "required": ["location"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_directions",
            "description": "Get driving directions and travel time between two locations.",
            "parameters": {
                "type": "object",
                "properties": {
                    "origin": {
                        "type": "string",
                        "description": "The starting location.",
                    },
                    "destination": {
                        "type": "string",
                        "description": "The ending location.",
                    },
                },
                "required": ["origin", "destination"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "translate_text",
            "description": "Translate text to a target language like Spanish, French, or German.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "The text to translate.",
                    },
                    "target_language": {
                        "type": "string",
                        "description": "The target language (e.g., 'spanish', 'french', 'german').",
                    },
                },
                "required": ["text", "target_language"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_news_headlines",
            "description": "Get the latest news headlines from various categories like technology, sports, business.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "News category (e.g., 'technology', 'sports', 'business', 'general').",
                    },
                },
                "required": [],
            },
        },
    },
]

# Map function names to actual function implementations
TOOL_FUNCTIONS = {
    "get_weather": get_weather,
    "get_time": get_time,
    "calculate": calculate,
    "get_stock_price": get_stock_price,
    "convert_currency": convert_currency,
    "search_restaurants": search_restaurants,
    "get_directions": get_directions,
    "translate_text": translate_text,
    "get_news_headlines": get_news_headlines,
}


class BM25ToolIndex:
    """BM25-based index for filtering and selecting relevant tools using bm25s."""

    def __init__(
            self,
            tools: List[dict],
    ):
        """Initialize the BM25 index with tool definitions.

        :param tools: List of tool definitions in OpenAI function format.
        """
        self.tools = tools
        self.tool_names = [tool["function"]["name"] for tool in tools]

        # Create corpus from tool names and descriptions
        self.corpus = []
        for tool in tools:
            func = tool["function"]
            # Combine name, description, and parameter descriptions
            text_parts = [
                func["name"].replace("_", " "),
                func.get("description", ""),
            ]
            # Add parameter descriptions
            params = func.get("parameters", {}).get("properties", {})
            for param_name, param_info in params.items():
                text_parts.append(param_name.replace("_", " "))
                text_parts.append(param_info.get("description", ""))

            combined_text = " ".join(text_parts).lower()
            self.corpus.append(combined_text)

        # Tokenize corpus using bm25s tokenizer
        self.corpus_tokens = bm25s.tokenize(self.corpus, stopwords="en")

        # Build BM25 index
        self.retriever = bm25s.BM25()
        self.retriever.index(self.corpus_tokens)

    def search(
            self,
            query: str,
            top_k: int = 3,
    ) -> List[dict]:
        """Search for the most relevant tools given a query.

        :param query: User query to match against tools.
        :param top_k: Number of top tools to return.
        :return: List of relevant tool definitions.
        """
        # Tokenize query
        query_tokens = bm25s.tokenize([query.lower()], stopwords="en")

        # Retrieve top-k results
        results, scores = self.retriever.retrieve(query_tokens, k=top_k)

        # Filter out tools with zero scores (not relevant at all)
        relevant_tools = []
        for idx, score in zip(results[0], scores[0]):
            if score > 0:
                relevant_tools.append(self.tools[idx])

        return relevant_tools

    def search_with_scores(
            self,
            query: str,
            top_k: int = 3,
    ) -> List[tuple]:
        """Search for tools and return with their BM25 scores.

        :param query: User query to match against tools.
        :param top_k: Number of top tools to return.
        :return: List of (tool, score) tuples.
        """
        # Tokenize query
        query_tokens = bm25s.tokenize([query.lower()], stopwords="en")

        # Retrieve top-k results
        results, scores = self.retriever.retrieve(query_tokens, k=top_k)

        # Build results list with scores
        results_with_scores = []
        for idx, score in zip(results[0], scores[0]):
            if score > 0:
                results_with_scores.append((self.tools[idx], float(score)))

        return results_with_scores


# Create the global BM25 index for tools
TOOL_INDEX = BM25ToolIndex(TOOLS)


def execute_tool(
        tool_name: str,
        arguments: dict,
) -> str:
    """Execute a tool and return its result as a string.

    :param tool_name: Name of the tool to execute.
    :param arguments: Arguments to pass to the tool.
    :return: JSON string of the tool result.
    """
    if tool_name not in TOOL_FUNCTIONS:
        return json.dumps({"error": f"Unknown tool: {tool_name}"})

    func = TOOL_FUNCTIONS[tool_name]
    result = func(**arguments)
    return json.dumps(result, ensure_ascii=False)


def run_agent(
        user_message: str,
        max_iterations: int = 10,
        top_k_tools: int = 3,
) -> str:
    """Run the agent loop to process a user message.

    The agent will:
    1. Use BM25 to filter and select the most relevant tools for the query
    2. Send the user message to the LLM with only the filtered tools
    3. If the LLM requests tool calls, execute them and add results to conversation
    4. Repeat until the LLM provides a final answer (no tool calls)

    :param user_message: The user's input message.
    :param max_iterations: Maximum number of iterations to prevent infinite loops.
    :param top_k_tools: Number of top tools to select via BM25.
    :return: The final response content from the agent.
    """
    print(f"\nUser: {user_message}")
    print("=" * 60)

    # Use BM25 to filter tools based on the user query
    print(f"\n[BM25 Tool Selection] Searching for top {top_k_tools} relevant tools...")
    filtered_tools_with_scores = TOOL_INDEX.search_with_scores(user_message, top_k=top_k_tools)

    if not filtered_tools_with_scores:
        print("[BM25] No relevant tools found. Running without tools.")
        filtered_tools = None
    else:
        print(f"[BM25] Selected tools:")
        for tool, score in filtered_tools_with_scores:
            print(f"  - {tool['function']['name']}: score={score:.4f}")
        filtered_tools = [tool for tool, _ in filtered_tools_with_scores]

    print("-" * 60)

    # Initialize conversation with system message and user message
    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful assistant with access to various tools. "
                "Use the available tools when needed to answer user questions accurately. "
                "Always provide a helpful final response."
            ),
        },
        {
            "role": "user",
            "content": user_message,
        },
    ]

    # Configure the model
    model_suffix = "gpt-4.1-mini"
    model = f"azure/{model_suffix}"
    api_base = f"{os.environ['AZURE_API_URL']}/{model_suffix}"

    iteration = 0
    while iteration < max_iterations:
        iteration += 1
        print(f"\n--- Iteration {iteration} ---")

        # Call the LLM with filtered tools only
        response = litellm.completion(
            model=model,
            api_base=api_base,
            messages=messages,
            tools=filtered_tools,
            temperature=0.0,
        )

        # Get the assistant's response
        choice = response.choices[0]
        assistant_message = choice.message
        finish_reason = choice.finish_reason

        print(f"Finish reason: {finish_reason}")

        # Add assistant message to conversation history
        messages.append(assistant_message.model_dump())

        # Check if there are tool calls to process
        tool_calls = assistant_message.tool_calls

        if not tool_calls:
            # No tool calls - the agent has a final answer
            print(f"\nFinal response: {assistant_message.content}")
            return assistant_message.content

        # Process each tool call
        for tool_call in tool_calls:
            tool_name = tool_call.function.name
            tool_args = json.loads(tool_call.function.arguments)

            print(f"Tool call: {tool_name}({tool_args})")

            # Execute the tool
            tool_result = execute_tool(tool_name, tool_args)

            print(f"Tool result: {tool_result}")

            # Add tool result to conversation
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": tool_name,
                "content": tool_result,
            })

    # If we hit max iterations, return the last content or a message
    return assistant_message.content or "Max iterations reached without a final answer."


def main():
    """Main function demonstrating the agent loop with BM25 tool filtering."""

    print("\n" + "=" * 60)
    print("LiteLLM Agent Loop Example with BM25 Tool Filtering")
    print(f"Total available tools: {len(TOOLS)}")
    print("Tool names:", [t["function"]["name"] for t in TOOLS])
    print("=" * 60)

    # Test queries that exercise different tools and demonstrate BM25 filtering
    queries = [
        # Weather-related query
        "What's the weather like in San Francisco?",

        # Time-related query
        "What time is it in Tokyo right now?",

        # Math/calculation query
        "What is 15 multiplied by 7, then add 33?",

        # Stock/finance query
        "What's the current price of Apple stock?",

        # Currency conversion query
        "Convert 100 USD to EUR",

        # Restaurant search query
        "Find some Italian restaurants in New York",

        # Directions/travel query
        "How do I get from Los Angeles to San Diego?",

        # Translation query
        "Translate 'Hello, how are you?' to Spanish",

        # News query
        "What are the latest technology news headlines?",

        # Multi-tool query (should select weather and time tools)
        "I'm planning a trip to London. What's the weather and time there?",
    ]

    for query in queries:
        print("\n" + "=" * 60)
        result = run_agent(query, top_k_tools=3)
        print("\n" + "-" * 60)
        print(f"FINAL ANSWER: {result}")
        print("=" * 60)
        print("\n")


if __name__ == "__main__":
    main()
