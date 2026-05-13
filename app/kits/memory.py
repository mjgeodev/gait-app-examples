"""Memory Kit — reusable conversation memory with auto-summarization.

Bundles GAIT's DialogSummarizing with the correct lifecycle hooks so any
GAIT app gets good long-term memory by calling one function.

Usage (minimal)::

    from kits.memory import memory_kit

    dialog = memory_kit("openai/gpt-4.1")
    mao = MAO(agent, dialog=dialog, observer=observer)

Usage (full lifecycle — handles summarize + run + stats in one call)::

    from kits.memory import memory_kit, run_with_memory

    dialog = memory_kit("openai/gpt-4.1")
    mao = MAO(agent, dialog=dialog, observer=observer)

    reply = await run_with_memory(mao, user_message, observer=observer)
"""

from gait.dialog import DialogSummarizing


def memory_kit(model, max_tokens=8000, keep_recent=8, summarize_fn=None):
    """Create a DialogSummarizing instance with sensible defaults.

    :param model: LLM model identifier (e.g. 'openai/gpt-4.1').
    :param max_tokens: Token threshold that triggers summarization.
    :param keep_recent: Number of recent messages to always keep verbatim.
    :param summarize_fn: Optional custom async summarizer. If None, uses the
        built-in LLM summarizer (routes through ParamsFactory for auth).
    :return: A configured DialogSummarizing instance.
    """
    return DialogSummarizing(
        model=model,
        max_tokens=max_tokens,
        keep_recent=keep_recent,
        summarize_fn=summarize_fn,
    )


def ensure_memory_dialog(mao, model, **kwargs):
    """Upgrade mao.dialog to DialogSummarizing if it isn't already.

    Handles cases where the dialog was created as a plain DialogInMemory
    (e.g. from a deserialized session or default MAO construction).

    :param mao: The MAO instance to check/upgrade.
    :param model: LLM model identifier for the new dialog.
    :param kwargs: Additional keyword arguments passed to memory_kit().
    :return: The (possibly upgraded) dialog instance.
    """
    if not isinstance(mao.dialog, DialogSummarizing):
        mao.dialog = memory_kit(model, **kwargs)
    return mao.dialog


async def run_with_memory(mao, user_message, observer=None, iterations=15):
    """Run the full agent loop with memory lifecycle management.

    1. Ensures mao.dialog is a DialogSummarizing (upgrades if stale)
    2. Compresses old messages if over the token threshold
    3. Runs the async agent loop until completion
    4. Updates observer dialog stats (if observer supports it)
    5. Returns the assistant reply string

    :param mao: The MAO instance (with agent, dialog, observer wired in).
    :param user_message: The user's message string.
    :param observer: Optional observer for summarization events and stats.
    :param iterations: Max agent iterations (default 15).
    :return: The assistant's reply string.
    """
    dialog = mao.dialog
    model = getattr(dialog, '_model', 'openai/gpt-4.1')
    ensure_memory_dialog(mao, model)

    await mao.dialog.maybe_summarize(observer=observer)

    content = None
    async for response in mao.acall(user_message, iterations=iterations):
        if response.finish_reason == "stop" and response.content:
            content = response.content
            mao.terminate()

    if observer and hasattr(observer, 'update_dialog_stats'):
        observer.update_dialog_stats(mao.dialog)

    return content or "I wasn't able to process that request."
