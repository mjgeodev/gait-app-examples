"""
Log Observer — Custom Observer that captures agent events for the UI.

Collects all agent lifecycle events (iterations, tool calls, return values,
content, handoffs) into a timestamped log list for display in the Gradio interface.
Produces color-coded HTML output with newest entries at the top, plus a
session header showing registered tools and active GAIT components.
"""

from __future__ import annotations

import html
from datetime import datetime
from zoneinfo import ZoneInfo

from gait.observer import ObserverBase

# ── Color scheme for event categories ──────────────────────────────────────
_CATEGORY_COLORS = {
    # GAIT orchestration — teal/green
    "start": "#00695c",
    "end": "#00695c",
    "mao start": "#2e7d32",
    "mao end": "#2e7d32",
    "agent_start": "#2e7d32",
    "agent_end": "#2e7d32",
    "iteration": "#388e3c",
    "handoff": "#1b5e20",
    # Function/tool calls — blue
    "function": "#1565c0",
    # Tool return values — purple
    "return": "#6a1b9a",
    "observation": "#6a1b9a",
    # Content from LLM — neutral
    "content": "#37474f",
    # Errors
    "exception": "#c62828",
    # GAIT component usage — orange tones
    "component": "#e65100",
    # Dialog summarization — amber
    "summarization": "#f57f17",
    # Multi-agent dispatch — deep purple
    "dispatch": "#4527a0",
}

_CATEGORY_LABELS = {
    "start": "▶ MAO Start",
    "end": "⏹ MAO End",
    "mao start": "▶ MAO Start",
    "mao end": "⏹ MAO End",
    "agent_start": "🟢 UAgent Start",
    "agent_end": "🟢 UAgent End",
    "iteration": "🔄 Iteration",
    "handoff": "🔀 Handoff",
    "function": "🔧 Tool Call",
    "return": "📋 Tool Result",
    "observation": "📋 Observation",
    "content": "💬 LLM Response",
    "exception": "❌ Error",
    "component": "⚙️ GAIT Component",
    "summarization": "📝 Dialog Compressed",
    "dispatch": "🚀 Sub-Agent",
}


class ObserverUI(ObserverBase):
    """Observer that captures formatted events into an in-memory log list.

    Use get_logs() to retrieve the full log as styled HTML for display,
    and clear() to reset between conversations.
    """

    category_len: int = 12

    def __init__(self):
        self._logs: list[dict] = []
        self._registered_tools: list[str] = []
        self._gait_components: dict[str, str] = {}  # component -> description
        self._tools_called_this_session: list[str] = []
        self._dialog_stats: dict | None = None  # token/message/summary stats

    def register_tools(self, tool_funcs: list) -> None:
        """Register the list of available tool functions for display."""
        self._registered_tools = [f.__name__ for f in tool_funcs]

    def register_gait_components(self, components: dict[str, str]) -> None:
        """Register active GAIT components for the header display.

        Args:
            components: dict mapping component name to a short description,
                e.g. {"MAO": "Multi-Agent Orchestrator — manages agent loop",
                       "UAgent": "Universal Agent — LLM with tool calling", ...}
        """
        self._gait_components = components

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

        # Track which tools have been called
        if category == "function":
            # Extract tool name from message like "tool_name({...})"
            tool_name = formatted_message.split("(")[0].strip() if "(" in formatted_message else formatted_message
            if tool_name and tool_name not in self._tools_called_this_session:
                self._tools_called_this_session.append(tool_name)

    def _render_header(self) -> str:
        """Render a summary showing only components and tools that were actually used."""
        parts = []

        # Only show GAIT components that were actually invoked this session
        if self._gait_components and self._logs:
            # Determine which components were triggered based on log events
            used_components = set()
            for entry in self._logs:
                cat = entry["category"]
                if cat in ("start", "end", "mao start", "mao end", "iteration"):
                    used_components.add("MAO")
                elif cat in ("agent_start", "agent_end"):
                    used_components.add("UAgent")
                elif cat == "function":
                    used_components.add("UAgent")
                elif cat == "return":
                    used_components.add("Dialog")
                elif cat == "content":
                    used_components.add("UAgent")
                elif cat == "handoff":
                    used_components.add("MAO")
            # Always show Observer if there's any activity
            if self._logs:
                used_components.add("Observer")
            if any(e["category"] == "summarization" for e in self._logs):
                used_components.add("Dialog")

            if used_components:
                comp_items = []
                for name in used_components:
                    desc = self._gait_components.get(name, "")
                    comp_items.append(
                        f'<span style="display:inline-block; margin:2px 4px; padding:2px 8px; '
                        f'background:#e8f5e9; border:1px solid #a5d6a7; border-radius:12px; '
                        f'font-size:10px; color:#2e7d32;" title="{html.escape(desc)}">'
                        f'⚙️ {html.escape(name)}</span>'
                    )
                parts.append(
                    f'<div style="margin-bottom:6px;">'
                    f'<span style="font-size:10px; color:#666; font-weight:600;">GAIT COMPONENTS USED:</span><br>'
                    f'{"".join(comp_items)}</div>'
                )

        # Only show tools that were actually called
        if self._tools_called_this_session:
            tool_chips = []
            for t in self._tools_called_this_session:
                tool_chips.append(
                    f'<span style="display:inline-block; margin:2px 3px; padding:2px 6px; '
                    f'background:#1565c0; border:1px solid #1565c0; border-radius:10px; '
                    f'font-size:9.5px; color:#fff;">'
                    f'🔧 {html.escape(t)}</span>'
                )
            parts.append(
                f'<div style="margin-bottom:6px;">'
                f'<span style="font-size:10px; color:#666; font-weight:600;">'
                f'TOOLS CALLED ({len(self._tools_called_this_session)}):</span><br>'
                f'{"".join(tool_chips)}</div>'
            )
        # Dialog memory stats
        if self._dialog_stats:
            ds = self._dialog_stats
            summary_indicator = ""
            if ds.get("has_summary"):
                summary_indicator = (
                    f'<span style="display:inline-block; margin:2px 4px; padding:2px 8px; '
                    f'background:#fff8e1; border:1px solid #ffe082; border-radius:12px; '
                    f'font-size:10px; color:#f57f17;">'
                    f'📝 {ds.get("summarized_count", 0)} msgs compressed</span>'
                )
            parts.append(
                f'<div style="margin-bottom:6px;">'
                f'<span style="font-size:10px; color:#666; font-weight:600;">'
                f'DIALOG MEMORY:</span> '
                f'<span style="font-size:10px; color:#333;">'
                f'{ds.get("message_count", 0)} messages · '
                f'{ds.get("token_count", 0):,} tokens'
                f'</span> '
                f'{summary_indicator}'
                f'</div>'
            )

            # Show compressed summary if it exists
            if ds.get("summary_text"):
                escaped_summary = html.escape(ds["summary_text"])
                parts.append(
                    f'<div style="margin-bottom:6px; padding:6px 8px; '
                    f'background:#fff8e1; border:1px solid #ffe082; border-radius:4px;">'
                    f'<span style="font-size:9.5px; color:#f57f17; font-weight:600;">'
                    f'🧠 COMPRESSED MEMORY:</span><br>'
                    f'<span style="font-size:10px; color:#555; line-height:1.3;">'
                    f'{escaped_summary}</span></div>'
                )

            # Show recent messages the agent "sees"
            recent = ds.get("recent_messages", [])
            if recent:
                msg_lines = []
                role_colors = {"user": "#1565c0", "assistant": "#2e7d32", "tool": "#6a1b9a"}
                role_icons = {"user": "👤", "assistant": "🤖", "tool": "🔧"}
                for m in recent:
                    role = m["role"]
                    icon = role_icons.get(role, "💬")
                    color = role_colors.get(role, "#333")
                    preview = html.escape(m["preview"])
                    msg_lines.append(
                        f'<div style="margin:1px 0; font-size:9.5px; line-height:1.3;">'
                        f'<span style="color:{color}; font-weight:600;">{icon} {role}</span>: '
                        f'<span style="color:#444;">{preview}</span></div>'
                    )
                parts.append(
                    f'<div style="margin-bottom:6px; padding:6px 8px; '
                    f'background:#f3f9ff; border:1px solid #bbdefb; border-radius:4px;">'
                    f'<span style="font-size:9.5px; color:#1565c0; font-weight:600;">'
                    f'💬 RECENT CONTEXT (what agent sees):</span>'
                    f'{"".join(msg_lines)}</div>'
                )
        if not parts:
            return ""

        return (
            f'<div style="margin-bottom:10px; padding:8px; background:#f5f5f5; '
            f'border:1px solid #e0e0e0; border-radius:6px;">'
            f'{"".join(parts)}</div>'
        )

    def get_logs(self) -> str:
        """Return the full log as styled HTML, newest first, in a scrollable container."""
        header = self._render_header()

        if not self._logs:
            return (
                f'<div style="max-height:540px; overflow-y:auto; padding:8px; '
                f'border:1px solid #e0e0e0; border-radius:8px; background:#fafafa;">'
                f'{header}'
                f'<div style="color:#888; font-style:italic; padding:12px;">No activity yet.</div>'
                f'</div>'
            )

        lines = []
        # Reverse so newest is at top
        for entry in reversed(self._logs):
            cat = entry["category"] or "info"
            color = _CATEGORY_COLORS.get(cat, "#546e7a")
            label = _CATEGORY_LABELS.get(cat, cat.replace("_", " ").title())
            msg = html.escape(entry["message"])

            # Truncate very long tool results for readability
            if cat == "return" and len(msg) > 300:
                msg = msg[:300] + "…"

            # Assign border/background by category type
            if cat == "function":
                bg = "rgba(21, 101, 192, 0.08)"
                border = "#1565c0"
            elif cat in ("return", "observation"):
                bg = "rgba(106, 27, 154, 0.06)"
                border = "#6a1b9a"
            elif cat in ("start", "end", "mao start", "mao end", "agent_start", "agent_end", "iteration", "handoff"):
                bg = "rgba(46, 125, 50, 0.06)"
                border = "#2e7d32"
            elif cat == "exception":
                bg = "rgba(198, 40, 40, 0.08)"
                border = "#c62828"
            elif cat == "content":
                bg = "rgba(55, 71, 79, 0.04)"
                border = "#78909c"
            elif cat == "summarization":
                bg = "rgba(245, 127, 23, 0.08)"
                border = "#f57f17"
            elif cat == "dispatch":
                bg = "rgba(69, 39, 160, 0.08)"
                border = "#4527a0"
            elif cat == "component":
                bg = "rgba(230, 81, 0, 0.06)"
                border = "#e65100"
            else:
                bg = "transparent"
                border = "#ccc"

            # Add GAIT component annotation for orchestration events
            component_badge = ""
            if cat in ("start", "end", "mao start", "mao end"):
                component_badge = '<span style="background:#e8f5e9; color:#2e7d32; padding:1px 5px; border-radius:8px; font-size:9px; margin-left:4px;">MAO</span>'
            elif cat in ("agent_start", "agent_end"):
                component_badge = '<span style="background:#e8f5e9; color:#2e7d32; padding:1px 5px; border-radius:8px; font-size:9px; margin-left:4px;">UAgent</span>'
            elif cat == "iteration":
                component_badge = '<span style="background:#e8f5e9; color:#2e7d32; padding:1px 5px; border-radius:8px; font-size:9px; margin-left:4px;">MAO Loop</span>'
            elif cat == "function":
                component_badge = '<span style="background:#e3f2fd; color:#1565c0; padding:1px 5px; border-radius:8px; font-size:9px; margin-left:4px;">UAgent → Tool</span>'
            elif cat == "return":
                component_badge = '<span style="background:#f3e5f5; color:#6a1b9a; padding:1px 5px; border-radius:8px; font-size:9px; margin-left:4px;">Tool → Dialog</span>'
            elif cat == "content":
                component_badge = '<span style="background:#eceff1; color:#455a64; padding:1px 5px; border-radius:8px; font-size:9px; margin-left:4px;">UAgent → LLM</span>'
            elif cat == "handoff":
                component_badge = '<span style="background:#e8f5e9; color:#1b5e20; padding:1px 5px; border-radius:8px; font-size:9px; margin-left:4px;">MAO Handoff</span>'
            elif cat == "summarization":
                component_badge = '<span style="background:#fff8e1; color:#f57f17; padding:1px 5px; border-radius:8px; font-size:9px; margin-left:4px;">Dialog → Summary</span>'
            elif cat == "dispatch":
                component_badge = '<span style="background:#ede7f6; color:#4527a0; padding:1px 5px; border-radius:8px; font-size:9px; margin-left:4px;">Multi-Agent Dispatch</span>'

            line_html = (
                f'<div style="margin-bottom:4px; padding:5px 8px; '
                f'border-left:3px solid {border}; background:{bg}; '
                f'border-radius:2px; '
                f'font-family:\'Cascadia Code\',\'Fira Code\',monospace; font-size:11.5px; line-height:1.4;">'
                f'<span style="color:#999; font-size:10px;">{entry["ts"]}</span> '
                f'<span style="color:{color}; font-weight:700; font-size:11px;">{label}</span>'
                f'{component_badge}<br>'
                f'<span style="color:#333; word-break:break-word;">{msg}</span>'
                f'</div>'
            )
            lines.append(line_html)

        # Wrap in a scrollable div
        content = "\n".join(lines)
        return (
            f'<div style="max-height:540px; overflow-y:auto; padding:8px; '
            f'border:1px solid #e0e0e0; border-radius:8px; background:#fafafa;">'
            f'{header}{content}</div>'
        )

    def update_dialog_stats(self, dialog) -> None:
        """Update dialog memory stats for header display."""
        try:
            from litellm import token_counter
            effective = list(dialog)
            tokens = token_counter(model=getattr(dialog, '_model', 'openai/gpt-4.1'), messages=effective) if effective else 0
            # Grab the summary text if present
            summary_text = getattr(dialog, '_summary', None) or ""
            # Grab last few messages as previews (skip system prompt)
            # Handle both plain dicts and litellm Message objects
            recent_msgs = []
            raw_messages = getattr(dialog, '_messages', [])
            for msg in raw_messages[-6:]:
                role = getattr(msg, 'role', None) or (msg.get('role', '?') if isinstance(msg, dict) else '?')
                content = getattr(msg, 'content', None) or (msg.get('content', '') if isinstance(msg, dict) else '') or ''
                if role == "system":
                    continue
                # Truncate long content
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
            # Fallback: at least show raw message count
            raw = getattr(dialog, '_messages', [])
            self._dialog_stats = {
                "message_count": len(raw),
                "token_count": 0,
                "has_summary": bool(getattr(dialog, '_summary', None)),
                "summarized_count": getattr(dialog, '_summary_covers', 0),
                "summary_text": "",
                "recent_messages": [],
            }

    def clear(self) -> None:
        """Clear all captured log entries."""
        self._logs.clear()
        self._tools_called_this_session.clear()
        self._dialog_stats = None

