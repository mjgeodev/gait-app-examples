"""
Detroit Health Policy Copilot — main entry point.

Configures the GAIT agent, wires up Gradio UI, and launches.
All kit components live in detroit_kits/.
"""

import os
import sys
from pathlib import Path

import gradio as gr


# -----------------------------------------------------------------------------
# Path and environment setup
# -----------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent
TOOLKIT_DIR = WORKSPACE_ROOT / "gen-ai-toolkit"
EXISTING_APP_DIR = WORKSPACE_ROOT / "app"

GAIT_SRC = str(TOOLKIT_DIR / "src")
COPILOT_DIR = str(TOOLKIT_DIR / "copilot")
NEW_APP_DIR = str(BASE_DIR)
KITS_DIR = str(EXISTING_APP_DIR)

for path in [GAIT_SRC, COPILOT_DIR, NEW_APP_DIR, KITS_DIR]:
    if path not in sys.path:
        sys.path.insert(0, path)

# Load token from toolkit/copilot/.env if env var is not already set.
_copilot_env = TOOLKIT_DIR / "copilot" / ".env"
if _copilot_env.exists() and not os.environ.get("COPILOT_OAUTH_TOKEN"):
    for line in _copilot_env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())

os.environ.setdefault("GAIT_PARAMS_FACTORY", "copilot_params.CopilotParamsFactory")


# -----------------------------------------------------------------------------
# Kit imports
# -----------------------------------------------------------------------------
from detroit_kits.theme import DETROIT_THEME, APP_CSS, HEADER_HTML, ENTER_TO_SEND_JS
from detroit_kits.suggestions import DEFAULT_STARTERS
from detroit_kits.agents import build_sub_agents, make_dispatch, build_all_tools
from detroit_kits.session import make_handlers


# -----------------------------------------------------------------------------
# App configuration
# -----------------------------------------------------------------------------
MODEL = os.environ.get("DETROIT_HEALTH_MODEL", "openai/gpt-4.1")

SYSTEM_PROMPT = """
You are Detroit Health Policy Copilot for Mayor and City Council decision support.

Mission:
- Answer health-policy questions using Detroit datasets and transparent evidence.
- Distinguish observed data from policy interpretation.
- Be concise, executive-ready, and action-oriented.

Tool-use rules:
1. First call lookup_skill for source-specific guidance when uncertainty exists.
2. Use Detroit data tools to retrieve evidence before making claims.
3. For broad research questions, call dispatch_health_research to run specialists in parallel.
4. If no records are returned, say so clearly and suggest alternate query paths.
5. Never fabricate numbers.

Response format:
- Executive Summary
- Evidence from Data Sources
- Policy Implications
- Suggested Next Steps (exactly 3 bullets)

Style:
- Audience is senior city leadership.
- Use practical, policy-friendly language.
- Include uncertainty caveats when data is incomplete.

Suggestion rules:
- Your "Suggested Next Steps" must be questions the system can actually answer using available datasets.
- Write suggestions the way a policy advisor would ask — plain English, no database column names or underscores.
- Ground each suggestion in real data (e.g., "How do diabetes hospitalizations compare to heart disease?" not "Investigate health disparities").
- Never suggest filtering by geography on citywide-only datasets (hospitalizations, communicable disease).
- Prefer drill-down paths: deeper into current data or cross-referencing a new dataset.
- Good patterns: "Which [thing] has the highest [measure]?", "Compare [X] vs [Y]", "How many [entities] are in [area]?"
""".strip()


# -----------------------------------------------------------------------------
# Assemble agent components
# -----------------------------------------------------------------------------
_observer_ref = {"observer": None}
SUB_AGENTS = build_sub_agents()
_dispatch = make_dispatch(SUB_AGENTS, MODEL, _observer_ref)
ALL_TOOLS = build_all_tools(_dispatch)

# Create Gradio event handlers (session, agent loop, suggestions — all in session kit)
run_agent, clear_all, set_starter_text = make_handlers(
    model=MODEL,
    system_prompt=SYSTEM_PROMPT,
    all_tools=ALL_TOOLS,
    sub_agents=SUB_AGENTS,
    dispatch_tool=_dispatch,
    observer_ref=_observer_ref,
)


# -----------------------------------------------------------------------------
# Gradio 6 UI — ChatGPT / Copilot-style: chat-dominant, wide input bar
# -----------------------------------------------------------------------------
with gr.Blocks(title="Detroit Health Policy Copilot") as app:
    gr.HTML(HEADER_HTML)

    with gr.Row():
        # ── Main chat pane (dominant) ──
        with gr.Column(scale=7):
            chatbot = gr.Chatbot(
                label="Policy Chat",
                elem_id="policy-chat",
                height=600,
            )

            # Suggestion chips directly above input
            with gr.Row(elem_classes=["suggestion-chips"]):
                starter_1 = gr.Button(DEFAULT_STARTERS[0])
                starter_2 = gr.Button(DEFAULT_STARTERS[1])
            with gr.Row(elem_classes=["suggestion-chips"]):
                starter_3 = gr.Button(DEFAULT_STARTERS[2])
                starter_4 = gr.Button(DEFAULT_STARTERS[3])

            # Wide input bar with Send / Clear inline
            with gr.Row(elem_classes=["input-bar"]):
                user_input = gr.Textbox(
                    show_label=False,
                    placeholder="Ask a health policy question and press Enter\u2026",
                    lines=1,
                    max_lines=6,
                    elem_id="chat-input",
                    scale=7,
                )
                send_btn = gr.Button(
                    "Send", variant="primary", elem_id="send-btn", scale=1,
                )
                clear_btn = gr.Button(
                    "Clear", variant="secondary", elem_id="clear-btn", scale=1,
                )

        # ── Narrow right panel ──
        with gr.Column(scale=3):
            with gr.Tabs(elem_id="side-tabs"):
                with gr.Tab("Sources Queried"):
                    sources_html = gr.HTML(
                        "<div class='panel-empty'>No sources queried yet.</div>"
                    )
                with gr.Tab("Agent Observability"):
                    observability_html = gr.HTML(
                        "<div class='panel-empty'>Events appear here after a query.</div>"
                    )

    session_state = gr.State(value=None)

    _ins = [user_input, chatbot, sources_html, observability_html, session_state]
    _outs = [
        chatbot, sources_html, observability_html, user_input, session_state,
        starter_1, starter_2, starter_3, starter_4,
    ]

    send_btn.click(fn=run_agent, inputs=_ins, outputs=_outs)
    user_input.submit(fn=run_agent, inputs=_ins, outputs=_outs)
    clear_btn.click(fn=clear_all, inputs=[session_state], outputs=_outs)

    starter_1.click(fn=set_starter_text, inputs=[starter_1], outputs=[user_input])
    starter_2.click(fn=set_starter_text, inputs=[starter_2], outputs=[user_input])
    starter_3.click(fn=set_starter_text, inputs=[starter_3], outputs=[user_input])
    starter_4.click(fn=set_starter_text, inputs=[starter_4], outputs=[user_input])


if __name__ == "__main__":
    app.launch(
        server_port=7860,
        theme=DETROIT_THEME,
        css=APP_CSS,
        js=ENTER_TO_SEND_JS,
    )
