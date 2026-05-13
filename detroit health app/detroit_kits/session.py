"""Session Kit — Gradio event handlers for the chat experience.

Creates session management, agent execution, and UI event handlers
with configuration baked in via the factory pattern.  Follows the
same closure approach as ``kits.core_agent.make_dispatch_tool``.

Usage::

    from detroit_kits.session import make_handlers

    run_agent, clear_all, set_starter_text = make_handlers(
        model=MODEL,
        system_prompt=SYSTEM_PROMPT,
        all_tools=ALL_TOOLS,
        sub_agents=SUB_AGENTS,
        dispatch_tool=dispatch_fn,
        observer_ref=observer_ref,
    )

    send_btn.click(fn=run_agent, inputs=_ins, outputs=_outs)
"""

import gradio as gr

from kits.agent import teardown_session
from kits.core_agent import core_agent_kit
from kits.memory import memory_kit, run_with_memory
from kits.observation import observation_kit

from detroit_data_tools import begin_trace_turn, get_trace_turn_summary

from .sources import render_sources_html
from .suggestions import (
    generate_suggestions,
    generate_starters,
    append_suggestions_to_reply,
    DEFAULT_STARTERS,
)


def make_handlers(
    model,
    system_prompt,
    all_tools,
    sub_agents,
    dispatch_tool,
    observer_ref=None,
):
    """Create Gradio event handlers with config baked in.

    Returns a tuple of ``(run_agent, clear_all, set_starter_text)``
    functions ready to wire into Gradio event bindings.

    :param model: LLM model identifier.
    :param system_prompt: System prompt string for the orchestrator.
    :param all_tools: Complete tools list from ``build_all_tools()``.
    :param sub_agents: Sub-agent config dict from ``build_sub_agents()``.
    :param dispatch_tool: Dispatch tool from ``make_dispatch()``.
    :param observer_ref: Mutable dict ``{"observer": None}`` shared with
        the dispatch tool so sub-agents can access the live observer.
    :return: Tuple of ``(run_agent, clear_all, set_starter_text)``.
    """
    if observer_ref is None:
        observer_ref = {"observer": None}

    # ── Session lifecycle ──────────────────────────────────────────────

    async def _get_or_create_session(session):
        if session and "mao" in session:
            return session

        observer = observation_kit("console")
        dialog = memory_kit(model)

        session = await core_agent_kit(
            model=model,
            name="DetroitHealthPolicyCopilot",
            instructions=system_prompt,
            tools=all_tools,
            sub_agents=sub_agents,
            dispatch_tool=dispatch_tool,
            dialog=dialog,
            observer=observer,
        )

        observer_ref["observer"] = session["observer"]
        session["starter_questions"] = list(DEFAULT_STARTERS)
        return session

    # ── Gradio event handlers ──────────────────────────────────────────

    async def run_agent(
        user_message, chat_history, _sources_html, _obs_html, session
    ):
        text = (user_message or "").strip()
        if not text:
            safe_history = list(chat_history or [])
            return (
                safe_history,
                _sources_html,
                _obs_html,
                "",
                session,
                gr.update(),
                gr.update(),
                gr.update(),
                gr.update(),
            )

        session = await _get_or_create_session(session)
        mao = session["mao"]
        observer = session["observer"]

        begin_trace_turn()
        try:
            assistant_reply = await run_with_memory(
                mao, text, observer=observer,
            )
        except Exception as exc:
            assistant_reply = (
                "I hit an internal error while processing that request. "
                "Please retry or rephrase. Error details: %s" % str(exc)
            )

        trace = get_trace_turn_summary()
        history = list(chat_history or [])

        # Dynamic LLM-generated suggestions
        suggestions = await generate_suggestions(
            model, text, assistant_reply, trace, history,
        )
        assistant_reply = append_suggestions_to_reply(
            assistant_reply, suggestions,
        )

        starters = await generate_starters(
            model, text, assistant_reply, trace, history,
        )
        session["starter_questions"] = starters

        updated_history = history + [
            {"role": "user", "content": text},
            {"role": "assistant", "content": assistant_reply},
        ]

        return (
            updated_history,
            render_sources_html(trace),
            observer.get_logs(),
            "",
            session,
            gr.update(value=starters[0]),
            gr.update(value=starters[1]),
            gr.update(value=starters[2]),
            gr.update(value=starters[3]),
        )

    async def clear_all(session):
        try:
            await teardown_session(session)
        except Exception:
            pass
        return (
            [],
            "<div class='panel-empty'>No sources queried yet.</div>",
            "<div class='panel-empty'>Observability events will appear "
            "here after a query.</div>",
            "",
            None,
            gr.update(value=DEFAULT_STARTERS[0]),
            gr.update(value=DEFAULT_STARTERS[1]),
            gr.update(value=DEFAULT_STARTERS[2]),
            gr.update(value=DEFAULT_STARTERS[3]),
        )

    def set_starter_text(starter_text):
        return (starter_text or "").strip()

    return run_agent, clear_all, set_starter_text
