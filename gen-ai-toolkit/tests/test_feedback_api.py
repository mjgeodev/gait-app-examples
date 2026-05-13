# -*- coding: utf-8 -*-
"""Feedback CRUD endpoint tests using httpx against the live server."""

import httpx
import pytest

BASE_URL = "http://127.0.0.1:8000"
KB_NAME = "NorthSea"


@pytest.fixture
def client():
    with httpx.Client(base_url=BASE_URL) as c:
        yield c


@pytest.fixture
def feedback_payload():
    return {
        "prompt": "Where is the nearest oil platform?",
        "response": {"answer": "Brent Alpha"},
        "feedback_comment": "Looks correct",
    }


def _create_feedback(client: httpx.Client, payload: dict) -> dict:
    """Helper: create a feedback entry and return the response JSON."""
    r = client.post(f"/{KB_NAME}/feedback", json=payload)
    assert r.status_code == 200
    return r.json()


class TestCreateFeedback:
    def test_create_returns_200(self, client, feedback_payload):
        data = _create_feedback(client, feedback_payload)
        assert data["feedback"]["prompt"] == feedback_payload["prompt"]
        assert data["feedback"]["kb_name"] == KB_NAME
        assert "feedback_id" in data["feedback"]

    def test_create_minimal_payload(self, client):
        payload = {"prompt": "minimal test", "response": {}}
        data = _create_feedback(client, payload)
        assert data["feedback"]["feedback_comment"] is None

    def test_create_missing_prompt_returns_422(self, client):
        r = client.post(f"/{KB_NAME}/feedback", json={"response": {}})
        assert r.status_code == 422


class TestGetFeedbackById:
    def test_get_existing(self, client, feedback_payload):
        created = _create_feedback(client, feedback_payload)
        fid = created["feedback"]["feedback_id"]

        r = client.get(f"/feedback/{fid}")
        assert r.status_code == 200
        data = r.json()
        assert data["feedback"]["feedback_id"] == fid
        assert data["feedback"]["prompt"] == feedback_payload["prompt"]

    def test_get_nonexistent_returns_404(self, client):
        r = client.get("/feedback/nonexistent-id-000")
        assert r.status_code == 404


class TestListFeedbacks:
    def test_list_all(self, client, feedback_payload):
        _create_feedback(client, feedback_payload)

        r = client.get("/feedback")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data["feedbacks"], list)
        assert len(data["feedbacks"]) >= 1

    def test_list_by_kb(self, client, feedback_payload):
        _create_feedback(client, feedback_payload)

        r = client.get(f"/{KB_NAME}/feedback")
        assert r.status_code == 200
        data = r.json()
        assert all(fb["kb_name"] == KB_NAME for fb in data["feedbacks"])

    def test_list_by_unknown_kb_returns_empty(self, client):
        r = client.get("/unknown-kb-999/feedback")
        assert r.status_code == 200
        assert r.json()["feedbacks"] == []


class TestUpdateFeedback:
    def test_patch_updates_fields(self, client, feedback_payload):
        created = _create_feedback(client, feedback_payload)
        fid = created["feedback"]["feedback_id"]

        updated_payload = {
            "prompt": "Updated prompt",
            "response": {"answer": "Updated answer"},
            "feedback_comment": "Revised",
        }
        r = client.patch(f"/feedback/{fid}", json=updated_payload)
        assert r.status_code == 200
        data = r.json()
        assert data["feedback"]["prompt"] == "Updated prompt"
        assert data["feedback"]["response"]["answer"] == "Updated answer"
        assert data["feedback"]["feedback_comment"] == "Revised"
        assert data["feedback"]["feedback_id"] == fid

    def test_patch_preserves_kb_name_and_timestamp(self, client, feedback_payload):
        created = _create_feedback(client, feedback_payload)
        fid = created["feedback"]["feedback_id"]
        original_dt = created["feedback"]["feedback_dt"]
        original_kb = created["feedback"]["kb_name"]

        r = client.patch(f"/feedback/{fid}", json={
            "prompt": "new prompt",
            "response": {},
        })
        assert r.status_code == 200
        data = r.json()
        assert data["feedback"]["kb_name"] == original_kb
        assert data["feedback"]["feedback_dt"].rstrip("Z") == original_dt.rstrip("Z")

    def test_patch_nonexistent_returns_404(self, client):
        r = client.patch("/feedback/nonexistent-id-000", json={
            "prompt": "x",
            "response": {},
        })
        assert r.status_code == 404


class TestDeleteFeedback:
    def test_delete_existing(self, client, feedback_payload):
        created = _create_feedback(client, feedback_payload)
        fid = created["feedback"]["feedback_id"]

        r = client.delete(f"/feedback/{fid}")
        assert r.status_code == 200

        r = client.get(f"/feedback/{fid}")
        assert r.status_code == 404

    def test_delete_nonexistent_returns_404(self, client):
        r = client.delete("/feedback/nonexistent-id-000")
        assert r.status_code == 404

    def test_double_delete_returns_404(self, client, feedback_payload):
        created = _create_feedback(client, feedback_payload)
        fid = created["feedback"]["feedback_id"]

        r = client.delete(f"/feedback/{fid}")
        assert r.status_code == 200

        r = client.delete(f"/feedback/{fid}")
        assert r.status_code == 404


class TestFullCRUDFlow:
    def test_create_read_update_delete(self, client):
        """End-to-end CRUD lifecycle for a single feedback entry."""
        # Create
        payload = {
            "prompt": "lifecycle test",
            "response": {"step": 1},
            "feedback_comment": "initial",
        }
        created = _create_feedback(client, payload)
        fid = created["feedback"]["feedback_id"]

        # Read
        r = client.get(f"/feedback/{fid}")
        assert r.status_code == 200
        assert r.json()["feedback"]["prompt"] == "lifecycle test"

        # Update
        r = client.patch(f"/feedback/{fid}", json={
            "prompt": "updated lifecycle",
            "response": {"step": 2},
            "feedback_comment": "revised",
        })
        assert r.status_code == 200
        assert r.json()["feedback"]["prompt"] == "updated lifecycle"

        # Verify update persisted
        r = client.get(f"/feedback/{fid}")
        assert r.status_code == 200
        assert r.json()["feedback"]["prompt"] == "updated lifecycle"

        # Delete
        r = client.delete(f"/feedback/{fid}")
        assert r.status_code == 200

        # Verify gone
        r = client.get(f"/feedback/{fid}")
        assert r.status_code == 404
