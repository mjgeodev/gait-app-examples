"""Manager for a collection of GAIT graphs."""

from __future__ import annotations

import logging
import os
import threading
from contextlib import suppress
from functools import lru_cache

from .graph import Graph
from .utils import get_filesystem

logger = logging.getLogger(__name__)


class Graphs:
    """Manage a dictionary of :class:`Graph` instances loaded by name.

    :param graphs: Pre-loaded graphs keyed by name.
    :param graphs_path: Primary path for graph discovery and persistence.
    :param graphs_home: Fallback path for graph discovery (typically ``$GAIT_HOME/graphs``).
    """

    def __init__(
        self,
        graphs: dict[str, Graph] | None = None,
        graphs_path: str | None = None,
        graphs_home: str | None = None,
    ) -> None:
        self._graphs: dict[str, Graph] = graphs or {}
        self._graphs_path: str | None = graphs_path
        self._graphs_home: str | None = graphs_home
        self._names: list[str] | None = None
        self._lock = threading.Lock()

    @classmethod
    def load(
        cls,
        kb_path: str,
    ) -> "Graphs":
        """Load graphs from the given knowledge-base path.

        Graphs are resolved from a ``graphs`` subdirectory under *kb_path*,
        with a fallback to ``$GAIT_HOME/graphs`` when a graph is not found
        at the primary location.

        :param kb_path: Knowledge base root path (a ``graphs`` subdirectory
            is appended automatically when present).
        :return: A Graphs instance.
        :rtype: Graphs
        """
        gait_home = os.path.expanduser(os.getenv("GAIT_HOME", "~"))
        graphs_home = os.path.join(gait_home, "graphs")

        graphs_path = os.path.expanduser(kb_path)

        fs = get_filesystem(graphs_path)
        if not graphs_path.endswith("graphs"):
            candidate = f"{graphs_path}{fs.sep}graphs"
            if fs.isdir(candidate):
                graphs_path = candidate

        # logger.info(f"Loading graphs from {graphs_path} or {graphs_home}")
        return cls(
            graphs_path=graphs_path,
            graphs_home=graphs_home,
        )

    @classmethod
    @lru_cache(maxsize=8)
    def load_cache(
        cls,
        kb_path: str,
    ) -> "Graphs":
        """Load graphs with caching.

        Cached across calls for the same *kb_path*.
        Use ``Graphs.load_cache.cache_clear()`` to clear the cache.

        :param kb_path: Knowledge base root path.
        :return: Cached Graphs instance.
        :rtype: Graphs
        """
        return cls.load(kb_path)

    @staticmethod
    def _folder_names(
        base_path: str,
    ) -> set[str]:
        """Return folder names under *base_path* that contain a graph.json."""
        fs = get_filesystem(base_path)
        names: set[str] = set()
        with suppress(FileNotFoundError):
            for entry in fs.ls(base_path, detail=True):
                if entry.get("type") == "directory":
                    path = entry["name"]
                    folder = path.rsplit(fs.sep, 1)[-1]
                    try:
                        Graphs._validate_name(folder)
                    except ValueError:
                        continue
                    graph_json = f"{path}{fs.sep}{Graph.FILENAME}"
                    if fs.exists(graph_json):
                        names.add(folder)
        return names

    @property
    def names(
        self,
    ) -> list[str]:
        """Return the names of all available graphs.

        When created via :meth:`load`, discovers graph folder names under
        both ``{graphs_path}`` and ``$GAIT_HOME/graphs`` (union).
        Otherwise returns the keys of the pre-loaded graphs dict.
        Invalidated when ``__setitem__`` adds a new graph.

        :return: Sorted list of graph names.
        :rtype: list[str]
        """
        if self._names is None:
            if self._graphs_path is not None:
                found = self._folder_names(self._graphs_path)
                if self._graphs_home and self._graphs_home != self._graphs_path:
                    found |= self._folder_names(self._graphs_home)
                with self._lock:
                    if self._names is None:
                        self._names = sorted(found)
            else:
                with self._lock:
                    if self._names is None:
                        self._names = sorted(self._graphs.keys())
        return self._names

    @staticmethod
    def _validate_name(name: str) -> None:
        """Reject graph names that could escape the graphs directory.

        :param name: Graph folder name to validate.
        :raises ValueError: If the name contains path separators,
            dot-segments, or null bytes.
        """
        if not name or "\0" in name:
            raise ValueError(f"Invalid graph name: {name!r}")
        if "/" in name or "\\" in name or os.sep in name:
            raise ValueError(f"Graph name must not contain path separators: {name!r}")
        if name in (".", "..") or name.startswith("..") or name.endswith(".."):
            raise ValueError(f"Graph name must not contain dot-segments: {name!r}")

    def __getitem__(
        self,
        name: str,
    ) -> Graph:
        """Get a graph by name, loading it on first access.

        When created via :meth:`load`, looks for
        ``{graphs_path}/{name}/graph.json`` first.  If that file does not
        exist, falls back to ``$GAIT_HOME/graphs/{name}/graph.json``.

        :param name: Graph folder name.
        :return: The Graph instance.
        :raises FileNotFoundError: If the graph.json file is not found
            at either location.
        :raises KeyError: If no paths are configured and the graph
            was not pre-loaded.
        :raises ValueError: If the name contains path traversal characters.
        """
        self._validate_name(name)

        # Fast path: cache hit (lock held briefly).
        with self._lock:
            if name in self._graphs:
                return self._graphs[name]
            if self._graphs_path is None:
                raise KeyError(name)

        # Slow path: disk I/O without holding the lock.
        graph = None
        fs = get_filesystem(self._graphs_path)
        graph_dir = f"{self._graphs_path}{fs.sep}{name}"
        with suppress(FileNotFoundError):
            graph = Graph.load(graph_dir)

        # Fallback to GAIT_HOME/graphs
        if graph is None and self._graphs_home and self._graphs_home != self._graphs_path:
            fs_home = get_filesystem(self._graphs_home)
            fallback_dir = f"{self._graphs_home}{fs_home.sep}{name}"
            with suppress(FileNotFoundError):
                graph = Graph.load(fallback_dir)

        if graph is None:
            raise FileNotFoundError(
                f"{Graph.FILENAME} not found for '{name}' in " f"'{self._graphs_path}' or '{self._graphs_home}'"
            )

        # Double-check: another thread may have loaded it while we were reading.
        with self._lock:
            if name in self._graphs:
                return self._graphs[name]
            self._graphs[name] = graph
            return graph

    def __setitem__(
        self,
        name: str,
        graph: Graph,
    ) -> None:
        """Store a graph, persisting to disk when a graphs path is set.

        :param name: Graph folder name.
        :param graph: The Graph instance to store.
        :raises ValueError: If the name contains path traversal characters.
        """
        self._validate_name(name)
        with self._lock:
            if self._graphs_path is not None:
                fs = get_filesystem(self._graphs_path)
                graph_dir = f"{self._graphs_path}{fs.sep}{name}"
                graph.dump(graph_dir)
            self._graphs[name] = graph
            self._names = None

    def __delitem__(
        self,
        name: str,
    ) -> None:
        """Remove a graph by name from the primary graphs path.

        Only graphs that reside on disk under ``_graphs_path`` can be
        deleted.  Graphs that exist only in the ``_graphs_home`` fallback
        (even if cached in memory via ``__getitem__``) cannot be removed
        and will raise :class:`FileNotFoundError`.

        :param name: Graph folder name.
        :raises FileNotFoundError: If the graph does not exist under
            the primary graphs path, or no primary path is configured.
        :raises ValueError: If the name contains path traversal characters.
        """
        self._validate_name(name)
        with self._lock:
            if self._graphs_path is None:
                raise FileNotFoundError(f"Cannot delete graph '{name}': no primary graphs path configured")

            fs = get_filesystem(self._graphs_path)
            graph_dir = f"{self._graphs_path}{fs.sep}{name}"
            graph_json = f"{graph_dir}{fs.sep}{Graph.FILENAME}"

            if not fs.exists(graph_json):
                raise FileNotFoundError(f"Graph '{name}' not found in '{self._graphs_path}'")

            fs.rm(graph_dir, recursive=True)
            self._graphs.pop(name, None)
            self._names = None

    def __contains__(
        self,
        name: str,
    ) -> bool:
        """Check if a graph is available (loaded or on disk).

        :param name: Graph name.
        :return: True if the graph exists.
        """
        if name in self._graphs:
            return True
        return name in self.names

    def __len__(
        self,
    ) -> int:
        return len(self._graphs)

    def __repr__(
        self,
    ) -> str:
        return f"Graphs(path={self._graphs_path!r}, loaded={list(self._graphs)})"
