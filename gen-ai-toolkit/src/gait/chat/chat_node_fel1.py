from __future__ import annotations

from .chat_data_fel1 import ChatDataFEL1
from .chat_response import ChatResponse
from ..dialog import Dialog
from ..flow import Node
from ..observer import Observer
from ..scratchpad import Scratchpad


class ChatNodeFEL1(Node):
    """Node that converts scratchpad.fel (FEL1) into a ChatResponse with ChatDataFEL1 data."""

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Convert scratchpad.fel to a ChatResponse with ChatDataFEL1 data.

        :param scratchpad: Session state containing fel and optional message.
        :param observer: Callback handler for message events.
        :param dialog: An optional Dialog instance.
        :return: The default action string.
        """
        fel = scratchpad.fel
        scratchpad.chat_response = ChatResponse(
            message=scratchpad.get("message"),
            data=ChatDataFEL1(
                layer=fel.layer,
                where=fel.where,
            ),
        )
        return Node.DEFAULT
