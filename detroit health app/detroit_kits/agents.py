"""Agents Kit — sub-agent configs and dispatch tool for health policy research.

Defines specialist sub-agents (access, outcomes, environment, synthesis)
and the dispatch tool that runs them in parallel.  Follows the same
pattern as ``kits.core_agent.make_dispatch_tool``.

Usage::

    from detroit_kits.agents import build_sub_agents, make_dispatch, build_all_tools

    sub_agents = build_sub_agents()
    dispatch = make_dispatch(sub_agents, MODEL, observer_ref)
    all_tools = build_all_tools(dispatch)
"""

from kits.core_agent import sub_agent, run_sub_agents

from detroit_data_tools import (
    DETROIT_TOOLS,
    query_air_quality_station_readings,
    query_communicable_disease_by_quarter,
    query_federally_qualified_health_centers,
    query_hospitalization_diagnoses,
    query_medically_underserved_areas_population,
    query_school_based_health_centers,
    query_school_locations,
    query_school_water_testing_results,
)
from skill_lookup import SKILL_TOOLS


def build_sub_agents():
    """Create the specialist sub-agent configuration dict.

    :return: Dict of task_name -> sub_agent config.
    """
    return {
        "access": sub_agent(
            instructions=(
                "You are an access specialist. Focus on service availability "
                "and healthcare access gaps. Use underserved areas, "
                "school-based health centers, federally qualified "
                "health centers, and school locations tools."
            ),
            tools=[
                query_medically_underserved_areas_population,
                query_school_based_health_centers,
                query_federally_qualified_health_centers,
                query_school_locations,
            ],
        ),
        "outcomes": sub_agent(
            instructions=(
                "You are an outcomes specialist. Focus on disease burden "
                "and hospitalization trends. Use communicable disease and "
                "hospitalization diagnosis tools."
            ),
            tools=[
                query_hospitalization_diagnoses,
                query_communicable_disease_by_quarter,
            ],
        ),
        "environment": sub_agent(
            instructions=(
                "You are an environmental health specialist. Focus on air "
                "and school environmental exposures. Use air quality and "
                "school water testing tools."
            ),
            tools=[
                query_air_quality_station_readings,
                query_school_water_testing_results,
            ],
        ),
        "synthesis": sub_agent(
            instructions=(
                "You are a policy synthesis specialist. Build cross-source "
                "recommendations for Mayor and Council. Explain tradeoffs "
                "and near-term actions."
            ),
            tools=[
                query_medically_underserved_areas_population,
                query_hospitalization_diagnoses,
                query_communicable_disease_by_quarter,
                query_school_based_health_centers,
                query_federally_qualified_health_centers,
                query_air_quality_station_readings,
                query_school_water_testing_results,
                query_school_locations,
            ],
        ),
    }


def make_dispatch(sub_agents, model, observer_ref):
    """Create the dispatch_health_research tool function.

    The returned function is an async tool that the orchestrator can call
    to fan out research across specialist sub-agents.

    :param sub_agents: Sub-agent config dict from ``build_sub_agents()``.
    :param model: LLM model identifier (e.g. ``'openai/gpt-4.1'``).
    :param observer_ref: Mutable dict ``{"observer": Observer | None}``.
    :return: Async dispatch tool function with typed signature.
    """

    async def dispatch_health_research(
        research_question: str,
        tasks: str = "access,outcomes,environment,synthesis",
    ) -> str:
        """Dispatch specialist sub-agents for multi-angle health policy research.

        Args:
            research_question: The user question or research objective.
            tasks: Comma-separated list of specialist tasks.

        Returns:
            Combined specialist outputs.
        """
        task_list = [t.strip() for t in tasks.split(",") if t.strip()]
        context = (
            "Research question: %s. Provide concise findings and "
            "policy action implications." % research_question
        )
        results = await run_sub_agents(
            sub_agents,
            task_list,
            context,
            model,
            observer_ref.get("observer"),
        )
        return "\n\n".join(results)

    return dispatch_health_research


def build_all_tools(dispatch_tool):
    """Assemble the complete tools list for the orchestrator.

    :param dispatch_tool: The dispatch tool function from ``make_dispatch()``.
    :return: Combined list of data tools + skill tools + dispatch.
    """
    return DETROIT_TOOLS + SKILL_TOOLS + [dispatch_tool]
