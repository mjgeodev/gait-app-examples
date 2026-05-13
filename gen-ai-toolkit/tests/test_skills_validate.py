# -*- coding: utf-8 -*-
"""Unit tests for Skills._validate_name path-traversal protection and concurrent access."""

from concurrent.futures import ThreadPoolExecutor, as_completed

import pytest

from gait import Skill
from gait.skills import Skills


@pytest.fixture
def tmp_skills(tmp_path, monkeypatch):
    """Return a Skills instance backed by a temp directory with one skill.

    GAIT_HOME is pointed at *tmp_path* so the fallback ``_skills_home``
    cannot pick up skills from the real user home directory.
    """
    monkeypatch.setenv("GAIT_HOME", str(tmp_path))
    skill_dir = tmp_path / "skills" / "my_skill"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text("---\ndescription: test\n---\nBody text.")
    return Skills.load(str(tmp_path))


class TestValidateName:
    """Direct tests for Skills._validate_name."""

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
            Skills._validate_name(bad_name)

    @pytest.mark.parametrize("good_name", [
        "my_skill",
        "my-skill",
        "skill.v2",
        "CamelCase",
        "123",
        ".hidden",
    ])
    def test_accepts_valid_names(self, good_name):
        Skills._validate_name(good_name)  # should not raise


class TestGetitemValidation:
    def test_getitem_rejects_traversal(self, tmp_skills):
        with pytest.raises(ValueError, match="path separator"):
            _ = tmp_skills["../etc"]

    def test_getitem_works_for_valid(self, tmp_skills):
        skill = tmp_skills["my_skill"]
        assert skill.body.strip() == "Body text."

    def test_getitem_no_skills_path_raises_keyerror(self):
        """Getting a skill not in cache when no path is configured raises KeyError."""
        skills = Skills(skills={"cached": Skill(name="cached", body="x")})
        with pytest.raises(KeyError):
            _ = skills["missing"]

    def test_getitem_cached_without_path_works(self):
        """A cached skill is returned even when no path is configured."""
        skill = Skill(name="cached", body="body")
        skills = Skills(skills={"cached": skill})
        assert skills["cached"].body == "body"


class TestSetitemValidation:
    def test_setitem_rejects_traversal(self, tmp_skills):
        skill = Skill(name="x", frontmatter={}, body="test")
        with pytest.raises(ValueError, match="path separator"):
            tmp_skills["../escape"] = skill

    def test_setitem_works_for_valid(self, tmp_skills):
        skill = Skill(name="new_skill", frontmatter={"k": "v"}, body="new body")
        tmp_skills["new_skill"] = skill
        assert tmp_skills["new_skill"].body == "new body"


class TestDelitemValidation:
    def test_delitem_rejects_traversal(self, tmp_skills):
        with pytest.raises(ValueError, match="path separator"):
            del tmp_skills["../etc"]

    def test_delitem_rejects_dotdot(self, tmp_skills):
        with pytest.raises(ValueError, match="dot-segment"):
            del tmp_skills[".."]

    def test_delitem_existing(self, tmp_skills):
        assert "my_skill" in tmp_skills
        del tmp_skills["my_skill"]
        assert "my_skill" not in tmp_skills

    def test_delitem_nonexistent_raises(self, tmp_skills):
        with pytest.raises(FileNotFoundError):
            del tmp_skills["no_such_skill"]

    def test_delitem_no_skills_path_raises(self):
        """Deleting from a Skills instance with no primary path gives a clear error."""
        skills = Skills(skills={"cached": Skill(name="cached", body="x")})
        with pytest.raises(FileNotFoundError, match="no primary skills path configured"):
            del skills["cached"]

    def test_delitem_dir_without_skill_md_raises(self, tmp_path, monkeypatch):
        """A subdirectory that lacks SKILL.md must not be deletable."""
        monkeypatch.setenv("GAIT_HOME", str(tmp_path))
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()

        # Create a plain directory (no SKILL.md inside)
        (skills_dir / "not_a_skill").mkdir()

        skills = Skills.load(str(tmp_path))
        with pytest.raises(FileNotFoundError):
            del skills["not_a_skill"]

        # The directory must still exist
        assert (skills_dir / "not_a_skill").is_dir()

    def test_delitem_fallback_only_skill_raises(self, tmp_path, monkeypatch):
        """A skill that exists only under _skills_home must not be deletable."""
        monkeypatch.setenv("GAIT_HOME", str(tmp_path))

        # Primary skills path with no skills
        primary = tmp_path / "kb" / "skills"
        primary.mkdir(parents=True)

        # Fallback (_skills_home) has the skill
        home_skill = tmp_path / "skills" / "home_only"
        home_skill.mkdir(parents=True)
        (home_skill / "SKILL.md").write_text("---\ndescription: fallback\n---\nFallback body.")

        skills = Skills.load(str(tmp_path / "kb"))

        # The skill is visible (loaded from fallback)
        assert "Fallback body." in skills["home_only"].body

        # But deletion must fail — it doesn't live under the primary path
        with pytest.raises(FileNotFoundError):
            del skills["home_only"]

        # The skill is still accessible from the fallback after the failed delete
        skills._skills.pop("home_only", None)  # clear cache
        assert "Fallback body." in skills["home_only"].body


def _write_skill(path, name, body="Body text."):
    """Write a minimal SKILL.md under path/name/."""
    skill_dir = path / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(f"---\ndescription: test\n---\n{body}")


class TestConcurrentAccess:
    """Verify that concurrent __getitem__ calls don't corrupt the cache."""

    def test_concurrent_getitem_same_key(self, tmp_path, monkeypatch):
        """Many threads loading the same uncached skill should all get a valid result."""
        monkeypatch.setenv("GAIT_HOME", str(tmp_path))
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        _write_skill(skills_dir, "shared")

        skills = Skills.load(str(tmp_path))

        errors: list[Exception] = []
        results: list[Skill] = []

        def _load():
            return skills["shared"]

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(_load) for _ in range(20)]
            for f in as_completed(futures):
                try:
                    results.append(f.result())
                except Exception as exc:
                    errors.append(exc)

        assert not errors, f"Unexpected errors: {errors}"
        assert all(s.body.strip() == "Body text." for s in results)
        # Exactly one instance should end up in the cache —
        # every returned object must be the same cached Skill.
        assert "shared" in skills._skills
        assert all(r is results[0] for r in results)
        assert results[0] is skills._skills["shared"]

    def test_concurrent_getitem_different_keys(self, tmp_path, monkeypatch):
        """Threads loading different skills concurrently must not interfere."""
        monkeypatch.setenv("GAIT_HOME", str(tmp_path))
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        names = [f"skill_{i}" for i in range(10)]
        for name in names:
            _write_skill(skills_dir, name, body=f"Body {name}")

        skills = Skills.load(str(tmp_path))

        errors: list[Exception] = []
        results: dict[str, Skill] = {}

        def _load(n):
            return n, skills[n]

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(_load, n) for n in names]
            for f in as_completed(futures):
                try:
                    n, s = f.result()
                    results[n] = s
                except Exception as exc:
                    errors.append(exc)

        assert not errors, f"Unexpected errors: {errors}"
        assert set(results.keys()) == set(names)
        for n, s in results.items():
            assert f"Body {n}" in s.body
