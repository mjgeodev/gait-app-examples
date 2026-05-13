"""
Parser for GAIT SKILL.md files with YAML frontmatter and markdown content.
"""

from __future__ import annotations

import functools
import importlib.util
import logging
import os
import re
import types
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict

import pystache
import yaml

from .utils import get_filesystem

logger = logging.getLogger(__name__)


class Skill:
    """A GAIT skill with YAML frontmatter and a markdown body.

    :ivar name: Skill name (typically the parent folder of SKILL.md).
    :ivar frontmatter: Parsed YAML frontmatter dictionary.
    :ivar body: Markdown content (everything after frontmatter).
    """

    FILENAME = "SKILL.md"

    def __init__(
        self,
        name: str = "",
        frontmatter: Dict[str, Any] | None = None,
        body: str = "",
    ):
        """Initialize a Skill with its three properties.

        :param name: Skill name.
        :param frontmatter: YAML frontmatter key/value pairs.
        :param body: Markdown body of the skill.
        """
        self.name = name
        self.frontmatter: Dict[str, Any] = frontmatter or {}
        self.body = body
        self._skill_path: str | None = None
        self._tools_cache: list[Callable] | None = None

    @classmethod
    def load(
        cls,
        skill_path: str | Path,
    ) -> "Skill":
        """Load a SKILL.md file and return a Skill object.

        :param skill_path: Path to the SKILL.md file or directory containing it.
        :type skill_path: str | Path
        :return: Parsed Skill instance.
        :rtype: Skill
        :raises FileNotFoundError: If the SKILL.md file does not exist.
        """
        path = os.path.expanduser(str(skill_path))
        fs = get_filesystem(path)
        if fs.isdir(path):
            dir_path = path
            name = path.rsplit(fs.sep, 1)[-1]
            path = f"{path}{fs.sep}{cls.FILENAME}"
        else:
            # path is a .md file — name is the parent folder
            dir_path = path.rsplit(fs.sep, 1)[0] if fs.sep in path else None
            name = path.rsplit(fs.sep, 2)[-2] if fs.sep in path else ""
        with fs.open(path, mode="r", encoding="utf-8") as fp:
            logger.info(f"Loading skill from {path}")
            content = fp.read()
        frontmatter, body = cls._parse(content)
        skill = cls(name=name, frontmatter=frontmatter, body=body)
        skill._skill_path = dir_path
        return skill

    @classmethod
    @functools.lru_cache(typed=False)
    def load_cache(
        cls,
        skill_path: str | Path,
    ) -> "Skill":
        """Load a SKILL.md file with caching and return a Skill object.

        Cached across calls for the same ``skill_path``.
        Use ``Skill.load_cache.cache_clear()`` to clear the cache.

        :param skill_path: Path to the SKILL.md file or directory containing it.
        :type skill_path: str | Path
        :return: Cached Skill instance.
        :rtype: Skill
        """
        return cls.load(skill_path)

    @classmethod
    @functools.lru_cache(typed=False)
    def load_by_name(
        cls,
        skill_name: str,
    ) -> "Skill":
        """Load a SKILL.md file by name with caching and return a Skill object.

        Cached across calls for the same ``skill_name``.
        Use ``Skill.load_by_name.cache_clear()`` to clear the cache.

        :param skill_name: The name of the skill
        :type skill_name: str
        :return: Cached Skill instance.
        :rtype: Skill
        """
        skills_path = os.path.expanduser(
            os.getenv("GAIT_SKILLS_PATH") or os.path.join(os.getenv("GAIT_HOME", "~"), "skills")
        )
        fs = get_filesystem(skills_path)
        skill_path = f"{skills_path}{fs.sep}{skill_name}"
        return cls.load(skill_path)

    @staticmethod
    def _parse(
        content: str,
    ) -> tuple[Dict[str, Any], str]:
        """Parse raw SKILL.md content into frontmatter and body.

        :param content: Raw file content.
        :return: Tuple of (frontmatter dict, body string).
        """
        frontmatter_pattern = r"^---\n(.*?)\n---\n"
        match = re.match(frontmatter_pattern, content, re.DOTALL)
        if match:
            yaml_text = match.group(1)
            frontmatter = yaml.safe_load(yaml_text) or {}
            body = content[match.end() :].strip()
        else:
            frontmatter = {}
            body = content.strip()
        return frontmatter, body

    @property
    def metadata(
        self,
    ) -> Dict[str, str]:
        """Get skill metadata from frontmatter.

        Extracts standardized metadata fields from the YAML frontmatter.

        :return: Dictionary with 'name', 'description' keys.
        :rtype: dict[str, str]
        """
        return {
            "name": self.frontmatter.get("name", "NoName"),
            "description": self.frontmatter.get("description", "No Description"),
        }

    def dump(
        self,
        skill_path: str | Path,
    ) -> None:
        """Save the skill as a SKILL.md file.

        Writes the YAML frontmatter and markdown content to
        ``{skill_path}/SKILL.md`` (or directly to ``skill_path``
        if it already ends with ``.md``).

        :param skill_path: Directory to write the SKILL.md file into,
            or full path to the .md file.
        """
        skill_path = os.path.expanduser(str(skill_path))
        fs = get_filesystem(skill_path)
        if fs.isdir(skill_path) or not skill_path.endswith(".md"):
            fs.mkdirs(skill_path, exist_ok=True)
            skill_path = f"{skill_path}{fs.sep}{self.FILENAME}"
        parts: list[str] = []
        if self.frontmatter:
            parts.append("---")
            parts.append(yaml.dump(self.frontmatter, default_flow_style=False).rstrip())
            parts.append("---")
            parts.append("")
        if self.body:
            parts.append(self.body)
            parts.append("")
        with fs.open(skill_path, "w", encoding="utf-8") as f:
            f.write("\n".join(parts))

    def load_tools(self) -> list[Callable]:
        """Load tool functions from the skill's ``tools/`` directory.

        Scans ``{skill_path}/tools/*.py``, imports each module, and extracts
        public functions (names not starting with ``_``). Files starting with
        ``_`` (e.g. ``__init__.py``) are skipped.

        .. note::
            Tool modules must **not** use ``from __future__ import annotations``
            because ``litellm.utils.function_to_dict`` requires concrete type
            objects, not stringified annotations.

        :return: List of callable tool functions (cached after first call).
        :rtype: list[Callable]
        """
        if self._tools_cache is not None:
            return self._tools_cache
        if self._skill_path is None:
            self._tools_cache = []
            return self._tools_cache
        tools_dir = Path(self._skill_path) / "tools"
        if not tools_dir.is_dir():
            self._tools_cache = []
            return self._tools_cache
        tools: list[Callable] = []
        for py_file in sorted(tools_dir.glob("*.py")):
            if py_file.name.startswith("_"):
                continue
            module_name = f"gait_skill_tools.{self.name}.{py_file.stem}"
            spec = importlib.util.spec_from_file_location(module_name, py_file)
            if spec is None or spec.loader is None:
                continue
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            for attr_name in sorted(dir(module)):
                if attr_name.startswith("_"):
                    continue
                obj = getattr(module, attr_name)
                if isinstance(obj, types.FunctionType) and obj.__module__ == module.__name__:
                    tools.append(obj)
        self._tools_cache = tools
        return self._tools_cache

    def __repr__(
        self,
    ) -> str:
        """String representation showing metadata.

        :return: String representation with skill name.
        :rtype: str
        """
        name = self.frontmatter.get("name", "NoName")
        return f"Skill({name=})"

    @staticmethod
    def _datetime_context() -> Dict[str, str]:
        """Build a datetime context dict for mustache rendering.

        :return: Dictionary with a 'datetime' key.
        :rtype: dict[str, str]
        """
        now = datetime.now(timezone.utc)
        date = now.strftime("%A %b %d, %Y")
        time = now.strftime("%H:%M")
        return {"datetime": f"UTC date now is {date}. UTC time now is {time}."}

    def render(
        self,
        context: Dict[str, Any] | None = None,
        **kwargs,
    ) -> str:
        """Render the body text using the mustache engine.

        :param context: Optional dict of variable to be used by mustache.
        :param kwargs: Additional key-value data to add to the context stack.
            As these arguments appear after all items in the context list,
            in the case of key conflict, these values take precedence over
            all items in the context list.
        """
        dt_context = self._datetime_context()
        if context is not None:
            dt_context.update(context)
        return pystache.render(self.body, dt_context, **kwargs)

    def render2(
        self,
        **kwargs,
    ) -> str:
        """Render the body text using the mustache engine.

        :param kwargs: Additional key-value data to add to the context stack.
            As these arguments appear after all items in the context list,
            in the case of key conflict, these values take precedence over
            all items in the context list.
        """
        context = self._datetime_context()
        context.update(kwargs)
        return pystache.render(self.body, context)
