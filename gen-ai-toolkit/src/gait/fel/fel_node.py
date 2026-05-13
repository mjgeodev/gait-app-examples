"""FEL (Find Existing Location) Node combining embedding search and LLM extraction.

Each subclass handles one FEL level (0, 1, or 2) by encoding the user prompt,
searching a VSS index for examples, then calling an LLM to produce a structured result.
"""

from __future__ import annotations

import json
from abc import abstractmethod
from collections import ChainMap
from typing import List, Type

from pydantic import BaseModel

from .fel_base import FEL0, FEL1, FEL2, TextMeta
from .fel_layer import Layer
from .fel_layers import Layers
from .fel_text_meta import FELTextMeta
from ..actions import Actions
from ..agent import Agent
from ..dialog import Dialog
from ..encoder import Encoder
from ..flow import Node
from ..observer import Observer
from ..scratchpad import Scratchpad
from ..skills import Skills
from ..utils import a_message
from ..vss import VSS


class FELNode(Node):
    """Base class for FEL nodes combining embedding search and LLM extraction.

    Encodes a prompt via an ``Encoder``, searches a ``VSS`` index for similar
    examples, then passes those examples to an LLM to produce a structured
    FEL result.

    Subclasses must implement :attr:`response_format` and :attr:`skill_name`.

    :param vss: Vector store/search index holding corpus embeddings.
    :param fel_text_meta: TextMeta list manager for this FEL level.
    :param top_k: Number of top embedding results to retrieve.
    :param model: LLM model name. Falls back to Skill frontmatter default.
    :param layers: Layer definitions for context.
    :param score_threshold: Minimum similarity score for embedding results.
    :param kwargs: Additional keyword arguments passed to the Agent.
    """

    @property
    @abstractmethod
    def response_format(
            self,
    ) -> Type[BaseModel]:
        """Pydantic model class for LLM response (``FEL0``, ``FEL1``, or ``FEL2``)."""
        ...

    @property
    @abstractmethod
    def skill_name(
            self,
    ) -> str:
        """Skill directory name (``"FELLLM0"``, ``"FELLLM1"``, or ``"FELLLM2"``)."""
        ...

    @abstractmethod
    def save_base_model(
            self,
            scratchpad: Scratchpad,
            base_model: BaseModel,
    ) -> str:
        """Save the LLM response to the scratchpad.

        :param scratchpad: Session state.
        :param base_model: LLM response.
        :return: Next action.
        """
        ...

    @abstractmethod
    def name_to_uri(
            self,
            base_model: BaseModel,
    ) -> None:
        """Replace layer name(s) with URI(s) in the LLM response.

        :param base_model: LLM response to mutate.
        """
        ...

    def _name_to_uri(
            self,
            name: str,
    ) -> str:
        """Look up the URI for a layer by name.

        :param name: Layer name.
        :return: The layer URI.
        """
        name_lower = name.lower()
        for layer in self.layers:
            if layer.name.lower() == name_lower:
                return layer.uri
        return name

    def __init__(
            self,
            vss: VSS,
            fel_text_meta: FELTextMeta,
            skills: Skills,
            layers: Layers | List[Layer],
            model: str | None = None,
            top_k: int = 5,
            score_threshold: float = 0.0,
            **kwargs,
    ) -> None:
        super().__init__()
        # Embedding search
        self.encoder = Encoder.instance()
        self.vss = vss
        self.fel_text_meta = fel_text_meta
        self.model = model
        self.top_k = top_k
        self.score_threshold = score_threshold
        # LLM extraction
        self.skill = skills[self.skill_name]
        self.params = ChainMap(self.skill.frontmatter, kwargs)
        self.layers = layers.layers if isinstance(layers, Layers) else layers

    def query(
            self,
            prompt: str,
            observer: Observer,
    ) -> List[TextMeta]:
        """Search for FEL lines matching the prompt.

        :param prompt: Natural language query.
        :param observer: Observer for logging events.
        :return: Matched TextMeta instances ordered by relevance.
        :rtype: list[TextMeta]
        """
        query_emb = self.encoder.encode_query(prompt)
        if query_emb.ndim == 1:
            query_emb = query_emb.reshape(1, -1)
        results = self.vss(query_emb,
            top_k=self.top_k,
            score_threshold=self.score_threshold
        )
        results0 = results[0]
        for sci in results0:
            score = sci.score
            text = self.fel_text_meta.examples[sci.corpus_id].text
            observer(
                f"{score:.4f} {text}",
                self.__class__.__name__
            )
        return [self.fel_text_meta.examples[sci.corpus_id] for sci in results0]

    def get_layers(
            self,
            scratchpad: Scratchpad,
    ) -> List[Layer]:
        """Return layers for the LLM call.

        Base implementation returns all layers. Subclasses override to filter.

        :param scratchpad: Session state.
        :return: List of layers.
        :rtype: list[Layer]
        """
        return self.layers

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Execute embedding search + LLM extraction and store result.

        Searches for examples, calls the LLM, and stores the result
        in ``scratchpad.fel``. Returns ``Node.DEFAULT``.

        :param scratchpad: Session state with prompt.
        :param observer: Observer for logging events.
        :param dialog: Optional dialog instance.
        :return: ``Node.DEFAULT``.
        :rtype: str
        """
        prompt = scratchpad.prompt
        _dialog = Dialog.instance()
        schema = json.dumps(
            self.response_format.model_json_schema(),
            indent=2,
            ensure_ascii=False,
        )
        layers = self.get_layers(scratchpad)
        instructions = self.skill.render2(
            schema=schema,
            layers=layers,
        )
        agent = Agent(
            model=self.model,
            instructions=instructions,
            response_format=self.response_format,
            temperature=0.0,
            **self.params,
        )
        text_meta_simi = self.query(
            prompt,
            observer=observer
        )
        for text_meta in text_meta_simi:
            _dialog += text_meta.text
            _dialog += a_message(
                json.dumps(text_meta.meta.model_dump(mode="python"), ensure_ascii=False)
            )
        _dialog += prompt
        resp = agent(_dialog, observer=observer)
        base_model = self.response_format.model_validate_json(resp.content)
        self.name_to_uri(base_model)
        if dialog:
            dialog += prompt
            dialog += _dialog.last_message
        return self.save_base_model(scratchpad, base_model)


class FELNode0(FELNode):
    """FEL level-0 router node.

    Uses ``FEL0`` response format with all layers. Stores the classification
    in ``scratchpad.fel0`` and returns ``ACTION_1`` (single-layer) or
    ``ACTION_2`` (multi-layer).
    """

    @property
    def response_format(
            self,
    ) -> Type[BaseModel]:
        return FEL0

    @property
    def skill_name(
            self,
    ) -> str:
        return "FELLLM0"

    def name_to_uri(
            self,
            base_model: FEL0,
    ) -> None:
        pass

    def save_base_model(
            self,
            scratchpad: Scratchpad,
            base_model: FEL0,
    ) -> str:
        scratchpad.fel0 = base_model
        if not base_model.layer1:
            scratchpad.action0 = Node.DEFAULT
            return Node.DEFAULT
        action = Actions.FEL2 if base_model.layer2 else Actions.FEL1
        scratchpad.action0 = action
        return action


class FELNode1(FELNode):
    """FEL level-1 terminal node (single-layer).

    Uses ``FEL1`` response format. Filters layers to ``FEL0.layer1``
    from the scratchpad.

    """

    @property
    def response_format(
            self,
    ) -> Type[BaseModel]:
        return FEL1

    @property
    def skill_name(
            self,
    ) -> str:
        return "FELLLM1"

    def get_layers(
            self,
            scratchpad: Scratchpad,
    ) -> List[Layer]:
        """Filter layers to ``FEL0.layer1``.

        :param scratchpad: Session state with ``fel0`` result.
        :return: Filtered list of layers.
        :rtype: list[Layer]
        """
        fel0: FEL0 = scratchpad.fel0
        return [_ for _ in self.layers if _.name == fel0.layer1]

    def name_to_uri(
            self,
            base_model: FEL1,
    ) -> None:
        base_model.layer = self._name_to_uri(base_model.layer)

    def save_base_model(
            self,
            scratchpad: Scratchpad,
            base_model: FEL1,
    ) -> str:
        scratchpad.fel = base_model
        return Node.DEFAULT


class FELNode2(FELNode):
    """FEL level-2 terminal node (multi-layer).

    Uses ``FEL2`` response format. Filters layers to ``FEL0.layer1``
    and ``FEL0.layer2`` from the scratchpad.
    """

    @property
    def response_format(
            self,
    ) -> Type[BaseModel]:
        return FEL2

    @property
    def skill_name(
            self,
    ) -> str:
        return "FELLLM2"

    def get_layers(
            self,
            scratchpad: Scratchpad,
    ) -> List[Layer]:
        """Filter layers to ``FEL0.layer1`` and ``FEL0.layer2``.

        :param scratchpad: Session state with ``fel0`` result.
        :return: Filtered list of layers.
        :rtype: list[Layer]
        """
        fel0: FEL0 = scratchpad.fel0
        names = [fel0.layer1, fel0.layer2]
        return [_ for _ in self.layers if _.name in names]

    def name_to_uri(
            self,
            base_model: FEL2,
    ) -> None:
        base_model.layer1 = self._name_to_uri(base_model.layer1)
        base_model.layer2 = self._name_to_uri(base_model.layer2)

    def save_base_model(
            self,
            scratchpad: Scratchpad,
            base_model: FEL2,
    ) -> str:
        scratchpad.fel = base_model
        return Node.DEFAULT
