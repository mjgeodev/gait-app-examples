# -*- coding: utf-8 -*-
"""Unit tests for Graphs._validate_name path-traversal protection and concurrent access."""

import json
from concurrent.futures import ThreadPoolExecutor, as_completed

import pytest

from gait import Graph
from gait.flow.flow_repr import FlowRepr
from gait.graphs import Graphs


def _write_graph(path, name):
    """Write a minimal graph.json under path/name/."""
    graph_dir = path / name
    graph_dir.mkdir(parents=True, exist_ok=True)
    flow = {"nodes": [], "edges": [], "param": {}, "start": ""}
    (graph_dir / "graph.json").write_text(json.dumps(flow))


@pytest.fixture
def tmp_graphs(tmp_path, monkeypatch):
    """Return a Graphs instance backed by a temp directory with one graph.

    GAIT_HOME is pointed at *tmp_path* so the fallback ``_graphs_home``
    cannot pick up graphs from the real user home directory.
    """
    monkeypatch.setenv("GAIT_HOME", str(tmp_path))
    graphs_dir = tmp_path / "graphs"
    graphs_dir.mkdir()
    _write_graph(graphs_dir, "my_graph")
    return Graphs.load(str(tmp_path))


class TestValidateName:
    """Direct tests for Graphs._validate_name."""

    @pytest.mark.parametrize("bad_name", [
        "..",
        "../etc",
        "foo/..",
        "foo/bar",
        "foo\\bar",
        "..secret",
        "secret..",
        "",
        "a\x00b",
    ])
    def test_rejects_traversal_names(self, bad_name):
        with pytest.raises(ValueError):
            Graphs._validate_name(bad_name)

    @pytest.mark.parametrize("good_name", [
        "my_graph",
        "my-graph",
        "graph.v2",
        "CamelCase",
        "123",
        ".hidden",
    ])
    def test_accepts_valid_names(self, good_name):
        Graphs._validate_name(good_name)  # should not raise


class TestGetitemValidation:
    def test_getitem_rejects_traversal(self, tmp_graphs):
        with pytest.raises(ValueError, match="path separator"):
            _ = tmp_graphs["../etc"]

    def test_getitem_works_for_valid(self, tmp_graphs):
        graph = tmp_graphs["my_graph"]
        assert graph.name == "my_graph"

    def test_getitem_no_graphs_path_raises_keyerror(self):
        """Getting a graph not in cache when no path is configured raises KeyError."""
        flow_repr = FlowRepr(nodes=[], edges=[], param={}, start="")
        graphs = Graphs(graphs={"cached": Graph(name="cached", flow_repr=flow_repr)})
        with pytest.raises(KeyError):
            _ = graphs["missing"]

    def test_getitem_cached_without_path_works(self):
        """A cached graph is returned even when no path is configured."""
        flow_repr = FlowRepr(nodes=[], edges=[], param={}, start="")
        graph = Graph(name="cached", flow_repr=flow_repr)
        graphs = Graphs(graphs={"cached": graph})
        assert graphs["cached"].name == "cached"


class TestSetitemValidation:
    def test_setitem_rejects_traversal(self, tmp_graphs):
        graph = Graph(name="x", flow_repr=FlowRepr(nodes=[], edges=[], param={}, start=""))
        with pytest.raises(ValueError, match="path separator"):
            tmp_graphs["../escape"] = graph

    def test_setitem_works_for_valid(self, tmp_graphs):
        flow_repr = FlowRepr(nodes=[], edges=[], param={}, start="")
        graph = Graph(name="new_graph", flow_repr=flow_repr)
        tmp_graphs["new_graph"] = graph
        assert tmp_graphs["new_graph"].name == "new_graph"


class TestDelitemValidation:
    def test_delitem_rejects_traversal(self, tmp_graphs):
        with pytest.raises(ValueError, match="path separator"):
            del tmp_graphs["../etc"]

    def test_delitem_rejects_dotdot(self, tmp_graphs):
        with pytest.raises(ValueError, match="dot-segment"):
            del tmp_graphs[".."]

    def test_delitem_existing(self, tmp_graphs):
        assert "my_graph" in tmp_graphs
        del tmp_graphs["my_graph"]
        assert "my_graph" not in tmp_graphs

    def test_delitem_nonexistent_raises(self, tmp_graphs):
        with pytest.raises(FileNotFoundError):
            del tmp_graphs["no_such_graph"]

    def test_delitem_no_graphs_path_raises(self):
        """Deleting from a Graphs instance with no primary path gives a clear error."""
        flow_repr = FlowRepr(nodes=[], edges=[], param={}, start="")
        graphs = Graphs(graphs={"cached": Graph(name="cached", flow_repr=flow_repr)})
        with pytest.raises(FileNotFoundError, match="no primary graphs path configured"):
            del graphs["cached"]

    def test_delitem_dir_without_graph_json_raises(self, tmp_path, monkeypatch):
        """A subdirectory that lacks graph.json must not be deletable."""
        monkeypatch.setenv("GAIT_HOME", str(tmp_path))
        graphs_dir = tmp_path / "graphs"
        graphs_dir.mkdir()

        # Create a plain directory (no graph.json inside)
        (graphs_dir / "not_a_graph").mkdir()

        graphs = Graphs.load(str(tmp_path))
        with pytest.raises(FileNotFoundError):
            del graphs["not_a_graph"]

        # The directory must still exist
        assert (graphs_dir / "not_a_graph").is_dir()

    def test_delitem_fallback_only_graph_raises(self, tmp_path, monkeypatch):
        """A graph that exists only under _graphs_home must not be deletable."""
        monkeypatch.setenv("GAIT_HOME", str(tmp_path))

        # Primary graphs path with no graphs
        primary = tmp_path / "kb" / "graphs"
        primary.mkdir(parents=True)

        # Fallback (_graphs_home) has the graph
        _write_graph(tmp_path / "graphs", "home_only")

        graphs = Graphs.load(str(tmp_path / "kb"))

        # The graph is visible (loaded from fallback)
        assert graphs["home_only"].name == "home_only"

        # But deletion must fail — it doesn't live under the primary path
        with pytest.raises(FileNotFoundError):
            del graphs["home_only"]

        # The graph is still accessible from the fallback after the failed delete
        graphs._graphs.pop("home_only", None)  # clear cache
        assert graphs["home_only"].name == "home_only"


class TestConcurrentAccess:
    """Verify that concurrent __getitem__ calls don't corrupt the cache."""

    def test_concurrent_getitem_same_key(self, tmp_path, monkeypatch):
        """Many threads loading the same uncached graph should all get a valid result."""
        monkeypatch.setenv("GAIT_HOME", str(tmp_path))
        graphs_dir = tmp_path / "graphs"
        graphs_dir.mkdir()
        _write_graph(graphs_dir, "shared")

        graphs = Graphs.load(str(tmp_path))

        errors: list[Exception] = []
        results: list[Graph] = []

        def _load():
            return graphs["shared"]

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(_load) for _ in range(20)]
            for f in as_completed(futures):
                try:
                    results.append(f.result())
                except Exception as exc:
                    errors.append(exc)

        assert not errors, f"Unexpected errors: {errors}"
        assert all(g.name == "shared" for g in results)
        # Exactly one instance should end up in the cache —
        # every returned object must be the same cached Graph.
        assert "shared" in graphs._graphs
        assert all(r is results[0] for r in results)
        assert results[0] is graphs._graphs["shared"]

    def test_concurrent_getitem_different_keys(self, tmp_path, monkeypatch):
        """Threads loading different graphs concurrently must not interfere."""
        monkeypatch.setenv("GAIT_HOME", str(tmp_path))
        graphs_dir = tmp_path / "graphs"
        graphs_dir.mkdir()
        names = [f"graph_{i}" for i in range(10)]
        for name in names:
            _write_graph(graphs_dir, name)

        graphs = Graphs.load(str(tmp_path))

        errors: list[Exception] = []
        results: dict[str, Graph] = {}

        def _load(n):
            return n, graphs[n]

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(_load, n) for n in names]
            for f in as_completed(futures):
                try:
                    n, g = f.result()
                    results[n] = g
                except Exception as exc:
                    errors.append(exc)

        assert not errors, f"Unexpected errors: {errors}"
        assert set(results.keys()) == set(names)
        for n, g in results.items():
            assert g.name == n
