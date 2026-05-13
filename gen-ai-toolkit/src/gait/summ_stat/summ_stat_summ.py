from __future__ import annotations

import json
import os
from collections import ChainMap

from ..agent import Agent
from ..dialog import Dialog
from ..fel import Layers
from ..flow import Node
from ..observer import Observer
from ..scratchpad import Scratchpad
from ..skill import Skill


class SummStatSumm(Node):
    """Node that generates a natural language summary of summary statistics results.

    SummStatSumm takes the tabular results from summary statistics execution
    (column headers and data rows) and uses an LLM to generate a natural language
    narrative describing the results. The results are returned as a ChatResponse
    with both the summary message and the underlying table data.

    :attr agent: Agent configured to generate natural language summaries of tables.
    """

    def __init__(
        self,
        layers_path: str,
        **kwargs,
    ) -> None:
        """Initialize SummStatSumm with skill configuration.

        :param layers_path: Path to the layers configuration file.
        :param kwargs: Additional arguments passed to Agent initialization.
        """
        super().__init__()
        self.layers = Layers.load_cache(layers_path)
        skill = Skill.load_by_name(self.__class__.__name__)
        params = ChainMap(
            skill.frontmatter,
            kwargs,
        )
        self.agent = Agent(
            instructions=skill.body,
            **params,
        )
        self.summary_token_limit = int(os.getenv("GAIT_SUMMARY_TOKEN_LIMIT", 500))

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
        layer = self.layers.find_layer(name)
        return layer.uri if layer else name

    def exec(
        self,
        scratchpad: Scratchpad,
        observer: Observer,
        dialog: Dialog | None = None,
    ) -> str:
        """Generate a natural language summary of the summary statistics results.

        Converts the tabular results (headers and rows) from summary statistics
        execution into JSON format, sends them to the LLM for natural language
        summarization, and stores the result as a ChatResponse with both the
        narrative summary and the underlying table data.

        :param scratchpad: Session state containing summary statistics results.
        :param observer: Callback handler for message events.
        :param dialog: An optional Dialog instance.
        :return: Default node action to continue flow execution.
        """
        # Import at runtime to avoid circular dependency
        from ..chat.chat_response import ChatDataSummStat, ChatDataTable, ChatResponse

        head = scratchpad.head
        body = scratchpad.body
        if not head or not body:
            summ_stat = scratchpad.summ_stat
            scratchpad.chat_response = ChatResponse(
                message=scratchpad.message,
                data=ChatDataSummStat(
                    layer=self._name_to_uri(summ_stat.layer),
                    where=summ_stat.where,
                    field_statistics=summ_stat.field_statistics,
                    case_field=summ_stat.case_field,
                ),
            )
            return Node.DEFAULT

        is_large_query = len(body) > self.summary_token_limit
        if is_large_query:
            message = f"Summary statistic query returned too many items ({len(body)}) to be summarized. Please try using a more specific query."
            scratchpad.chat_response = ChatResponse(
                message=message,
                data=ChatDataTable(head=head, body=body),
            )
        else:
            data = [dict(zip(head, row)) for row in body]
            dialog += json.dumps(data, ensure_ascii=False)
            resp = self.agent(dialog)
            scratchpad.chat_response = ChatResponse(message=resp.content)

        return Node.DEFAULT
