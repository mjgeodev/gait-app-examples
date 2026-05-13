"""Patches litellm.completion to handle Copilot's split-choice response format."""

import litellm as _litellm

_original_completion = _litellm.completion


def _copilot_merged_completion(*args, **kwargs):
    resp = _original_completion(*args, **kwargs)
    if resp.choices and len(resp.choices) > 1:
        merged = resp.choices[0]
        for choice in resp.choices[1:]:
            msg = choice.message
            if (
                hasattr(msg, "tool_calls")
                and msg.tool_calls
                and not merged.message.tool_calls
            ):
                merged.message.tool_calls = msg.tool_calls
                merged.finish_reason = choice.finish_reason
                merged.message.content = None
        resp.choices = [merged]
    return resp


_litellm.completion = _copilot_merged_completion
