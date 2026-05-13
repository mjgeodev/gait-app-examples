"""Graph — a named wrapper around a FlowRepr loaded from a graph.json file."""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from typing import Any, ClassVar

from pydantic import BaseModel, PrivateAttr

from .flow.flow_base import Node
from .flow.flow_repr import FlowRepr
from .utils import get_filesystem

logger = logging.getLogger(__name__)

_DEFAULT_FLOW_REPR = FlowRepr(nodes=[], edges=[], param={}, start="")


class Graph(BaseModel):
    """A named graph backed by a :class:`FlowRepr`.

    :param name: Graph name (typically the parent folder of graph.json).
    :param flow_repr: The flow representation for this graph.
    """

    FILENAME: ClassVar[str] = "graph.json"

    name: str = ""

    _flow_repr: FlowRepr = PrivateAttr(default=_DEFAULT_FLOW_REPR)
    _node: Node | None = PrivateAttr(default=None)

    def __init__(self, name: str = "", flow_repr: FlowRepr | None = None, **kwargs) -> None:
        super().__init__(name=name, **kwargs)
        self._flow_repr = flow_repr or _DEFAULT_FLOW_REPR
        self._node = None

    @property
    def flow_repr(self) -> FlowRepr:
        return self._flow_repr

    @flow_repr.setter
    def flow_repr(self, value: FlowRepr | None) -> None:
        self._flow_repr = value or _DEFAULT_FLOW_REPR
        self._node = None

    @classmethod
    def load(
            cls,
            graph_path: str,
    ) -> "Graph":
        """Load a graph from a JSON file.

        :param graph_path: Path to the graph.json file or directory containing it.
        :return: A Graph instance.
        :rtype: Graph
        """
        path = os.path.expanduser(graph_path)
        fs = get_filesystem(path)
        if fs.isdir(path):
            name = path.rsplit(fs.sep, 1)[-1]
            path = f"{path}{fs.sep}{cls.FILENAME}"
        else:
            name = path.rsplit(fs.sep, 2)[-2] if fs.sep in path else ""
        # logger.info(f"Loading graph from {path}")
        flow_repr = FlowRepr.load(path)
        return cls(name=name, flow_repr=flow_repr)

    @classmethod
    @lru_cache(typed=False)
    def load_cache(
            cls,
            graph_path: str,
    ) -> "Graph":
        """Load a graph from a JSON file with caching.

        Use ``Graph.load_cache.cache_clear()`` to clear the cache.

        :param graph_path: Path to the graph.json file or directory containing it.
        :return: Cached Graph instance.
        :rtype: Graph
        """
        return cls.load(graph_path)

    def dump(
            self,
            graph_path: str,
    ) -> None:
        """Save the graph as a graph.json file.

        :param graph_path: Directory to write the graph.json file into,
            or full path to the .json file.
        """
        path = os.path.expanduser(graph_path)
        fs = get_filesystem(path)
        if fs.isdir(path) or not path.endswith(".json"):
            fs.mkdirs(path, exist_ok=True)
            path = f"{path}{fs.sep}{self.FILENAME}"
        self._flow_repr.dump(path)

    def to_node(
            self,
            param: dict[str, Any] | None = None,
            namespace=None,
    ):
        """Reconstruct the live node graph from this graph's flow representation.

        :param param: Optional flow-level parameters merged with the flow's own params.
        :param namespace: Optional namespace dict forwarded to
                          :meth:`NodeRepr.to_node`.
        :return: The start :class:`Node` of the reconstructed flow.
        """
        if self._node is None:
            self._node = self._flow_repr.to_node(param=param, namespace=namespace)
        return self._node

    def __repr__(
            self,
    ) -> str:
        return f"Graph(name={self.name!r})"
