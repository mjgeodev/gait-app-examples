from __future__ import annotations

from typing import List

from ..fel.fel_layers import Layers
from ..fel.fel_layer import Layer
from ..fel.fel_node import FELNode0
from ..fel.fel_text_meta import FELTextMeta
from ..skills import Skills
from ..vss import VSS


class ChatNode0(FELNode0):
    """Chat-oriented FEL level-0 node.

    Provides a simplified constructor that maps chat-friendly parameter
    names to the underlying :class:`FELNode0` interface.

    :param vss0: Vector store for FEL0 embeddings.
    :param fel0: FEL0 text metadata.
    :param num_fel0: Number of top embedding results to retrieve.
    :param skills: Skills collection.
    :param layers: Layer definitions.
    :param model: LLM model name.
    """

    def __init__(
            self,
            vss0: VSS,
            fel0: FELTextMeta,
            skills: Skills,
            layers: Layers | List[Layer],
            model: str | None = None,
            num_fel0: int = 5,
            **kwargs,
    ) -> None:
        super().__init__(
            vss=vss0,
            fel_text_meta=fel0,
            skills=skills,
            layers=layers,
            model=model,
            top_k=num_fel0,
            **kwargs,
        )
