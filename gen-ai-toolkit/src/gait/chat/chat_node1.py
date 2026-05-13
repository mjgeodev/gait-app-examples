from __future__ import annotations

from typing import List

from ..fel.fel_layers import Layers
from ..fel.fel_layer import Layer
from ..fel.fel_node import FELNode1
from ..fel.fel_text_meta import FELTextMeta
from ..skills import Skills
from ..vss import VSS


class ChatNode1(FELNode1):
    """Chat-oriented FEL level-1 node.

    Provides a simplified constructor that maps chat-friendly parameter
    names to the underlying :class:`FELNode1` interface.

    :param vss1: Vector store for FEL1 embeddings.
    :param fel1: FEL1 text metadata.
    :param num_fel1: Number of top embedding results to retrieve.
    :param skills: Skills collection.
    :param layers: Layer definitions.
    :param model: LLM model name.
    """

    def __init__(
            self,
            vss1: VSS,
            fel1: FELTextMeta,
            skills: Skills,
            layers: Layers | List[Layer],
            model: str | None = None,
            num_fel1: int = 5,
            **kwargs,
    ) -> None:
        super().__init__(
            vss=vss1,
            fel_text_meta=fel1,
            skills=skills,
            layers=layers,
            model=model,
            top_k=num_fel1,
            **kwargs,
        )
