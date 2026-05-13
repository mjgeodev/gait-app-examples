"""Suggestion Kit — dynamic LLM-powered follow-up suggestions.

Generates contextual follow-up questions and starter chips using a
lightweight LLM call that considers which datasets were just queried,
which haven't been explored yet, and the conversation thread.  Uses
a seed catalog of well-formed queries as few-shot examples and falls
back to deterministic seed rotation on LLM failure.

This is a core chat mechanic: suggestions are part of the chat
experience, guiding users down data exploration paths the system
can actually answer.

Usage::

    from detroit_kits.suggestions import generate_suggestions, generate_starters

    suggestions = await generate_suggestions(
        model="openai/gpt-4.1",
        user_message="What are the top diagnoses?",
        assistant_reply="The top diagnoses are...",
        trace_entries=[{"dataset_id": "hospitalizations", ...}],
        chat_history=[...],
    )
"""

from litellm import acompletion
from gait import ParamsFactory


# ---------------------------------------------------------------------------
# Initial starter questions (shown before any conversation)
# ---------------------------------------------------------------------------
DEFAULT_STARTERS = [
    "What are the leading causes of hospitalization in Detroit?",
    "Which neighborhoods are most medically underserved?",
    "How is air quality right now across Detroit monitoring stations?",
    "How many schools have concerning water test results?",
]


# ---------------------------------------------------------------------------
# Seed catalog — example well-formed questions keyed by dataset_id
# These are used as few-shot examples for the LLM and as fallback when
# the LLM call fails.  Edit these to change the style/scope of
# generated suggestions.
# ---------------------------------------------------------------------------
SUGGESTION_SEED_CATALOG = {
    "medically_underserved": [
        "Which neighborhoods have the worst medical access scores?",
        "How do underserved areas compare to underserved populations in terms of severity?",
        "Are there medically underserved census tracts near Brightmoor or Cody?",
    ],
    "hospitalizations": [
        "Which diagnoses keep patients in the hospital the longest?",
        "How do diabetes hospitalization rates compare to heart disease and asthma?",
        "What are the leading causes of hospitalization in Detroit?",
    ],
    "communicable_disease": [
        "Which communicable diseases are trending highest over the past five quarters?",
        "How do sexually transmitted infection totals compare across Chlamydia, Gonorrhea, and Syphilis?",
        "Are respiratory illnesses like Influenza and TB outpacing STI case counts?",
    ],
    "air_quality": [
        "Which monitoring station has the worst fine particulate air quality today?",
        "How does air quality compare between Chandler Park and DPD 6th Precinct?",
        "What are the current AQI readings at Chandler Park Service Yard?",
    ],
    "school_water_testing": [
        "Which schools with elevated water results have remediation plans underway?",
        "How many schools chose not to participate in water testing?",
        "Which schools have concerning water test results and what's being done about it?",
    ],
    "school_health_centers": [
        "How many health centers are located inside schools vs linked to nearby schools?",
        "Which school health centers receive state funding and who sponsors them?",
        "What's the breakdown of school-based versus school-linked health centers?",
    ],
    "federally_qualified_health_centers": [
        "Which council districts have the most federally qualified health centers?",
        "What health centers serve Southwest Detroit (48210)?",
        "List the federally qualified health centers in Council District 5",
    ],
    "school_locations": [
        "How many traditional public, charter, and nonpublic schools are in Detroit?",
        "Which charter schools are located in Southwest Detroit?",
        "Which schools offer special education programs?",
    ],
}

ALL_DATASET_IDS = list(SUGGESTION_SEED_CATALOG.keys())


# ---------------------------------------------------------------------------
# LLM system prompt for suggestion generation
# ---------------------------------------------------------------------------
_SUGGESTION_SYSTEM_PROMPT = """\
You generate follow-up questions for a Detroit health policy assistant.
The audience is the Mayor and City Council — use plain, policy-friendly language.
NEVER use database column names, underscores, or technical jargon.

Available datasets and what they contain (use natural descriptions, NOT field names):
- Medically underserved areas: service area names, underserved designation type, \
index scores, census tracts
- Hospitalizations: diagnosis name, number of hospitalizations, hospitalization rate, \
average length of stay (CITYWIDE ONLY — no geographic filtering)
- Communicable diseases: disease name, total confirmed cases, five-quarter rolling \
average (CITYWIDE ONLY — no geographic filtering)
- Air quality: monitoring station name, PM2.5 and PM10 readings, daily averages, \
AQI values
- School water testing: school name, test result status (acceptable, elevated, \
did not participate)
- School-based health centers: site name, center type (school-based vs school-linked), \
sponsoring organization, state funding status
- Federally qualified health centers (FQHCs): center name, council district (1–7), \
ZIP code
- School locations: school name, school type (traditional public, charter, nonpublic), \
grade levels, open/closed status, district, ZIP code

Rules:
- Each question MUST be answerable by one of the datasets above
- Write questions the way a policy advisor would ask them — no column names or code
- NEVER suggest geographic filtering on hospitalizations or communicable diseases
- Prefer drill-downs: comparisons, rankings, cross-dataset connections
- Keep questions under 20 words
- Return ONLY the questions, one per line, no numbering or bullets"""


# ---------------------------------------------------------------------------
# Core generation engine
# ---------------------------------------------------------------------------

async def _llm_generate(model, prompt, count, fallback):
    """Make a lightweight LLM call to generate suggestions.

    :param model: LLM model identifier.
    :param prompt: User-role prompt for the suggestion generator.
    :param count: Number of suggestions to return.
    :param fallback: List of fallback suggestions if LLM fails.
    :return: List of suggestion strings.
    """
    try:
        params = {
            "model": model,
            "messages": [
                {"role": "system", "content": _SUGGESTION_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
            "max_tokens": 300,
        }
        params = ParamsFactory()(params)
        response = await acompletion(**params)
        text = response.choices[0].message.content or ""
        lines = [
            ln.strip().lstrip("0123456789.-) ")
            for ln in text.strip().splitlines()
            if ln.strip()
        ]
        # Filter out junk lines (too short to be a real question)
        lines = [ln for ln in lines if len(ln) > 10]
        if len(lines) >= count:
            return lines[:count]
    except Exception:
        pass
    return fallback[:count]


def _build_context_prompt(
    user_message, assistant_reply, trace_entries, chat_history, count, mode
):
    """Build the prompt for the LLM suggestion generator."""
    queried = {
        e.get("dataset_id")
        for e in trace_entries
        if e.get("dataset_id")
    }
    not_queried = [d for d in ALL_DATASET_IDS if d not in queried]

    # Gather seed examples from relevant datasets
    seeds = []
    for ds_id in queried:
        if ds_id in SUGGESTION_SEED_CATALOG:
            seeds.extend(SUGGESTION_SEED_CATALOG[ds_id][:2])
    for ds_id in not_queried[:2]:
        if ds_id in SUGGESTION_SEED_CATALOG:
            seeds.append(SUGGESTION_SEED_CATALOG[ds_id][0])

    # Summarize recent conversation context
    recent_context = ""
    if chat_history:
        for msg in chat_history[-4:]:
            role = msg.get("role", "?")
            content = (msg.get("content", "") or "")[:150]
            recent_context += "\n%s: %s" % (role, content)

    if mode == "suggestions":
        goal = (
            "follow-up suggestions that drill deeper into the current "
            "findings or cross-reference a new dataset"
        )
    else:
        goal = (
            "new exploration questions prioritizing unexplored datasets "
            "and cross-dataset connections"
        )

    prompt = (
        'The user just asked: "%s"\n\n'
        "Datasets queried this turn: %s\n"
        "Datasets NOT yet explored: %s\n\n"
        "Recent conversation:%s\n\n"
        "Example well-formed questions:\n%s\n\n"
        "Generate exactly %d %s."
    ) % (
        (user_message or "")[:200],
        ", ".join(queried) if queried else "none",
        ", ".join(not_queried) if not_queried else "all explored",
        recent_context or " (first turn)",
        "\n".join("- " + s for s in seeds[:6]),
        count,
        goal,
    )
    return prompt


# ---------------------------------------------------------------------------
# Deterministic fallbacks (used when LLM call fails)
# ---------------------------------------------------------------------------

def _static_fallback_suggestions(trace_entries):
    """Deterministic fallback using the seed catalog."""
    queried = {
        e.get("dataset_id")
        for e in trace_entries
        if e.get("dataset_id")
    }
    result = []
    for ds_id in queried:
        if ds_id in SUGGESTION_SEED_CATALOG:
            result.append(SUGGESTION_SEED_CATALOG[ds_id][0])
    if not result:
        result.extend(DEFAULT_STARTERS[:2])
    result.append(
        "Generate a Council briefing memo with evidence from "
        "these findings, risks, and recommended actions"
    )
    return result[:3]


def _static_fallback_starters(trace_entries, user_message, assistant_reply):
    """Deterministic fallback using the seed catalog for starters."""
    queried = {
        e.get("dataset_id")
        for e in trace_entries
        if e.get("dataset_id")
    }
    not_queried = [d for d in ALL_DATASET_IDS if d not in queried]

    result = []
    # Prioritize unexplored datasets
    for ds_id in not_queried:
        if ds_id in SUGGESTION_SEED_CATALOG:
            result.append(SUGGESTION_SEED_CATALOG[ds_id][0])
        if len(result) >= 3:
            break
    # Add cross-dataset dive for explored datasets
    for ds_id in queried:
        seeds = SUGGESTION_SEED_CATALOG.get(ds_id, [])
        if len(seeds) > 1:
            result.append(seeds[1])
        if len(result) >= 4:
            break
    # Pad with defaults
    while len(result) < 4:
        for s in DEFAULT_STARTERS:
            if s not in result:
                result.append(s)
                break
        else:
            break
    return result[:4]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def generate_suggestions(
    model, user_message, assistant_reply, trace_entries, chat_history=None
):
    """Generate 3 contextual follow-up suggestions using an LLM call.

    Falls back to seed catalog rotation if the LLM call fails.

    :param model: LLM model identifier.
    :param user_message: The user's question this turn.
    :param assistant_reply: The assistant's response text.
    :param trace_entries: Source trace from ``get_trace_turn_summary()``.
    :param chat_history: Full chat history list (optional).
    :return: List of 3 suggestion strings.
    """
    fallback = _static_fallback_suggestions(trace_entries)
    prompt = _build_context_prompt(
        user_message, assistant_reply, trace_entries,
        chat_history or [], 3, "suggestions",
    )
    return await _llm_generate(model, prompt, 3, fallback)


async def generate_starters(
    model, user_message, assistant_reply, trace_entries, chat_history=None
):
    """Generate 4 contextual starter button texts using an LLM call.

    Falls back to seed catalog rotation if the LLM call fails.

    :param model: LLM model identifier.
    :param user_message: The user's question this turn.
    :param assistant_reply: The assistant's response text.
    :param trace_entries: Source trace from ``get_trace_turn_summary()``.
    :param chat_history: Full chat history list (optional).
    :return: List of 4 starter button strings.
    """
    fallback = _static_fallback_starters(
        trace_entries, user_message, assistant_reply,
    )
    prompt = _build_context_prompt(
        user_message, assistant_reply, trace_entries,
        chat_history or [], 4, "starters",
    )
    return await _llm_generate(model, prompt, 4, fallback)


def append_suggestions_to_reply(reply_text, suggestions):
    """Append numbered suggestions to the assistant's reply text.

    :param reply_text: The raw assistant reply string.
    :param suggestions: List of suggestion strings.
    :return: Reply text with suggestions appended.
    """
    if not suggestions:
        return reply_text
    lines = ["", "Suggested Next Steps:"]
    for index, suggestion in enumerate(suggestions, start=1):
        lines.append("%d. %s" % (index, suggestion))
    return reply_text.rstrip() + "\n" + "\n".join(lines)
