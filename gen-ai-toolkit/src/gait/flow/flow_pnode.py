from __future__ import annotations

import asyncio
from abc import abstractmethod
from typing import Any, Iterable

from .flow_base import NodeNoop
from ..dialog import Dialog
from ..observer import Observer
from ..scratchpad import Scratchpad


class PNode(NodeNoop):
    """Create an abstract node class for parallel execution.
    """

    @abstractmethod
    async def _prep(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> Iterable:
        """Create iterable of items to execute in parallel.

        :param scratchpad: A scratchpad instance.
        :param observer: An Observer instance.
        :param dialog: An optional Dialog instance.
        """
        pass

    @abstractmethod
    async def _exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            item: Any,
            dialog: Dialog | None = None,
    ) -> Any:
        """Execute an item from the iterator and return the result.

        :param scratchpad: A scratchpad instance.
        :param observer: An Observer instance.
        :param item: An item from the iterator.
        :param dialog: An optional Dialog instance.
        """
        pass

    @abstractmethod
    async def _post(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            exec_resp: Iterable,
            dialog: Dialog | None = None,
    ) -> str:
        """Process the results of the executed items and return the action.

        :param scratchpad: A scratchpad instance.
        :param observer: An Observer instance.
        :param exec_resp: Iterable of results from the executed items.
        :param dialog: An optional Dialog instance.
        """
        pass

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Execute the node and return the action.
        """
        prep_resp = await self._prep(scratchpad, observer, dialog)
        # https://docs.python.org/3/library/asyncio-task.html#running-tasks-concurrently
        tasks = [asyncio.create_task(self._exec(scratchpad, observer, item, dialog))
                 for item in prep_resp]
        exec_resp = await asyncio.gather(*tasks, return_exceptions=True)
        return await self._post(scratchpad, observer, exec_resp, dialog)
