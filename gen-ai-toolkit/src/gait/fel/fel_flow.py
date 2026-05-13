"""FEL Flow module for orchestrating Find Existing Locations processing.

This module provides the main flow orchestration for FEL (Find Existing Locations)
processing, combining embedding-based retrieval and LLM-based extraction across
multiple levels (FEL0, FEL1, FEL2) with branching logic based on query complexity.
"""
from __future__ import annotations

import os
from abc import ABC, abstractmethod

from ..actions import Actions
from .fel_base import FEL1, FEL2
from .fel_layers import Layers
from .fel_node import FELNode0, FELNode1, FELNode2
from .fel_text_meta import FELTextMeta
from ..dialog import Dialog
from ..flow import Flow
from ..flow import Node
from ..observer import Observer
from ..replace_prompt import ReplacePrompt
from ..skills import Skills
from ..vss import VSS


class FELFlowBase(ABC):
    @property
    @abstractmethod
    def start(
            self,
    ) -> Node:
        """Start node for the flow."""
        ...

    def __call__(
            self,
            prompt: str,
            observer: Observer | None = None,
            dialog: Dialog | None = None,
    ) -> FEL1 | FEL2 | None:
        """Execute the FEL processing flow for a given prompt.

        :param prompt: The user's natural language query to process.
        :param observer: Observer for flow execution events.
        :param dialog: Dialog object to use.
        :returns: Processed FEL result, or None if no layers identified.
        :rtype: FEL1 | FEL2 | None
        """
        flow = Flow(
            start=self.start,
            observer=observer or Observer.instance(),
            dialog=dialog or Dialog.instance(),
        )
        flow(prompt=prompt)
        return flow.get("fel")


class FELFlow(FELFlowBase):
    """Main orchestrator for FEL (Find Existing Locations) processing.

    Loads all resources from ``kb_path`` (Layers.json, FEL0/, FEL1/, FEL2/)
    using cached loaders, creates the FEL nodes, and wires the flow topology::

        ReplacePrompt >> FELNode0
                           ├── "1" >> FELNode1
                           └── "2" >> FELNode2

    :param kb_path: Knowledge base root path containing Layers.json and FEL0/1/2 folders.
    :param model: LLM model identifier. Defaults to ``LLM_MODEL_NAME`` env var or ``azure/gpt-4.1``.
    :param num_fel0: Number of FEL0 examples to retrieve.
    :param num_fel1: Number of FEL1 examples to retrieve.
    :param num_fel2: Number of FEL2 examples to retrieve.
    """

    def __init__(
            self,
            kb_path: str,
            model: str | None = None,
            num_fel0: int = 5,
            num_fel1: int = 5,
            num_fel2: int = 5,
    ) -> None:
        if model is None:
            model = os.getenv("LLM_MODEL_NAME", "azure/gpt-4.1")

        kb_path = os.path.expanduser(kb_path)
        layers = Layers.load_cache(kb_path)

        skills = Skills.load(kb_path)

        node0 = FELNode0(
            vss=VSS.load_cache(kb_path, "FEL0"),
            skills=skills,
            fel_text_meta=FELTextMeta.load_cache(kb_path, "FEL0"),
            layers=layers,
            model=model,
            top_k=num_fel0,
        )
        node1 = FELNode1(
            vss=VSS.load_cache(kb_path, "FEL1"),
            skills=skills,
            fel_text_meta=FELTextMeta.load_cache(kb_path, "FEL1"),
            layers=layers,
            model=model,
            top_k=num_fel1,
        )
        node2 = FELNode2(
            vss=VSS.load_cache(kb_path, "FEL2"),
            skills=skills,
            fel_text_meta=FELTextMeta.load_cache(kb_path, "FEL2"),
            layers=layers,
            model=model,
            top_k=num_fel2,
        )

        node0 - Actions.FEL1 >> node1
        node0 - Actions.FEL2 >> node2
        self._start = node0

    @property
    def start(
            self,
    ) -> Node:
        return self._start


class FELFlow2(FELFlowBase):
    """FEL orchestrator with pre-constructed dependencies.

    Unlike :class:`FELFlow` which loads resources from a ``kb_path``,
    this class receives all dependencies as constructor arguments.

    :param vss0: VSS index for FEL0.
    :param fel0: FELTextMeta for FEL0.
    :param vss1: VSS index for FEL1.
    :param fel1: FELTextMeta for FEL1.
    :param vss2: VSS index for FEL2.
    :param fel2: FELTextMeta for FEL2.
    :param skills: Skills collection.
    :param layers: Layer definitions.
    :param model: LLM model identifier. Defaults to ``LLM_MODEL_NAME`` env var or ``azure/gpt-4.1``.
    :param num_fel0: Number of FEL0 examples to retrieve.
    :param num_fel1: Number of FEL1 examples to retrieve.
    :param num_fel2: Number of FEL2 examples to retrieve.
    """

    def __init__(
            self,
            vss0: VSS,
            fel0: FELTextMeta,
            vss1: VSS,
            fel1: FELTextMeta,
            vss2: VSS,
            fel2: FELTextMeta,
            skills: Skills,
            layers: Layers,
            model: str | None = None,
            num_fel0: int = 5,
            num_fel1: int = 5,
            num_fel2: int = 5,
    ) -> None:
        if model is None:
            model = os.getenv("LLM_MODEL_NAME", "azure/gpt-4.1")

        repl = ReplacePrompt()
        node0 = FELNode0(
            skills=skills,
            layers=layers,
            model=model,
            vss=vss0,
            fel_text_meta=fel0,
            top_k=num_fel0,
        )
        node1 = FELNode1(
            skills=skills,
            layers=layers,
            model=model,
            vss=vss1,
            fel_text_meta=fel1,
            top_k=num_fel1,
        )
        node2 = FELNode2(
            skills=skills,
            layers=layers,
            model=model,
            vss=vss2,
            fel_text_meta=fel2,
            top_k=num_fel2,
        )

        repl >> node0
        node0 - Actions.FEL1 >> node1
        node0 - Actions.FEL2 >> node2

        self._start = repl

    @property
    def start(
            self,
    ) -> Node:
        return self._start
