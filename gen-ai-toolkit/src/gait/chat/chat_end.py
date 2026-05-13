"""Terminal node that marks the end of chat flow."""

from ..flow import NodeNoop


class ChatEnd(NodeNoop):
    """Marker class for the end of chat flow.

    ChatEnd is a terminal node that marks the end of chat processing
    in a flow-based pipeline. It serves as a no-op endpoint that
    completes the chat flow execution.
    """

    pass
