from __future__ import annotations

from .chat_response import ChatDataFEL, ChatResponse
from ..dialog import Dialog
from ..fel import Layers
from ..flow import Node
from ..observer import Observer
from ..scratchpad import Scratchpad


class ChatLayerWhere(Node):
    """Node that assembles the final ChatResponse with layer and where parameters.

    ChatLayerWhere is a node in the ChatFlow execution pipeline that processes
    layer and where clause parameters. It collects all extracted parameters from
    the scratchpad (message, layers, filters, spatial relationships) and creates
    a structured ChatResponse object that represents the complete result of
    processing a user query.

    This node does not perform any logic or decision making - it only
    aggregates the state accumulated during flow execution into the response model.
    """

    def __init__(
            self,
            layers_path: str,
            **kwargs,
    ) -> None:
        """Initialize ChatLayerWhere with FEL layer definitions.

        :param layers_path: Path to the FEL layers configuration file.
        :param kwargs: Additional arguments passed to parent Node class.
        """
        super().__init__(**kwargs)
        self.layers = Layers.load_cache(layers_path)

    def _name_to_uri(
            self,
            name: str,
    ) -> str:
        """Convert a layer name to its corresponding URI.

        :param name: The layer name to convert
        :type name: str
        :return: The URI of the layer, or the original name if not found
        :rtype: str
        """
        return self.layers.find_layer_opt(name).map(lambda
            _: _.uri).get_or_else(name)

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Assemble the final ChatResponse from accumulated scratchpad state.

        Extracts all relevant fields from the scratchpad state and creates
        a ChatResponse model containing the message and all FEL parameters,
        storing it back in the scratchpad for retrieval by the calling ChatFlow.

        :param scratchpad: Session state containing all accumulated response data.
        :param observer: Callback handler for message events (unused in terminal node).
        :param dialog: An optional Dialog instance.
        :return: None (terminal node does not continue flow execution).
        """
        chat_response = ChatResponse(
            message=scratchpad.message,
            data=ChatDataFEL(
                layer1=self._name_to_uri(scratchpad.layer1),
                layer2=self._name_to_uri(scratchpad.layer2),
                where1=scratchpad.where1,
                where2=scratchpad.where2,
                relation=scratchpad.relation,
                distance=scratchpad.distance,
                unit=scratchpad.unit,
            )
        )
        scratchpad.chat_response = chat_response
        return Node.DEFAULT
