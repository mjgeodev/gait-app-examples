"""GAITAgent - Single-agent replacement for the chat flow graph.

Replaces the multi-node Flow defined in graphs/chat/graph.json with a single
Agent orchestrated by MAO.  The agent has tool functions for each route
(chat, FEL, summary statistics, summarize within) and uses the MAO loop to
call them one or more times.  Shared state lives in a Scratchpad.

Usage:
    Set AZURE_API_DEPLOYMENT and GAIT_KB_PATH then run:
        python -m gait.scripts.gait_agent
"""

import json
import os

from gait import (
    Agent,
    ChatDataFEL1,
    ChatDataFEL2,
    ChatDataSummStat,
    ChatDataSummWithin,
    ChatResponse,
    Layers,
    MAO,
    ObserverLoguru,
    Skill,
    ScratchpadInMemory,
)


# ---------------------------------------------------------------------------
# Tool functions – each mirrors a node (or group of nodes) from graph.json.
# Functions that include a ``scratchpad`` parameter receive the session
# Scratchpad automatically via the Agent framework.
# ---------------------------------------------------------------------------

def _save_response(scratchpad, route: str, chat_response: ChatResponse) -> str:
    """Store a ChatResponse in the scratchpad and return its JSON."""
    scratchpad.last_route = route
    scratchpad.chat_response = chat_response
    if chat_response.data:
        return chat_response.data.model_dump_json(ensure_ascii=False)
    return chat_response.message or ""


def _parse_field_statistics(raw: str) -> list:
    """Parse a JSON string of field statistics into a list."""
    if not raw:
        return []
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return []


def _resolve_layer_name(layers: Layers, name: str) -> str:
    """Validate a layer name against known layers, returning the canonical name."""
    layer = layers.find_layer(name)
    return layer.name if layer else name


def get_layer(prompt: str, scratchpad) -> str:
    """Identify the single layer that the user prompt refers to. Call this before find_existing_location_fel1.

    :param prompt: The user query describing a spatial search on one layer.
    :return: The layer name that best matches the user query.
    """
    name = scratchpad.get_layer_agent(prompt).content.strip()
    scratchpad.selected_layer = _resolve_layer_name(scratchpad.layers, name)
    return scratchpad.selected_layer


def get_layers(prompt: str, scratchpad) -> str:
    """Identify the two layers that the user prompt refers to. Call this before find_existing_location_fel2.

    :param prompt: The user query describing a spatial search involving two layers.
    :return: A JSON object with layer1 and layer2 names.
    """
    raw = scratchpad.get_layers_agent(prompt).content.strip()
    try:
        doc = json.loads(raw)
        result = {
            "layer1": _resolve_layer_name(scratchpad.layers, doc.get("layer1", "")),
            "layer2": _resolve_layer_name(scratchpad.layers, doc.get("layer2", "")),
        }
    except (json.JSONDecodeError, AttributeError):
        result = {"layer1": raw, "layer2": ""}
    scratchpad.selected_layers = result
    return json.dumps(result, ensure_ascii=False)


def chat(message: str, scratchpad) -> str:
    """Answer a general-purpose conversational question.

    :param message: The user message to respond to.
    :return: A conversational response.
    """
    resp = scratchpad.chat_agent(message)
    return _save_response(scratchpad, "chat", ChatResponse(message=resp.content))


def find_existing_location_fel1(layer: str, where: str, scratchpad) -> str:
    """Return a single-layer FEL result (layer + WHERE clause).

    :param layer: The layer name to query.
    :param where: The SQL WHERE clause.
    :return: A JSON string with the FEL1 result.
    """
    data = ChatDataFEL1(layer=layer, where=where)
    return _save_response(scratchpad, "fel1", ChatResponse(message=f"FEL1 result for layer '{layer}'.", data=data))


def find_existing_location_fel2(
    layer1: str,
    where1: str,
    layer2: str,
    where2: str,
    relation: str,
    distance: float,
    unit: str,
    scratchpad,
) -> str:
    """Return a two-layer spatial FEL result.

    :param layer1: The first layer name.
    :param where1: The SQL WHERE clause for the first layer.
    :param layer2: The second layer name.
    :param where2: The SQL WHERE clause for the second layer.
    :param relation: The spatial relationship. One of intersects, contains, within, withinDistance.
    :param distance: The distance value (0 when relation is not withinDistance).
    :param unit: The distance unit. One of meters, kilometers, feet, miles.
    :return: A JSON string with the FEL2 result.
    """
    data = ChatDataFEL2(
        layer1=layer1, where1=where1,
        layer2=layer2, where2=where2,
        relation=relation, distance=distance, unit=unit,
    )
    return _save_response(
        scratchpad, "fel2", ChatResponse(message=f"FEL2 result for layers '{layer1}' and '{layer2}'.", data=data)
    )


def summary_statistics(
    layer: str,
    where: str,
    field_statistics: str,
    case_field: str,
    scratchpad,
) -> str:
    """Extract summary-statistic parameters from a user query.

    :param layer: The target layer name.
    :param where: The SQL WHERE clause filtering the data.
    :param field_statistics: A JSON array of objects each with 'field' and 'statistic' keys. Valid statistics are sum, mean, min, max, count, std, var, median, range.
    :param case_field: Comma-separated field names to group results by, or empty string for no grouping.
    :return: A JSON string with the summary statistic parameters.
    """
    cf = [f.strip() for f in case_field.split(",") if f.strip()] or None
    data = ChatDataSummStat(
        layer=layer, where=where,
        field_statistics=_parse_field_statistics(field_statistics), case_field=cf,
    )
    return _save_response(
        scratchpad, "summary", ChatResponse(message=f"Summary statistics for layer '{layer}'.", call="summ_stat", data=data)
    )


def summarize_within(
    layer1: str,
    layer2: str,
    where1: str,
    where2: str,
    field_statistics: str,
    scratchpad,
) -> str:
    """Extract summarize-within parameters from a user query.

    :param layer1: The polygon layer name (boundary).
    :param layer2: The layer name to be summarized.
    :param where1: The SQL WHERE clause for the polygon layer.
    :param where2: The SQL WHERE clause for the summary layer.
    :param field_statistics: A JSON array of objects each with 'field' and 'statistic' keys. Valid statistics are sum, mean, min, max, count, std, var, median, range.
    :return: A JSON string with the summarize-within parameters.
    """
    data = ChatDataSummWithin(
        layer1=layer1, layer2=layer2, where1=where1, where2=where2,
        field_statistics=_parse_field_statistics(field_statistics),
    )
    return _save_response(
        scratchpad, "within",
        ChatResponse(message=f"Summarize within for layers '{layer1}' and '{layer2}'.", call="summ_within", data=data),
    )


# ---------------------------------------------------------------------------
# Orchestrator agent
# ---------------------------------------------------------------------------

TOOL_FUNCTIONS = [
    get_layer,
    get_layers,
    chat,
    find_existing_location_fel1,
    find_existing_location_fel2,
    summary_statistics,
    summarize_within,
]


def _build_agent(model: str) -> Agent:
    skill = Skill.load_by_name("GAITAgent")
    return Agent(
        name="GAITAgent",
        model=model,
        instructions=skill.render2(),
        functions=TOOL_FUNCTIONS,
        temperature=0.0,
    )


def _build_layer_agent(model: str, layers: Layers, suffix: str) -> Agent:
    """Build a layer-classifier agent with the given instruction suffix."""
    layer_attrs = "\n\n".join(layer.attributes for layer in layers)
    return Agent(
        model=model,
        instructions=(
            "You are a geospatial layer classifier.\n"
            "Use layer names exactly as listed — no aliases, no case changes.\n\n"
            f"# Available Layers\n\n{layer_attrs}\n\n{suffix}"
        ),
        temperature=0.0,
    )


def main():
    deployment = os.environ.get("AZURE_API_DEPLOYMENT")
    if not deployment:
        raise EnvironmentError("AZURE_API_DEPLOYMENT environment variable must be set.")
    model = "azure/" + deployment

    kb_path = os.environ.get("GAIT_KB_PATH", ".")
    layers = Layers.load(kb_path)

    scratchpad = ScratchpadInMemory()
    scratchpad.model = model
    scratchpad.layers = layers
    scratchpad.get_layer_agent = _build_layer_agent(
        model, layers, "Given a user query, return ONLY the single layer name that the query refers to."
    )
    scratchpad.get_layers_agent = _build_layer_agent(
        model, layers,
        "Given a user query involving two layers with a spatial relationship, "
        'return ONLY a JSON object: {"layer1": "<name>", "layer2": "<name>"}. '
        "layer1 is the primary layer being searched. layer2 is the layer it is spatially related to.",
    )
    scratchpad.chat_agent = Agent(
        model=model,
        instructions="You are a helpful assistant. Answer the user's question concisely.",
        temperature=0.7,
    )

    observer = ObserverLoguru()
    mao = MAO(_build_agent(model), scratchpad=scratchpad, observer=observer)

    print("GAITAgent ready. Type 'quit' to exit.\n")
    while True:
        prompt = input("You: ").strip()
        if prompt.lower() in ("quit", "exit", "q"):
            break
        if not prompt:
            continue

        for response in mao(prompt):
            if response.content:
                print(f"\nAgent: {response.content}")
                mao.terminate()
                break

        chat_response = scratchpad.get("chat_response")
        if chat_response:
            print(f"  [route={scratchpad.get('last_route')}]")
            if chat_response.data:
                print(f"  [data={chat_response.data.model_dump_json(indent=2)}]")
        print()


if __name__ == "__main__":
    main()
