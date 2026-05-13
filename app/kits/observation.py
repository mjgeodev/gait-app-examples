"""Observation Kit — reusable logging and visibility with event tracking.

Bundles GAIT's Observer with category tagging, tool tracking, component
tracking, and dialog stats so any GAIT app gets full observability in a
terminal, a log file, or a web frontend — all from one function call.

Usage (terminal only)::

    from kits.observation import observation_kit

    observer = observation_kit("console")
    mao = MAO(agent, dialog=dialog, observer=observer)

Usage (multiple targets)::

    from kits.observation import observation_kit

    observer = observation_kit("console", "logging",
                               tools=ALL_TOOLS,
                               components={"MAO": "Orchestrator", ...})

Usage (with custom observer instance)::

    from kits.observation import observation_kit
    from gait import ObserverLoguru

    observer = observation_kit(ObserverLoguru(), "console")

The kit tracks events, tools called, GAIT components used, and dialog
memory stats.  Call ``get_summary()`` for structured data,
``get_logs_text()`` for terminal output, or ``get_logs_html()`` for a
styled web panel.
"""

import html as _html
from datetime import datetime
from zoneinfo import ZoneInfo

from gait.observer import Observer, ObserverBase


# ── Category registry ─────────────────────────────────────────────────────
# Maps event category → display metadata. Shared across text and HTML output.
CATEGORIES = {
    # GAIT orchestration — teal/green
    "start":         {"color": "#00695c", "label": "▶ MAO Start",      "badge": "MAO",         "group": "orchestration"},
    "end":           {"color": "#00695c", "label": "⏹ MAO End",       "badge": "MAO",         "group": "orchestration"},
    "mao start":     {"color": "#2e7d32", "label": "▶ MAO Start",      "badge": "MAO",         "group": "orchestration"},
    "mao end":       {"color": "#2e7d32", "label": "⏹ MAO End",       "badge": "MAO",         "group": "orchestration"},
    "agent_start":   {"color": "#2e7d32", "label": "🟢 Agent Start",   "badge": "UAgent",      "group": "orchestration"},
    "agent_end":     {"color": "#2e7d32", "label": "🟢 Agent End",     "badge": "UAgent",      "group": "orchestration"},
    "iteration":     {"color": "#388e3c", "label": "🔄 Iteration",     "badge": "MAO Loop",    "group": "orchestration"},
    "handoff":       {"color": "#1b5e20", "label": "🔀 Handoff",       "badge": "MAO Handoff", "group": "orchestration"},
    # Function/tool calls — blue
    "function":      {"color": "#1565c0", "label": "🔧 Tool Call",     "badge": "UAgent → Tool", "group": "tool"},
    # Tool return values — purple
    "return":        {"color": "#6a1b9a", "label": "📋 Tool Result",   "badge": "Tool → Dialog",  "group": "tool"},
    "observation":   {"color": "#6a1b9a", "label": "📋 Observation",   "badge": "Tool → Dialog",  "group": "tool"},
    # LLM content — neutral
    "content":       {"color": "#37474f", "label": "💬 LLM Response",  "badge": "UAgent → LLM",  "group": "llm"},
    # Errors
    "exception":     {"color": "#c62828", "label": "❌ Error",         "badge": None,           "group": "error"},
    # Component usage
    "component":     {"color": "#e65100", "label": "⚙️ Component",     "badge": None,           "group": "component"},
    # Dialog summarization — amber
    "summarization": {"color": "#f57f17", "label": "📝 Compressed",    "badge": "Dialog → Summary",   "group": "memory"},
    # Multi-agent dispatch — deep purple
    "dispatch":      {"color": "#4527a0", "label": "🚀 Sub-Agent",     "badge": "Multi-Agent Dispatch", "group": "dispatch"},
}

# Category → GAIT component mapping (for auto-detection from the event stream)
_CATEGORY_COMPONENT = {
    "start": "MAO", "end": "MAO", "mao start": "MAO", "mao end": "MAO",
    "iteration": "MAO", "handoff": "MAO",
    "agent_start": "UAgent", "agent_end": "UAgent",
    "function": "UAgent", "content": "UAgent",
    "return": "Dialog", "observation": "Dialog",
    "summarization": "Dialog",
}

# ── Background colors for HTML log entries ─────────────────────────────────
_HTML_BG = {
    "function":      "rgba(21, 101, 192, 0.08)",
    "return":        "rgba(106, 27, 154, 0.06)",
    "observation":   "rgba(106, 27, 154, 0.06)",
    "exception":     "rgba(198, 40, 40, 0.08)",
    "content":       "rgba(55, 71, 79, 0.04)",
    "summarization": "rgba(245, 127, 23, 0.08)",
    "dispatch":      "rgba(69, 39, 160, 0.08)",
    "component":     "rgba(230, 81, 0, 0.06)",
}
_HTML_BORDER = {
    "function": "#1565c0", "return": "#6a1b9a", "observation": "#6a1b9a",
    "exception": "#c62828", "content": "#78909c",
    "summarization": "#f57f17", "dispatch": "#4527a0", "component": "#e65100",
}


# ── ObserverKit ────────────────────────────────────────────────────────────

class ObserverKit(ObserverBase):
    """Observer with full visibility tracking and multi-target fan-out.

    Wraps zero or more GAIT observers, forwarding every event to each one
    while independently tracking tools called, GAIT components used, and
    dialog memory state.  Produces both plain-text and HTML output.
    """

    category_len: int = 12

    def __init__(self, *targets):
        """Create an ObserverKit.

        :param targets: Zero or more Observer instances to fan events to.
        """
        self._targets: list[Observer] = list(targets)
        self._logs: list[dict] = []
        self._registered_tools: list[str] = []
        self._tools_called: list[str] = []
        self._gait_components: dict[str, str] = {}
        self._dialog_stats: dict | None = None

    # ── Registration ───────────────────────────────────────────────────

    def register_tools(self, tool_funcs: list) -> None:
        """Register available tool functions for visibility tracking.

        :param tool_funcs: List of callable tool functions.
        """
        self._registered_tools = [f.__name__ for f in tool_funcs]

    def register_gait_components(self, components: dict[str, str]) -> None:
        """Register GAIT component descriptions for the summary.

        :param components: Mapping of component name to description string.
        """
        self._gait_components = components

    # ── Core emit (ObserverBase hook) ──────────────────────────────────

    def __call__(
        self,
        message: str,
        category: str | None = None,
        **kwargs,
    ) -> None:
        # Capture the raw (unformatted) message for tool tracking
        self._raw_message = message
        super().__call__(message, category=category, **kwargs)

    def _emit(
        self,
        formatted_message: str,
        category: str | None = None,
        is_exception: bool = False,
        **kwargs,
    ) -> None:
        ts = datetime.now(ZoneInfo("UTC")).strftime("%H:%M:%S")
        self._logs.append({
            "ts": ts,
            "category": category,
            "message": formatted_message,
            "is_exception": is_exception,
        })

        # Track tool calls using the raw (unformatted) message
        raw = getattr(self, '_raw_message', formatted_message)
        if category == "function" and "(" in raw:
            tool_name = raw.split("(")[0].strip()
            if tool_name and tool_name not in self._tools_called:
                self._tools_called.append(tool_name)

        # Fan out to every target
        for target in self._targets:
            target(formatted_message, category=category, **kwargs)

    # ── Dialog stats ───────────────────────────────────────────────────

    def update_dialog_stats(self, dialog) -> None:
        """Snapshot dialog memory state for summary output.

        :param dialog: A GAIT Dialog instance (typically DialogSummarizing).
        """
        try:
            from litellm import token_counter
            effective = list(dialog)
            model = getattr(dialog, '_model', 'openai/gpt-4.1')
            tokens = token_counter(model=model, messages=effective) if effective else 0

            summary_text = getattr(dialog, '_summary', None) or ""
            raw_messages = getattr(dialog, '_messages', [])

            recent_msgs = []
            for msg in raw_messages[-6:]:
                role = getattr(msg, 'role', None) or (msg.get('role', '?') if isinstance(msg, dict) else '?')
                content = getattr(msg, 'content', None) or (msg.get('content', '') if isinstance(msg, dict) else '') or ''
                if role == "system":
                    continue
                preview = content[:120] + "…" if len(content) > 120 else content
                recent_msgs.append({"role": role, "preview": preview})

            self._dialog_stats = {
                "message_count": len(raw_messages),
                "token_count": tokens,
                "has_summary": bool(summary_text),
                "summarized_count": getattr(dialog, '_summary_covers', 0),
                "summary_text": summary_text[:300] if summary_text else "",
                "recent_messages": recent_msgs,
            }
        except Exception:
            raw = getattr(dialog, '_messages', [])
            self._dialog_stats = {
                "message_count": len(raw),
                "token_count": 0,
                "has_summary": bool(getattr(dialog, '_summary', None)),
                "summarized_count": getattr(dialog, '_summary_covers', 0),
                "summary_text": "",
                "recent_messages": [],
            }

    # ── Derived tracking ───────────────────────────────────────────────

    def _used_components(self) -> set[str]:
        """Derive which GAIT components fired from the event log."""
        used: set[str] = set()
        for entry in self._logs:
            comp = _CATEGORY_COMPONENT.get(entry["category"])
            if comp:
                used.add(comp)
        if self._logs:
            used.add("Observer")
        return used

    # ── Structured summary ─────────────────────────────────────────────

    def get_summary(self) -> dict:
        """Return a structured dict summarizing session activity.

        Useful for serialization, testing, or custom renderers.
        """
        return {
            "components_used": sorted(self._used_components()),
            "components_registered": dict(self._gait_components),
            "tools_registered": list(self._registered_tools),
            "tools_called": list(self._tools_called),
            "event_count": len(self._logs),
            "dialog": dict(self._dialog_stats) if self._dialog_stats else None,
        }

    # ── Plain-text output ──────────────────────────────────────────────

    def get_summary_text(self) -> str:
        """Return a plain-text summary for terminal / log file output."""
        lines: list[str] = []
        comps = self._used_components()
        if comps:
            lines.append(f"Components: {', '.join(sorted(comps))}")
        if self._tools_called:
            total = len(self._registered_tools) or "?"
            lines.append(f"Tools Called: {', '.join(self._tools_called)}  ({len(self._tools_called)}/{total})")
        ds = self._dialog_stats
        if ds:
            parts = [f"{ds['message_count']} messages", f"{ds['token_count']:,} tokens"]
            if ds.get("has_summary"):
                parts.append(f"{ds.get('summarized_count', 0)} msgs compressed")
            lines.append(f"Dialog: {' · '.join(parts)}")
        return "\n".join(lines)

    def get_logs_text(self) -> str:
        """Return the full event log as formatted plain text.

        Includes a summary header followed by timestamped events.
        """
        parts: list[str] = []
        summary = self.get_summary_text()
        if summary:
            parts.append("═══ SESSION SUMMARY ═══")
            parts.append(summary)
            parts.append("")
            parts.append("─── EVENT LOG ───")

        for entry in self._logs:
            cat = entry["category"] or "info"
            cat_info = CATEGORIES.get(cat, {})
            label = cat_info.get("label", cat.replace("_", " ").title())
            badge = cat_info.get("badge", "")
            badge_str = f"  [{badge}]" if badge else ""
            parts.append(f"{entry['ts']} {label}{badge_str}  {entry['message']}")

        return "\n".join(parts)

    # ── HTML output ────────────────────────────────────────────────────

    def get_summary_html(self) -> str:
        """Return a styled HTML summary block for web UIs."""
        parts: list[str] = []

        # Components
        used = self._used_components()
        if self._gait_components and used:
            chips = []
            for name in sorted(used):
                desc = self._gait_components.get(name, "")
                chips.append(
                    f'<span style="display:inline-block;margin:2px 4px;padding:2px 8px;'
                    f'background:#e8f5e9;border:1px solid #a5d6a7;border-radius:12px;'
                    f'font-size:10px;color:#2e7d32;" title="{_html.escape(desc)}">'
                    f'⚙️ {_html.escape(name)}</span>'
                )
            parts.append(
                f'<div style="margin-bottom:6px;">'
                f'<span style="font-size:10px;color:#666;font-weight:600;">GAIT COMPONENTS USED:</span><br>'
                f'{"".join(chips)}</div>'
            )

        # Tools
        if self._tools_called:
            chips = [
                f'<span style="display:inline-block;margin:2px 3px;padding:2px 6px;'
                f'background:#1565c0;border-radius:10px;font-size:9.5px;color:#fff;">'
                f'🔧 {_html.escape(t)}</span>'
                for t in self._tools_called
            ]
            parts.append(
                f'<div style="margin-bottom:6px;">'
                f'<span style="font-size:10px;color:#666;font-weight:600;">'
                f'TOOLS CALLED ({len(self._tools_called)}):</span><br>'
                f'{"".join(chips)}</div>'
            )

        # Dialog stats
        ds = self._dialog_stats
        if ds:
            summary_chip = ""
            if ds.get("has_summary"):
                summary_chip = (
                    f'<span style="display:inline-block;margin:2px 4px;padding:2px 8px;'
                    f'background:#fff8e1;border:1px solid #ffe082;border-radius:12px;'
                    f'font-size:10px;color:#f57f17;">'
                    f'📝 {ds.get("summarized_count", 0)} msgs compressed</span>'
                )
            parts.append(
                f'<div style="margin-bottom:6px;">'
                f'<span style="font-size:10px;color:#666;font-weight:600;">DIALOG MEMORY:</span> '
                f'<span style="font-size:10px;color:#333;">'
                f'{ds.get("message_count", 0)} messages · '
                f'{ds.get("token_count", 0):,} tokens</span> '
                f'{summary_chip}</div>'
            )
            if ds.get("summary_text"):
                escaped = _html.escape(ds["summary_text"])
                parts.append(
                    f'<div style="margin-bottom:6px;padding:6px 8px;'
                    f'background:#fff8e1;border:1px solid #ffe082;border-radius:4px;">'
                    f'<span style="font-size:9.5px;color:#f57f17;font-weight:600;">'
                    f'🧠 COMPRESSED MEMORY:</span><br>'
                    f'<span style="font-size:10px;color:#555;line-height:1.3;">'
                    f'{escaped}</span></div>'
                )
            recent = ds.get("recent_messages", [])
            if recent:
                role_colors = {"user": "#1565c0", "assistant": "#2e7d32", "tool": "#6a1b9a"}
                role_icons = {"user": "👤", "assistant": "🤖", "tool": "🔧"}
                msg_lines = []
                for m in recent:
                    role = m["role"]
                    icon = role_icons.get(role, "💬")
                    color = role_colors.get(role, "#333")
                    preview = _html.escape(m["preview"])
                    msg_lines.append(
                        f'<div style="margin:1px 0;font-size:9.5px;line-height:1.3;">'
                        f'<span style="color:{color};font-weight:600;">{icon} {role}</span>: '
                        f'<span style="color:#444;">{preview}</span></div>'
                    )
                parts.append(
                    f'<div style="margin-bottom:6px;padding:6px 8px;'
                    f'background:#f3f9ff;border:1px solid #bbdefb;border-radius:4px;">'
                    f'<span style="font-size:9.5px;color:#1565c0;font-weight:600;">'
                    f'💬 RECENT CONTEXT (what agent sees):</span>'
                    f'{"".join(msg_lines)}</div>'
                )

        if not parts:
            return ""

        return (
            f'<div style="margin-bottom:10px;padding:8px;background:#f5f5f5;'
            f'border:1px solid #e0e0e0;border-radius:6px;">'
            f'{"".join(parts)}</div>'
        )

    def get_logs_html(self) -> str:
        """Return the full event log as styled HTML in a scrollable container."""
        header = self.get_summary_html()

        if not self._logs:
            return (
                f'<div style="max-height:540px;overflow-y:auto;padding:8px;'
                f'border:1px solid #e0e0e0;border-radius:8px;background:#fafafa;">'
                f'{header}'
                f'<div style="color:#888;font-style:italic;padding:12px;">No activity yet.</div>'
                f'</div>'
            )

        lines: list[str] = []
        for entry in reversed(self._logs):
            cat = entry["category"] or "info"
            cat_info = CATEGORIES.get(cat, {})
            color = cat_info.get("color", "#546e7a")
            label = cat_info.get("label", cat.replace("_", " ").title())
            msg = _html.escape(entry["message"])

            if cat in ("return", "observation") and len(msg) > 300:
                msg = msg[:300] + "…"

            # Resolve bg/border from category group
            orch_cats = {"start", "end", "mao start", "mao end", "agent_start",
                         "agent_end", "iteration", "handoff"}
            if cat in orch_cats:
                bg = "rgba(46, 125, 50, 0.06)"
                border = "#2e7d32"
            else:
                bg = _HTML_BG.get(cat, "transparent")
                border = _HTML_BORDER.get(cat, "#ccc")

            # Component badge
            badge_html = ""
            badge_text = cat_info.get("badge")
            if badge_text:
                badge_color = color
                badge_bg = {
                    "orchestration": "#e8f5e9", "tool": "#e3f2fd",
                    "llm": "#eceff1", "memory": "#fff8e1", "dispatch": "#ede7f6",
                }.get(cat_info.get("group"), "#f5f5f5")
                badge_html = (
                    f'<span style="background:{badge_bg};color:{badge_color};'
                    f'padding:1px 5px;border-radius:8px;font-size:9px;margin-left:4px;">'
                    f'{_html.escape(badge_text)}</span>'
                )

            lines.append(
                f'<div style="margin-bottom:4px;padding:5px 8px;'
                f'border-left:3px solid {border};background:{bg};border-radius:2px;'
                f'font-family:\'Cascadia Code\',\'Fira Code\',monospace;font-size:11.5px;line-height:1.4;">'
                f'<span style="color:#999;font-size:10px;">{entry["ts"]}</span> '
                f'<span style="color:{color};font-weight:700;font-size:11px;">{label}</span>'
                f'{badge_html}<br>'
                f'<span style="color:#333;word-break:break-word;">{msg}</span>'
                f'</div>'
            )

        content = "\n".join(lines)
        return (
            f'<div style="max-height:540px;overflow-y:auto;padding:8px;'
            f'border:1px solid #e0e0e0;border-radius:8px;background:#fafafa;">'
            f'{header}{content}</div>'
        )

    # ── Convenience aliases ────────────────────────────────────────────

    def get_logs(self) -> str:
        """Alias for get_logs_html — drop-in replacement for ObserverUI."""
        return self.get_logs_html()

    # ── Lifecycle ──────────────────────────────────────────────────────

    def clear(self) -> None:
        """Reset all tracked state for a new session."""
        self._logs.clear()
        self._tools_called.clear()
        self._dialog_stats = None


# ── Factory ────────────────────────────────────────────────────────────────

def observation_kit(
    *targets,
    tools: list | None = None,
    components: dict[str, str] | None = None,
) -> ObserverKit:
    """Create an ObserverKit with visibility tracking.

    :param targets: Observer targets — each is either a string shortcut
        (``"console"``, ``"logging"``, ``"loguru"``) or an existing
        :class:`Observer` instance.  Multiple targets can be combined
        for fan-out (e.g. ``"console"`` + a custom UI observer).
    :param tools: Optional list of tool functions to register.
    :param components: Optional dict of GAIT component descriptions.
    :return: A configured ObserverKit ready to pass to MAO.
    """
    resolved: list[Observer] = []
    for t in targets:
        if isinstance(t, str):
            if t == "console":
                from gait import ObserverConsole
                resolved.append(ObserverConsole())
            elif t == "logging":
                from gait import ObserverLogging
                resolved.append(ObserverLogging())
            elif t == "loguru":
                from gait import ObserverLoguru
                resolved.append(ObserverLoguru())
            else:
                raise ValueError(f"Unknown observer target: {t!r}. Use 'console', 'logging', or 'loguru'.")
        elif isinstance(t, Observer):
            resolved.append(t)
        else:
            raise TypeError(f"Expected str or Observer, got {type(t).__name__}")

    kit = ObserverKit(*resolved)
    if tools:
        kit.register_tools(tools)
    if components:
        kit.register_gait_components(components)
    return kit
