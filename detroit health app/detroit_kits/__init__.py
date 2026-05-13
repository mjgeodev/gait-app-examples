"""Detroit Health Copilot Kits — domain-specific component bundles.

Each kit is a focused module that can be imported and modified
independently.  Follows the same factory/export pattern as the GAIT
framework kits in ``app/kits/``.

- **theme** — Detroit brand CSS, Gradio theme, header HTML
- **sources** — Data source trace card rendering
- **suggestions** — Dynamic LLM-powered follow-up suggestions
- **agents** — Sub-agent configs, dispatch tool, tools assembly
- **session** — Gradio event handlers and session lifecycle
"""

__all__ = [
    "theme",
    "sources",
    "suggestions",
    "agents",
    "session",
]
