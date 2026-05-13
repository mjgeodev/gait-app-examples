# -*- coding: utf-8 -*-
"""Graphs CRUD endpoint tests using httpx against the live server."""

import httpx
import pytest

BASE_URL = "http://127.0.0.1:8000"
KB_NAME = "NorthSea"
TEST_GRAPH = "_test_graph_api"


@pytest.fixture
def client():
    with httpx.Client(base_url=BASE_URL) as c:
        yield c


@pytest.fixture
def flow_repr_payload():
    return {
        "nodes": [],
        "edges": [],
        "param": {},
        "start": "",
    }


def _ensure_graph(client: httpx.Client, name: str, payload: dict) -> dict:
    """Helper: PUT a graph and return the response JSON."""
    r = client.put(f"/{KB_NAME}/graphs/{name}", json=payload)
    assert r.status_code == 200
    return r.json()


def _cleanup(client: httpx.Client, name: str) -> None:
    """Best-effort delete to keep tests idempotent."""
    client.delete(f"/{KB_NAME}/graphs/{name}")


# ---------------------------------------------------------------------------
# PATCH
# ---------------------------------------------------------------------------

class TestPatchGraph:
    def test_patch_flow_repr(self, client, flow_repr_payload):
        _cleanup(client, TEST_GRAPH)
        _ensure_graph(client, TEST_GRAPH, flow_repr_payload)

        new_flow = {
            "nodes": [],
            "edges": [],
            "param": {"patched": True},
            "start": "patched_start",
        }
        r = client.patch(f"/{KB_NAME}/graphs/{TEST_GRAPH}", json={
            "flow_repr": new_flow,
        })
        assert r.status_code == 200
        assert "Updated" in r.json()["message"]

        # Verify the graph was updated
        r = client.get(f"/{KB_NAME}/graphs/{TEST_GRAPH}")
        assert r.status_code == 200
        data = r.json()
        assert data["flow_repr"]["param"]["patched"] is True
        assert data["flow_repr"]["start"] == "patched_start"

        _cleanup(client, TEST_GRAPH)

    def test_patch_no_fields_preserves_existing(self, client, flow_repr_payload):
        _cleanup(client, TEST_GRAPH)
        _ensure_graph(client, TEST_GRAPH, flow_repr_payload)

        # Patch with no flow_repr — existing should be preserved
        r = client.patch(f"/{KB_NAME}/graphs/{TEST_GRAPH}", json={})
        assert r.status_code == 200

        r = client.get(f"/{KB_NAME}/graphs/{TEST_GRAPH}")
        assert r.status_code == 200
        data = r.json()
        assert data["flow_repr"]["start"] == flow_repr_payload["start"]

        _cleanup(client, TEST_GRAPH)

    def test_patch_nonexistent_returns_404(self, client):
        _cleanup(client, "nonexistent_graph_999")
        r = client.patch(f"/{KB_NAME}/graphs/nonexistent_graph_999", json={
            "flow_repr": {"nodes": [], "edges": [], "param": {}, "start": ""},
        })
        assert r.status_code == 404


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------

class TestDeleteGraph:
    def test_delete_existing(self, client, flow_repr_payload):
        _cleanup(client, TEST_GRAPH)
        _ensure_graph(client, TEST_GRAPH, flow_repr_payload)

        r = client.delete(f"/{KB_NAME}/graphs/{TEST_GRAPH}")
        assert r.status_code == 200
        assert "Deleted" in r.json()["message"]

        # Verify it's gone
        r = client.get(f"/{KB_NAME}/graphs/{TEST_GRAPH}")
        assert r.status_code == 404

    def test_delete_nonexistent_returns_404(self, client):
        _cleanup(client, "nonexistent_graph_999")
        r = client.delete(f"/{KB_NAME}/graphs/nonexistent_graph_999")
        assert r.status_code == 404

    def test_double_delete_returns_404(self, client, flow_repr_payload):
        _cleanup(client, TEST_GRAPH)
        _ensure_graph(client, TEST_GRAPH, flow_repr_payload)

        r = client.delete(f"/{KB_NAME}/graphs/{TEST_GRAPH}")
        assert r.status_code == 200

        r = client.delete(f"/{KB_NAME}/graphs/{TEST_GRAPH}")
        assert r.status_code == 404


# ---------------------------------------------------------------------------
# Full CRUD lifecycle
# ---------------------------------------------------------------------------

class TestFullGraphCRUD:
    def test_create_read_patch_delete(self, client):
        """End-to-end CRUD lifecycle for a single graph."""
        name = "_test_graph_crud"
        _cleanup(client, name)

        # Create
        payload = {
            "nodes": [],
            "edges": [],
            "param": {"version": 1},
            "start": "init",
        }
        r = client.put(f"/{KB_NAME}/graphs/{name}", json=payload)
        assert r.status_code == 200

        # Read
        r = client.get(f"/{KB_NAME}/graphs/{name}")
        assert r.status_code == 200
        assert r.json()["flow_repr"]["start"] == "init"

        # List includes the new graph
        r = client.get(f"/{KB_NAME}/graphs")
        assert r.status_code == 200
        assert name in r.json()["names"]

        # Patch
        r = client.patch(f"/{KB_NAME}/graphs/{name}", json={
            "flow_repr": {
                "nodes": [],
                "edges": [],
                "param": {"version": 2},
                "start": "patched",
            },
        })
        assert r.status_code == 200

        # Verify patch persisted
        r = client.get(f"/{KB_NAME}/graphs/{name}")
        assert r.status_code == 200
        data = r.json()
        assert data["flow_repr"]["start"] == "patched"
        assert data["flow_repr"]["param"]["version"] == 2

        # Delete
        r = client.delete(f"/{KB_NAME}/graphs/{name}")
        assert r.status_code == 200

        # Verify gone
        r = client.get(f"/{KB_NAME}/graphs/{name}")
        assert r.status_code == 404


# ---------------------------------------------------------------------------
# Traversal name → 422
# ---------------------------------------------------------------------------

class TestTraversalNameReturns422:
    """Verify that path-traversal names are rejected with 422 on every mutating verb.

    Names containing ``/`` (e.g. ``../etc``, ``foo/bar``) are NOT valid
    single-segment path parameters and would be routed as extra segments
    (returning 404 from the router), so we test single-segment values that
    exercise ``_validate_name`` instead.
    """

    @pytest.mark.parametrize("bad_name", ["..", "..secret", "secret..", "foo\\bar"])
    def test_get_traversal_returns_422(self, client, bad_name):
        r = client.get(f"/{KB_NAME}/graphs/{bad_name}")
        assert r.status_code == 422

    @pytest.mark.parametrize("bad_name", ["..", "..secret", "secret..", "foo\\bar"])
    def test_put_traversal_returns_422(self, client, bad_name, flow_repr_payload):
        r = client.put(f"/{KB_NAME}/graphs/{bad_name}", json=flow_repr_payload)
        assert r.status_code == 422

    @pytest.mark.parametrize("bad_name", ["..", "..secret", "secret..", "foo\\bar"])
    def test_patch_traversal_returns_422(self, client, bad_name):
        r = client.patch(f"/{KB_NAME}/graphs/{bad_name}", json={"flow_repr": {"nodes": [], "edges": [], "param": {}, "start": ""}})
        assert r.status_code == 422

    @pytest.mark.parametrize("bad_name", ["..", "..secret", "secret..", "foo\\bar"])
    def test_delete_traversal_returns_422(self, client, bad_name):
        r = client.delete(f"/{KB_NAME}/graphs/{bad_name}")
        assert r.status_code == 422
