# -*- coding: utf-8 -*-
"""Skills CRUD endpoint tests using httpx against the live server."""

import httpx
import pytest

BASE_URL = "http://127.0.0.1:8000"
KB_NAME = "NorthSea"
TEST_SKILL = "_test_skill_api"


@pytest.fixture
def client():
    with httpx.Client(base_url=BASE_URL) as c:
        yield c


@pytest.fixture
def skill_payload():
    return {
        "frontmatter": {"description": "A test skill", "version": "1.0"},
        "body": "This is the **test** skill body.",
    }


def _ensure_skill(client: httpx.Client, name: str, payload: dict) -> dict:
    """Helper: PUT a skill and return the response JSON."""
    r = client.put(f"/{KB_NAME}/skills/{name}", json=payload)
    assert r.status_code == 200
    return r.json()


def _cleanup(client: httpx.Client, name: str) -> None:
    """Best-effort delete to keep tests idempotent."""
    client.delete(f"/{KB_NAME}/skills/{name}")


# ---------------------------------------------------------------------------
# LIST (GET /{kb_name}/skills)
# ---------------------------------------------------------------------------

class TestListSkills:
    def test_list_returns_200_with_skills_array(self, client):
        r = client.get(f"/{KB_NAME}/skills")
        assert r.status_code == 200
        data = r.json()
        assert "skills" in data
        assert isinstance(data["skills"], list)

    def test_list_entries_have_name_and_description(self, client):
        r = client.get(f"/{KB_NAME}/skills")
        assert r.status_code == 200
        for entry in r.json()["skills"]:
            assert "name" in entry
            assert "description" in entry

    def test_list_includes_created_skill(self, client, skill_payload):
        _cleanup(client, TEST_SKILL)
        _ensure_skill(client, TEST_SKILL, skill_payload)

        r = client.get(f"/{KB_NAME}/skills")
        assert r.status_code == 200
        names = [s["name"] for s in r.json()["skills"]]
        assert TEST_SKILL in names

        _cleanup(client, TEST_SKILL)

    def test_list_returns_description_from_frontmatter(self, client, skill_payload):
        _cleanup(client, TEST_SKILL)
        _ensure_skill(client, TEST_SKILL, skill_payload)

        r = client.get(f"/{KB_NAME}/skills")
        assert r.status_code == 200
        entry = next(s for s in r.json()["skills"] if s["name"] == TEST_SKILL)
        assert entry["description"] == skill_payload["frontmatter"]["description"]

        _cleanup(client, TEST_SKILL)


# ---------------------------------------------------------------------------
# PATCH
# ---------------------------------------------------------------------------

class TestPatchSkill:
    def test_patch_body_only(self, client, skill_payload):
        _cleanup(client, TEST_SKILL)
        _ensure_skill(client, TEST_SKILL, skill_payload)

        r = client.patch(f"/{KB_NAME}/skills/{TEST_SKILL}", json={
            "body": "Updated body only.",
        })
        assert r.status_code == 200
        assert "Updated" in r.json()["message"]

        # Verify body changed but frontmatter preserved
        r = client.get(f"/{KB_NAME}/skills/{TEST_SKILL}")
        assert r.status_code == 200
        data = r.json()
        assert data["body"] == "Updated body only."
        assert data["frontmatter"]["description"] == skill_payload["frontmatter"]["description"]

        _cleanup(client, TEST_SKILL)

    def test_patch_frontmatter_only(self, client, skill_payload):
        _cleanup(client, TEST_SKILL)
        _ensure_skill(client, TEST_SKILL, skill_payload)

        new_fm = {"description": "Patched description", "extra": True}
        r = client.patch(f"/{KB_NAME}/skills/{TEST_SKILL}", json={
            "frontmatter": new_fm,
        })
        assert r.status_code == 200

        # Verify frontmatter changed but body preserved
        r = client.get(f"/{KB_NAME}/skills/{TEST_SKILL}")
        assert r.status_code == 200
        data = r.json()
        assert data["frontmatter"]["description"] == "Patched description"
        assert data["frontmatter"]["extra"] is True
        assert data["body"] == skill_payload["body"]

        _cleanup(client, TEST_SKILL)

    def test_patch_both_fields(self, client, skill_payload):
        _cleanup(client, TEST_SKILL)
        _ensure_skill(client, TEST_SKILL, skill_payload)

        r = client.patch(f"/{KB_NAME}/skills/{TEST_SKILL}", json={
            "frontmatter": {"description": "Both patched"},
            "body": "Both patched body.",
        })
        assert r.status_code == 200

        r = client.get(f"/{KB_NAME}/skills/{TEST_SKILL}")
        data = r.json()
        assert data["frontmatter"]["description"] == "Both patched"
        assert data["body"] == "Both patched body."

        _cleanup(client, TEST_SKILL)

    def test_patch_nonexistent_returns_404(self, client):
        _cleanup(client, "nonexistent_skill_999")
        r = client.patch(f"/{KB_NAME}/skills/nonexistent_skill_999", json={
            "body": "irrelevant",
        })
        assert r.status_code == 404


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------

class TestDeleteSkill:
    def test_delete_existing(self, client, skill_payload):
        _cleanup(client, TEST_SKILL)
        _ensure_skill(client, TEST_SKILL, skill_payload)

        r = client.delete(f"/{KB_NAME}/skills/{TEST_SKILL}")
        assert r.status_code == 200
        assert "Deleted" in r.json()["message"]

        # Verify it's gone
        r = client.get(f"/{KB_NAME}/skills/{TEST_SKILL}")
        assert r.status_code == 404

    def test_delete_nonexistent_returns_404(self, client):
        _cleanup(client, "nonexistent_skill_999")
        r = client.delete(f"/{KB_NAME}/skills/nonexistent_skill_999")
        assert r.status_code == 404

    def test_double_delete_returns_404(self, client, skill_payload):
        _cleanup(client, TEST_SKILL)
        _ensure_skill(client, TEST_SKILL, skill_payload)

        r = client.delete(f"/{KB_NAME}/skills/{TEST_SKILL}")
        assert r.status_code == 200

        r = client.delete(f"/{KB_NAME}/skills/{TEST_SKILL}")
        assert r.status_code == 404


# ---------------------------------------------------------------------------
# Full CRUD lifecycle
# ---------------------------------------------------------------------------

class TestFullSkillCRUD:
    def test_create_read_patch_delete(self, client):
        """End-to-end CRUD lifecycle for a single skill."""
        name = "_test_skill_crud"
        _cleanup(client, name)

        # Create
        payload = {
            "frontmatter": {"description": "CRUD lifecycle"},
            "body": "Initial body.",
        }
        r = client.put(f"/{KB_NAME}/skills/{name}", json=payload)
        assert r.status_code == 200

        # Read
        r = client.get(f"/{KB_NAME}/skills/{name}")
        assert r.status_code == 200
        assert r.json()["body"] == "Initial body."

        # List includes the new skill
        r = client.get(f"/{KB_NAME}/skills")
        assert r.status_code == 200
        names = [s["name"] for s in r.json()["skills"]]
        assert name in names

        # Patch
        r = client.patch(f"/{KB_NAME}/skills/{name}", json={
            "body": "Patched body.",
        })
        assert r.status_code == 200

        # Verify patch persisted
        r = client.get(f"/{KB_NAME}/skills/{name}")
        assert r.status_code == 200
        data = r.json()
        assert data["body"] == "Patched body."
        assert data["frontmatter"]["description"] == "CRUD lifecycle"

        # Delete
        r = client.delete(f"/{KB_NAME}/skills/{name}")
        assert r.status_code == 200

        # Verify gone
        r = client.get(f"/{KB_NAME}/skills/{name}")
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
        r = client.get(f"/{KB_NAME}/skills/{bad_name}")
        assert r.status_code == 422

    @pytest.mark.parametrize("bad_name", ["..", "..secret", "secret..", "foo\\bar"])
    def test_put_traversal_returns_422(self, client, bad_name, skill_payload):
        r = client.put(f"/{KB_NAME}/skills/{bad_name}", json=skill_payload)
        assert r.status_code == 422

    @pytest.mark.parametrize("bad_name", ["..", "..secret", "secret..", "foo\\bar"])
    def test_patch_traversal_returns_422(self, client, bad_name):
        r = client.patch(f"/{KB_NAME}/skills/{bad_name}", json={"body": "x"})
        assert r.status_code == 422

    @pytest.mark.parametrize("bad_name", ["..", "..secret", "secret..", "foo\\bar"])
    def test_delete_traversal_returns_422(self, client, bad_name):
        r = client.delete(f"/{KB_NAME}/skills/{bad_name}")
        assert r.status_code == 422
