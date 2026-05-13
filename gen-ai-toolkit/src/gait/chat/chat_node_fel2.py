from __future__ import annotations

from .chat_data_fel2 import ChatDataFEL2
from .chat_response import ChatResponse
from ..dialog import Dialog
from ..flow import Node
from ..observer import Observer
from ..scratchpad import Scratchpad


class ChatNodeFEL2(Node):
    """Node that converts scratchpad.fel (FEL2) into a ChatResponse with ChatDataFEL2 data."""

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Convert scratchpad.fel to a ChatResponse with ChatDataFEL2 data.

        :param scratchpad: Session state containing fel and optional message.
        :param observer: Callback handler for message events.
        :param dialog: An optional Dialog instance.
        :return: The default action string.
        """
        fel = scratchpad.fel
        scratchpad.chat_response = ChatResponse(
            message=scratchpad.get("message"),
            data=ChatDataFEL2(
                layer1=fel.layer1,
                where1=fel.where1,
                layer2=fel.layer2,
                where2=fel.where2,
                relation=fel.relation,
                distance=fel.distance,
                unit=fel.unit,
            ),
        )
        return Node.DEFAULT
