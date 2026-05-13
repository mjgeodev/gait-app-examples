"""Manager for a collection of GAIT skills."""

from __future__ import annotations

import logging
import os
import threading
from contextlib import suppress
from functools import lru_cache

from .skill import Skill
from .utils import get_filesystem

logger = logging.getLogger(__name__)


class Skills:
    """Manage a dictionary of :class:`Skill` instances loaded by name.

    :param skills: Pre-loaded skills keyed by name.
    :param skills_path: Primary path for skill discovery and persistence.
    :param skills_home: Fallback path for skill discovery (typically ``$GAIT_HOME/skills``).
    """

    def __init__(
        self,
        skills: dict[str, Skill] | None = None,
        skills_path: str | None = None,
        skills_home: str | None = None,
    ) -> None:
        self._skills: dict[str, Skill] = skills or {}
        self._skills_path: str | None = skills_path
        self._skills_home: str | None = skills_home
        self._names: list[str] | None = None
        self._lock = threading.Lock()

    @classmethod
    def load(
        cls,
        kb_path: str,
    ) -> "Skills":
        """Load skills from the given knowledge-base path.

        Skills are resolved from a ``skills`` subdirectory under *kb_path*,
        with a fallback to ``$GAIT_HOME/skills`` when a skill is not found
        at the primary location.

        :param kb_path: Knowledge base root path (a ``skills`` subdirectory
            is appended automatically when present).
        :return: A Skills instance.
        :rtype: Skills
        """
        gait_home = os.path.expanduser(os.getenv("GAIT_HOME", "~"))
        skills_home = os.path.join(gait_home, "skills")

        skills_path = os.path.expanduser(kb_path)

        fs = get_filesystem(skills_path)
        if not skills_path.endswith("skills"):
            candidate = f"{skills_path}{fs.sep}skills"
            if fs.isdir(candidate):
                skills_path = candidate

        return cls(
            skills_path=skills_path,
            skills_home=skills_home,
        )

    @classmethod
    @lru_cache(maxsize=8)
    def load_cache(
        cls,
        kb_path: str,
    ) -> "Skills":
        """Load skills with caching.

        Cached across calls for the same *kb_path*.
        Use ``Skills.load_cache.cache_clear()`` to clear the cache.

        :param kb_path: Knowledge base root path.
        :return: Cached Skills instance.
        :rtype: Skills
        """
        return cls.load(kb_path)

    @staticmethod
    def _folder_names(
        base_path: str,
    ) -> set[str]:
        """Return folder names under *base_path* that contain a SKILL.md."""
        fs = get_filesystem(base_path)
        names: set[str] = set()
        with suppress(FileNotFoundError):
            for entry in fs.ls(base_path, detail=True):
                if entry.get("type") == "directory":
                    path = entry["name"]
                    folder = path.rsplit(fs.sep, 1)[-1]
                    try:
                        Skills._validate_name(folder)
                    except ValueError:
                        continue
                    skill_md = f"{path}{fs.sep}{Skill.FILENAME}"
                    if fs.exists(skill_md):
                        names.add(folder)
        return names

    @property
    def names(
        self,
    ) -> list[str]:
        """Return the names of all available skills.

        When created via :meth:`load`, discovers skill folder names under
        both ``{skills_path}`` and ``$GAIT_HOME/skills`` (union).
        Otherwise returns the keys of the pre-loaded skills dict.
        Invalidated when ``__setitem__`` adds a new skill.

        :return: Sorted list of skill names.
        :rtype: list[str]
        """
        if self._names is None:
            if self._skills_path is not None:
                found = self._folder_names(self._skills_path)
                if self._skills_home and self._skills_home != self._skills_path:
                    found |= self._folder_names(self._skills_home)
                with self._lock:
                    if self._names is None:
                        self._names = sorted(found)
            else:
                with self._lock:
                    if self._names is None:
                        self._names = sorted(self._skills.keys())
        return self._names

    @staticmethod
    def _validate_name(name: str) -> None:
        """Reject skill names that could escape the skills directory.

        :param name: Skill folder name to validate.
        :raises ValueError: If the name contains path separators,
            dot-segments, or null bytes.
        """
        if not name or "\0" in name:
            raise ValueError(f"Invalid skill name: {name!r}")
        if "/" in name or "\\" in name or os.sep in name:
            raise ValueError(f"Skill name must not contain path separators: {name!r}")
        if name in (".", "..") or name.startswith("..") or name.endswith(".."):
            raise ValueError(f"Skill name must not contain dot-segments: {name!r}")

    def __getitem__(
        self,
        name: str,
    ) -> Skill:
        """Get a skill by name, loading it on first access.

        When created via :meth:`load`, looks for
        ``{skills_path}/{name}/SKILL.md`` first.  If that file does not
        exist, falls back to ``$GAIT_HOME/skills/{name}/SKILL.md``.

        :param name: Skill folder name.
        :return: The Skill instance.
        :raises FileNotFoundError: If the SKILL.md file is not found
            at either location.
        :raises KeyError: If no paths are configured and the skill
            was not pre-loaded.
        :raises ValueError: If the name contains path traversal characters.
        """
        self._validate_name(name)

        # Fast path: cache hit (lock held briefly).
        with self._lock:
            if name in self._skills:
                return self._skills[name]
            if self._skills_path is None:
                raise KeyError(name)

        # Slow path: disk I/O without holding the lock.
        skill = None
        fs = get_filesystem(self._skills_path)
        skill_dir = f"{self._skills_path}{fs.sep}{name}"
        with suppress(FileNotFoundError):
            skill = Skill.load(skill_dir)

        # Fallback to GAIT_HOME/skills
        if skill is None and self._skills_home and self._skills_home != self._skills_path:
            fs_home = get_filesystem(self._skills_home)
            fallback_dir = f"{self._skills_home}{fs_home.sep}{name}"
            with suppress(FileNotFoundError):
                skill = Skill.load(fallback_dir)

        if skill is None:
            raise FileNotFoundError(
                f"{Skill.FILENAME} not found for '{name}' in " f"'{self._skills_path}' or '{self._skills_home}'"
            )

        # Double-check: another thread may have loaded it while we were reading.
        with self._lock:
            if name in self._skills:
                return self._skills[name]
            self._skills[name] = skill
            return skill

    def __setitem__(
        self,
        name: str,
        skill: Skill,
    ) -> None:
        """Store a skill, persisting to disk when a skills path is set.

        :param name: Skill folder name.
        :param skill: The Skill instance to store.
        :raises ValueError: If the name contains path traversal characters.
        """
        self._validate_name(name)
        with self._lock:
            if self._skills_path is not None:
                fs = get_filesystem(self._skills_path)
                skill_dir = f"{self._skills_path}{fs.sep}{name}"
                skill.dump(skill_dir)
            self._skills[name] = skill
            self._names = None

    def __delitem__(
        self,
        name: str,
    ) -> None:
        """Remove a skill by name from the primary skills path.

        Only skills that reside on disk under ``_skills_path`` can be
        deleted.  Skills that exist only in the ``_skills_home`` fallback
        (even if cached in memory via ``__getitem__``) cannot be removed
        and will raise :class:`FileNotFoundError`.

        :param name: Skill folder name.
        :raises FileNotFoundError: If the skill does not exist under
            the primary skills path.
        :raises ValueError: If the name contains path traversal characters.
        """
        self._validate_name(name)
        with self._lock:
            if self._skills_path is None:
                raise FileNotFoundError(f"Cannot delete skill '{name}': no primary skills path configured")

            fs = get_filesystem(self._skills_path)
            skill_dir = f"{self._skills_path}{fs.sep}{name}"
            skill_md = f"{skill_dir}{fs.sep}{Skill.FILENAME}"

            if not fs.exists(skill_md):
                raise FileNotFoundError(f"Skill '{name}' not found in '{self._skills_path}'")

            fs.rm(skill_dir, recursive=True)
            self._skills.pop(name, None)
            self._names = None

    def __contains__(
        self,
        name: str,
    ) -> bool:
        """Check if a skill is available (loaded or on disk).

        :param name: Skill name.
        :return: True if the skill exists.
        """
        if name in self._skills:
            return True
        return name in self.names

    def __len__(
        self,
    ) -> int:
        return len(self._skills)

    def __repr__(
        self,
    ) -> str:
        return f"Skills(path={self._skills_path!r}, loaded={list(self._skills)})"
