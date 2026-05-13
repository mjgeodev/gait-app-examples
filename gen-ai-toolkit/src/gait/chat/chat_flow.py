"""ChatFlow module for orchestrating chat processing with routing.

This module provides the main flow orchestration for chat processing,
combining semantic routing with FEL extraction, summary statistics,
and summarize within analysis.
"""
from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Any

from .chat_agent import ChatAgent
from .chat_end import ChatEnd
from .chat_node0 import ChatNode0
from .chat_node1 import ChatNode1
from .chat_node2 import ChatNode2
from .chat_node_fel1 import ChatNodeFEL1
from .chat_node_fel2 import ChatNodeFEL2
from .chat_response import ChatResponse
from .chat_router import ChatRouter
from ..actions import Actions
from ..dialog import Dialog
from ..fel import FELTextMeta, Layers
from ..flow import Flow, FlowRepr, Node
from ..observer import Observer
from ..router import Routes
from ..skills import Skills
from ..summ_stat import SummaryStatisticJSON
from ..summ_within import SummarizeWithinJSON
from ..vss import VSS


class ChatFlowBase(ABC):
    """Abstract base for chat flow orchestrators.

    Provides the shared ``__call__`` execution logic. Subclasses set
    ``start`` to define the flow entry point.
    """

    @property
    @abstractmethod
    def start(
            self,
    ) -> Node:
        """Start node for the flow."""
        ...

    def to_flow_repr(
            self,
            param: dict[str, Any] | None = None,
    ) -> FlowRepr:
        """Create a :class:`FlowRepr` from this chat flow's topology.

        :param param: Optional flow-level parameters to record.
        :return: A :class:`FlowRepr` capturing the full topology.
        """
        return FlowRepr.from_node(self.start, param=param)

    def __call__(
            self,
            prompt: str,
            observer: Observer | None = None,
            dialog: Dialog | None = None,
    ) -> ChatResponse | None:
        """Execute the chat processing flow for a given prompt.

        :param prompt: The user's natural language query to process.
        :param observer: Observer for flow execution events.
        :param dialog: Dialog object to use.
        :returns: Chat response, or None if no response generated.
        :rtype: ChatResponse | None
        """
        flow = Flow(
            start=self.start,
            observer=observer or Observer.instance(),
            dialog=dialog or Dialog.instance(),
        )
        flow(prompt=prompt)
        return flow.get("chat_response")


class ChatFlow(ChatFlowBase):
    """Main orchestrator for chat processing with semantic routing.

    Loads all resources from ``kb_path`` and wires the flow topology::

        ChatRouter
            ├── DEFAULT      >> ChatAgent >> ChatEnd
            ├── "fel"        >> FELNode0
            │                     ├── "1" >> FELNode1 >> ChatNodeFEL1 >> ChatEnd
            │                     └── "2" >> FELNode2 >> ChatNodeFEL2 >> ChatEnd
            ├── "summary"  >> SummaryStatisticJSON >> ChatEnd
            └── "within">> SummarizeWithinJSON >> ChatEnd

    :param kb_path: Knowledge base root path.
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
        routes = Routes.load(os.path.join(kb_path, "Routes.json"))

        end = ChatEnd()

        router = ChatRouter(
            routes=routes,
            skills=skills,
            model=model,
        )
        chat_agent = ChatAgent(
            skills=skills,
            model=model,
        )

        fel_node0 = ChatNode0(
            vss0=VSS.load_cache(kb_path, "FEL0"),
            fel0=FELTextMeta.load_cache(kb_path, "FEL0"),
            num_fel0=num_fel0,
            skills=skills,
            layers=layers,
            model=model,
        )
        fel_node1 = ChatNode1(
            vss1=VSS.load_cache(kb_path, "FEL1"),
            fel1=FELTextMeta.load_cache(kb_path, "FEL1"),
            num_fel1=num_fel1,
            skills=skills,
            layers=layers,
            model=model,
        )
        fel_node2 = ChatNode2(
            vss2=VSS.load_cache(kb_path, "FEL2"),
            fel2=FELTextMeta.load_cache(kb_path, "FEL2"),
            num_fel2=num_fel2,
            skills=skills,
            layers=layers,
            model=model,
        )
        summ_stat = SummaryStatisticJSON(
            layers=layers,
            skills=skills,
            model=model,
        )
        summ_within = SummarizeWithinJSON(
            layers=layers,
            skills=skills,
            model=model,
        )

        # Wire the flow topology
        router >> chat_agent >> end
        router - Actions.FEL >> fel_node0
        chat_node_fel1 = ChatNodeFEL1()
        chat_node_fel2 = ChatNodeFEL2()
        fel_node0 - Actions.FEL1 >> fel_node1 >> chat_node_fel1 >> end
        fel_node0 - Actions.FEL2 >> fel_node2 >> chat_node_fel2 >> end
        router - Actions.SUMMARY >> summ_stat >> end
        router - Actions.WITHIN >> summ_within >> end

        self._start = router

    @property
    def start(
            self,
    ) -> Node:
        return self._start


class ChatFlow2(ChatFlowBase):
    """Chat orchestrator with pre-constructed dependencies.

    Unlike :class:`ChatFlow` which loads resources from a ``kb_path``,
    this class receives all dependencies as constructor arguments.

    :param vss0: VSS index for FEL0.
    :param fel0: FELTextMeta for FEL0.
    :param vss1: VSS index for FEL1.
    :param fel1: FELTextMeta for FEL1.
    :param vss2: VSS index for FEL2.
    :param fel2: FELTextMeta for FEL2.
    :param routes: Routes collection for semantic classification.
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
            routes: Routes,
            skills: Skills,
            layers: Layers,
            model: str | None = None,
            num_fel0: int = 5,
            num_fel1: int = 5,
            num_fel2: int = 5,
    ) -> None:
        if model is None:
            model = os.getenv("LLM_MODEL_NAME", "azure/gpt-4.1")

        end = ChatEnd()

        router = ChatRouter(
            routes=routes,
            skills=skills,
            model=model,
        )
        chat_agent = ChatAgent(
            skills=skills,
            model=model,
        )

        fel_node0 = ChatNode0(
            vss0=vss0,
            fel0=fel0,
            num_fel0=num_fel0,
            skills=skills,
            layers=layers,
            model=model,
        )
        fel_node1 = ChatNode1(
            vss1=vss1,
            fel1=fel1,
            num_fel1=num_fel1,
            skills=skills,
            layers=layers,
            model=model,
        )
        fel_node2 = ChatNode2(
            vss2=vss2,
            fel2=fel2,
            num_fel2=num_fel2,
            skills=skills,
            layers=layers,
            model=model,
        )
        summ_stat = SummaryStatisticJSON(
            layers=layers,
            skills=skills,
            model=model,
        )
        summ_within = SummarizeWithinJSON(
            layers=layers,
            skills=skills,
            model=model,
        )

        # Wire the flow topology
        chat_node_fel1 = ChatNodeFEL1()
        chat_node_fel2 = ChatNodeFEL2()
        router >> chat_agent >> end
        router - Actions.FEL >> fel_node0
        fel_node0 - Actions.FEL1 >> fel_node1 >> chat_node_fel1 >> end
        fel_node0 - Actions.FEL2 >> fel_node2 >> chat_node_fel2 >> end
        router - Actions.SUMMARY >> summ_stat >> end
        router - Actions.WITHIN >> summ_within >> end

        self._start = router

    @property
    def start(
            self,
    ) -> Node:
        return self._start
