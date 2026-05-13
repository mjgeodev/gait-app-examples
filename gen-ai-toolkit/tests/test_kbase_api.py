# -*- coding: utf-8 -*-
"""KBase CRUD endpoint tests using httpx against the live server."""

import httpx
import pytest

BASE_URL = "http://127.0.0.1:8000"
TEST_KB = {"kb_name": "TestKB", "kb_path": "/tmp/test-kb"}


@pytest.fixture
def client():
    with httpx.Client(base_url=BASE_URL) as c:
        yield c


def _cleanup(client: httpx.Client, kb_name: str) -> None:
    """Best-effort delete to keep tests idempotent."""
    client.delete(f"/kbase/{kb_name}")


class TestListKBase:
    def test_list_returns_200(self, client):
        r = client.get("/kbase")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)

    def test_list_contains_known_kb(self, client):
        r = client.get("/kbase")
        names = [kb["kb_name"] for kb in r.json()]
        assert "NorthSea" in names


class TestPutKBase:
    def test_put_creates_entry(self, client):
        _cleanup(client, TEST_KB["kb_name"])
        r = client.put("/kbase", json=TEST_KB)
        assert r.status_code == 200
        assert "Added" in r.json()["message"]

        # Verify it appears in the list
        r = client.get("/kbase")
        names = [kb["kb_name"] for kb in r.json()]
        assert TEST_KB["kb_name"] in names

        _cleanup(client, TEST_KB["kb_name"])

    def test_put_updates_existing(self, client):
        _cleanup(client, TEST_KB["kb_name"])
        client.put("/kbase", json=TEST_KB)

        updated = {"kb_name": TEST_KB["kb_name"], "kb_path": "/tmp/updated-path"}
        r = client.put("/kbase", json=updated)
        assert r.status_code == 200

        r = client.get("/kbase")
        entry = next(kb for kb in r.json() if kb["kb_name"] == TEST_KB["kb_name"])
        assert entry["kb_path"] == "/tmp/updated-path"

        _cleanup(client, TEST_KB["kb_name"])

    @pytest.mark.parametrize("bad_path", [
        "/tmp/../etc",
        "/tmp/kb/../../etc/passwd",
        "../secret",
    ])
    def test_put_traversal_path_returns_400(self, client, bad_path):
        r = client.put("/kbase", json={"kb_name": "TraversalTest", "kb_path": bad_path})
        assert r.status_code == 400
        assert ".." in r.json()["detail"]

    def test_put_missing_fields_returns_422(self, client):
        r = client.put("/kbase", json={"kb_name": "Incomplete"})
        assert r.status_code == 422

    def test_put_empty_body_returns_422(self, client):
        r = client.put("/kbase", json={})
        assert r.status_code == 422


class TestDeleteKBase:
    def test_delete_existing(self, client):
        client.put("/kbase", json=TEST_KB)

        r = client.delete(f"/kbase/{TEST_KB['kb_name']}")
        assert r.status_code == 200
        assert "Removed" in r.json()["message"]

        # Verify it's gone
        r = client.get("/kbase")
        names = [kb["kb_name"] for kb in r.json()]
        assert TEST_KB["kb_name"] not in names

    def test_delete_nonexistent_returns_404(self, client):
        r = client.delete("/kbase/nonexistent-kb-999")
        assert r.status_code == 404

    def test_double_delete_returns_404(self, client):
        client.put("/kbase", json=TEST_KB)

        r = client.delete(f"/kbase/{TEST_KB['kb_name']}")
        assert r.status_code == 200

        r = client.delete(f"/kbase/{TEST_KB['kb_name']}")
        assert r.status_code == 404


class TestFullCRUDFlow:
    def test_create_list_update_delete(self, client):
        """End-to-end CRUD lifecycle for a single KB entry."""
        kb = {"kb_name": "CRUDTest", "kb_path": "/tmp/crud-test"}
        _cleanup(client, kb["kb_name"])

        # Create
        r = client.put("/kbase", json=kb)
        assert r.status_code == 200

        # List and verify present
        r = client.get("/kbase")
        assert r.status_code == 200
        entry = next(k for k in r.json() if k["kb_name"] == kb["kb_name"])
        assert entry["kb_path"] == kb["kb_path"]

        # Update
        updated = {"kb_name": kb["kb_name"], "kb_path": "/tmp/crud-updated"}
        r = client.put("/kbase", json=updated)
        assert r.status_code == 200

        # Verify update persisted
        r = client.get("/kbase")
        entry = next(k for k in r.json() if k["kb_name"] == kb["kb_name"])
        assert entry["kb_path"] == "/tmp/crud-updated"

        # Delete
        r = client.delete(f"/kbase/{kb['kb_name']}")
        assert r.status_code == 200

        # Verify gone
        r = client.get("/kbase")
        names = [k["kb_name"] for k in r.json()]
        assert kb["kb_name"] not in names
