from __future__ import annotations

from typing import List

from ..fel.fel_layers import Layers
from ..fel.fel_layer import Layer
from ..fel.fel_node import FELNode2
from ..fel.fel_text_meta import FELTextMeta
from ..skills import Skills
from ..vss import VSS


class ChatNode2(FELNode2):
    """Chat-oriented FEL level-2 node.

    Provides a simplified constructor that maps chat-friendly parameter
    names to the underlying :class:`FELNode2` interface.

    :param vss2: Vector store for FEL2 embeddings.
    :param fel2: FEL2 text metadata.
    :param num_fel2: Number of top embedding results to retrieve.
    :param skills: Skills collection.
    :param layers: Layer definitions.
    :param model: LLM model name.
    """

    def __init__(
            self,
            vss2: VSS,
            fel2: FELTextMeta,
            skills: Skills,
            layers: Layers | List[Layer],
            model: str | None = None,
            num_fel2: int = 5,
            **kwargs,
    ) -> None:
        super().__init__(
            vss=vss2,
            fel_text_meta=fel2,
            skills=skills,
            layers=layers,
            model=model,
            top_k=num_fel2,
            **kwargs,
        )
