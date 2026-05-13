from __future__ import annotations

import importlib
import logging
import os
import sys
from contextlib import contextmanager, nullcontext
from functools import lru_cache
from typing import Any, Self

from pydantic import BaseModel, Field

from .flow_base import Node
from ..utils import get_filesystem

logger = logging.getLogger(__name__)


class NodeRepr(BaseModel):
    """Serializable representation of a single flow node.

    Captures the node's class path, constructor parameters, and an optional
    wheel path so that a Node instance can be reconstructed at runtime via
    :meth:`to_node`.
    """

    name: str
    cls_path: str
    param: dict[str, Any] = Field(default_factory=dict)
    whl_path: str | None = None

    @staticmethod
    def from_node(
            node: Node,
            name: str | None = None,
            param: dict[str, Any] | None = None,
            whl_path: str | None = None,
    ) -> "NodeRepr":
        """Create a ``NodeRepr`` from a live :class:`Node` instance.

        :param node: The node instance to represent.
        :param name: Optional name override; defaults to the node's class name.
        :param param: Constructor parameters to record; defaults to an empty dict.
        :param whl_path: Optional wheel path for runtime class resolution.
        :return: A :class:`NodeRepr` capturing the node's class path and parameters.
        """
        cls = type(node)
        cls_path = f"{cls.__module__}.{cls.__qualname__}"
        return NodeRepr(
            name=name or cls.__name__,
            cls_path=cls_path,
            param=param or {},
            whl_path=whl_path,
        )

    @contextmanager
    def node_context(
            self,
    ):
        """Context manager to temporarily add a wheel to ``sys.path``.

        Inserts :attr:`whl_path` at the front of ``sys.path`` for the
        duration of the block and removes it on exit.

        :raises ValueError: If ``whl_path`` is None.
        """
        if self.whl_path is None:
            raise ValueError("Cannot use node_context when whl_path is None")
        sys.path.insert(0, self.whl_path)
        try:
            yield
        finally:
            sys.path.remove(self.whl_path)

    def to_node(
            self,
            flow_param: dict[str, Any],
            namespace=None,
    ) -> Node:
        """Instantiate the concrete :class:`Node` from this representation.

        Resolves the class via :attr:`cls_path` (dotted module path or a name
        in *namespace*), merges node-level and flow-level parameters, and
        returns the constructed node.

        :param flow_param: Flow-level parameters merged with this node's own params.
        :param namespace: Optional namespace dict used when ``cls_path`` has no dot.
        :return: A fully constructed :class:`Node` instance.
        """
        if namespace is None:
            namespace = globals()
        ctx = self.node_context() if self.whl_path else nullcontext()
        with ctx:
            if "." in self.cls_path:
                module_name, class_name = self.cls_path.rsplit(".", 1)
                module = importlib.import_module(module_name)
                cls = getattr(module, class_name)
            else:
                cls = namespace[self.cls_path]

            params = self.param | flow_param
            return cls(**params)


class EdgeRepr(BaseModel):
    """Serializable representation of a directed edge between two nodes.

    An edge connects an origin node to a destination node with an optional
    action label that controls conditional routing.
    """

    orig: str
    dest: str
    action: str | None = None


class FlowRepr(BaseModel):
    """Serializable representation of a flow (graph).

    A ``FlowRepr`` describes an entire flow topology — its nodes, edges,
    shared parameters, and start node — in a form that can be persisted to
    JSON via :meth:`dump` and restored via :meth:`load`.  Call
    :meth:`to_node` to reconstruct the live :class:`Node` graph.
    """

    nodes: list[NodeRepr] = Field(default_factory=list)
    edges: list[EdgeRepr] = Field(default_factory=list)
    param: dict[str, Any] = Field(default_factory=dict)
    start: str

    @staticmethod
    def from_node(
            node: Node,
            param: dict[str, Any] | None = None,
    ) -> "FlowRepr":
        """Create a ``FlowRepr`` from a live :class:`Node` graph.

        Traverses the graph starting at *node* using
        :func:`~.flow_to.flow_to_nodes_edges` and builds the serializable
        representation.

        :param node: The start node of the flow graph.
        :param param: Optional flow-level parameters to record.
        :return: A :class:`FlowRepr` capturing the full topology.
        """
        from .flow_to import flow_to_nodes_edges

        nodes, edges = flow_to_nodes_edges(node)

        # Count how many times each class name appears.
        name_counts: dict[str, int] = {}
        for n in nodes:
            base = str(n)
            name_counts[base] = name_counts.get(base, 0) + 1

        # Assign unique names, suffixing with _0, _1, … when duplicates exist.
        name_index: dict[str, int] = {}
        node_names: dict[int, str] = {}
        for n in nodes:
            base = str(n)
            idx = name_index.get(base, 0)
            name_index[base] = idx + 1
            node_names[id(n)] = f"{base}_{idx}" if name_counts[base] > 1 else base

        node_reprs = [
            NodeRepr.from_node(n, name=node_names[id(n)])
            for n in nodes
        ]

        edge_reprs = [
            EdgeRepr(
                orig=node_names[id(orig)],
                dest=node_names[id(dest)],
                action=action if action and action != Node.DEFAULT else None,
            )
            for orig, action, dest in edges
        ]

        return FlowRepr(
            nodes=node_reprs,
            edges=edge_reprs,
            param=param or {},
            start=node_names[id(node)],
        )

    def _node_exists(
            self,
            name: str,
    ) -> bool:
        return any(_.name == name for _ in self.nodes)

    def is_valid(
            self,
    ) -> tuple[bool, str | None]:
        """Validate that all referenced nodes exist.

        :return: A tuple of ``(True, None)`` when valid, or
                 ``(False, error_message)`` describing the first problem found.
        """
        if not self._node_exists(self.start):
            return False, f"Cannot find start node {self.start}"
        for edge in self.edges:
            if not self._node_exists(edge.orig):
                return False, f"Cannot find orig node {edge.orig}"
            if not self._node_exists(edge.dest):
                return False, f"Cannot find dest node {edge.dest}"
        return True, None

    def to_node(
            self,
            param: dict[str, Any] | None = None,
            namespace=None,
    ) -> Node:
        """Reconstruct the live node graph from this representation.

        Instantiates every :class:`NodeRepr`, wires edges (sequential and
        conditional), and returns the start node ready for execution.

        :param param: Optional flow-level parameters merged with this flow's own params.
        :param namespace: Optional namespace dict forwarded to
                          :meth:`NodeRepr.to_node`.
        :return: The start :class:`Node` of the reconstructed flow.
        """
        flow_param = (param or {}) | self.param
        nodes = {_.name: _.to_node(flow_param, namespace) for _ in self.nodes}
        for edge in self.edges:
            orig: Node = nodes[edge.orig]
            dest: Node = nodes[edge.dest]
            if edge.action:
                orig - edge.action >> dest
            else:
                orig >> dest
        return nodes[self.start]

    def dump(
            self,
            filename: str,
            **kwargs,
    ) -> None:
        """Serialize this flow representation to a JSON file.

        Supports local and cloud paths (S3, GCS, Azure) via fsspec.

        :param filename: Destination file path.
        :param kwargs: Extra arguments forwarded to ``model_dump_json``.
        """
        kwargs.setdefault("indent", 2)
        json_data = self.model_dump_json(**kwargs)
        filename = os.path.expanduser(filename)
        filesystem = get_filesystem(filename)
        with filesystem.open(
                filename,
                mode="w",
                encoding="UTF-8",
        ) as fp:
            fp.write(json_data)

    @classmethod
    def load(
            cls,
            filename: str,
            **kwargs,
    ) -> Self:
        """Deserialize a flow representation from a JSON file.

        Supports local and cloud paths (S3, GCS, Azure) via fsspec.

        :param filename: Source file path.
        :param kwargs: Extra arguments forwarded to ``model_validate_json``.
        :return: A :class:`FlowRepr` instance.
        """
        filename = os.path.expanduser(filename)
        filesystem = get_filesystem(filename)
        with filesystem.open(
                filename,
                mode="r",
                encoding="UTF-8",
        ) as fp:
            logger.info(f"Loading FlowRepr from {filename}")
            return FlowRepr.model_validate_json(fp.read(), **kwargs)

    @classmethod
    @lru_cache(typed=False)
    def load_cache(
            cls,
            filename: str,
    ) -> Self:
        """Deserialize a flow representation from a JSON file with caching.

        Use ``FlowRepr.load_cache.cache_clear()`` to clear the cache.

        :param filename: Source file path.
        :return: Cached :class:`FlowRepr` instance.
        """
        return cls.load(filename)
