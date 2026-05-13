# -*- coding: utf-8 -*-
"""Knowledge Base Manager for multi-KB applications.

Loads ``kbase.json`` at startup and provides per-KB :class:`KBEntry`
instances that lazy-load :class:`KBase`.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import threading
from functools import lru_cache
from typing import TYPE_CHECKING

from pydantic import BaseModel, PrivateAttr

if TYPE_CHECKING:
    from typing import Self

from .kbase import KBase
from .utils import get_filesystem

logger = logging.getLogger(__name__)


class KBModel(BaseModel):
    """Pydantic model for a knowledge base registry entry.

    :param kb_name: The KB name (key in kbase.json).
    :param kb_path: Path to the KB directory.
    """

    kb_name: str
    kb_path: str


class KBEntry(KBModel):
    """Per-KB runtime state with lazy-loaded resources.

    :param kb_name: The KB name (key in kbase.json).
    :param kb_path: Resolved absolute path to the KB directory.
    """

    _kbase: KBase | None = PrivateAttr(default=None)
    _load_lock: threading.Lock = PrivateAttr(default_factory=threading.Lock)
    _dump_lock: asyncio.Lock = PrivateAttr(default_factory=asyncio.Lock)

    def model_post_init(
        self,
        __context,
    ) -> None:
        """Expand ``~`` in :attr:`kb_path` to an absolute path after construction.

        :param __context: Pydantic validation context (unused).
        """
        self.kb_path = os.path.expanduser(self.kb_path)

    @property
    def kbase(
        self,
    ) -> KBase:
        """Lazy-load the full :class:`KBase` from disk.

        Uses thread-safe double-checked locking to ensure the KB is loaded exactly once.

        :return: The loaded :class:`KBase` instance.
        """
        if self._kbase is None:
            with self._load_lock:
                if self._kbase is None:
                    self._kbase = KBase.load(self.kb_path, kb_name=self.kb_name)
        return self._kbase

    @property
    def name(
        self,
    ) -> str:
        """Alias for :attr:`kb_name` for backward compatibility.

        :return: The knowledge base name.
        """
        return self.kb_name


class KBManager:
    """Manages multiple knowledge bases loaded from a ``kbase.json`` registry.

    The registry file is a list of KBModel instances::

        [
            {"kb_name": "Dev", "kb_path": "~/Documents/ArcGIS/Projects/Dev"},
            {"kb_name": "Prod", "kb_path": "~/Documents/ArcGIS/Projects/Prod"},
            {"kb_name": "NorthSea", "kb_path": "/data/NorthSea"}
        ]

    :param kbase_path: Path to the kbase.json file.
    """

    def __init__(
        self,
        kbase_path: str,
        entries: dict[str, KBEntry] | None = None,
    ) -> None:
        """Initialize a :class:`KBManager`.

        :param kbase_path: Path to the ``kbase.json`` registry file.
        :param entries: Optional pre-populated mapping of KB names to :class:`KBEntry` instances.
        """
        self._kbase_path = kbase_path
        self._entries: dict[str, KBEntry] = entries or {}

    @staticmethod
    def load(
        kbase_path: str | None = None,
    ) -> KBManager:
        """Load a :class:`KBManager` from a ``kbase.json`` registry file.

        Resolution order when *kbase_path* is ``None``:

        1. ``KBASE_PATH`` environment variable.
        2. ``GAIT_HOME/fastapi/kbase.json`` (defaults to ``~/fastapi/kbase.json``).

        :param kbase_path: Path to the ``kbase.json`` file.
            If ``None``, resolved from environment variables.
        :return: A new :class:`KBManager` populated from the registry.
        """
        if kbase_path is None:
            kbase_path = os.environ.get("KBASE_PATH")
            if kbase_path is None:
                kbase_path = os.path.join(
                    os.environ.get("GAIT_HOME", "~"),
                    "fastapi",
                    "kbase.json")
        kbase_path = os.path.expanduser(kbase_path)
        logger.info(f"Loading kbase from {kbase_path}")
        fs = get_filesystem(kbase_path)
        with fs.open(kbase_path, "r", encoding="utf-8") as f:
            registry: list[dict[str, str]] = json.load(f)
            entries = {item["kb_name"]: KBEntry(**item) for item in registry}
            return KBManager(kbase_path=kbase_path, entries=entries)

    @classmethod
    @lru_cache(typed=False)
    def load_cache(
        cls,
        kbase_path: str | None = None,
    ) -> KBManager:
        """Load a :class:`KBManager` and cache the result.

        Subsequent calls with the same *kbase_path* return the cached instance.
        Use ``KBManager.load_cache.cache_clear()`` to invalidate the cache.

        :param kbase_path: Path to the ``kbase.json`` file.
        :return: A cached :class:`KBManager` instance.
        """
        return cls.load(kbase_path)

    def dump(
        self,
    ) -> None:
        """Serialize all entries and write the registry back to the ``kbase.json`` file."""
        fs = get_filesystem(self._kbase_path)
        models = [
            KBModel(kb_name=e.kb_name, kb_path=e.kb_path)
            for e in self._entries.values()
        ]
        with fs.open(self._kbase_path, "w", encoding="utf-8") as f:
            json.dump([m.model_dump() for m in models], f, indent=4, ensure_ascii=False)

    def get_entry(
        self,
        kb_name: str,
    ) -> KBEntry:
        """Get a :class:`KBEntry` by name.

        :param kb_name: The knowledge base name.
        :return: The matching :class:`KBEntry`.
        :raises KeyError: If *kb_name* is not found in the registry.
        """
        if kb_name not in self._entries:
            raise KeyError(
                f"Knowledge base '{kb_name}' not found. "
                f"Available: {list(self._entries.keys())}"
            )
        return self._entries[kb_name]

    @property
    def names(
        self,
    ) -> list[str]:
        """List of registered KB names.

        :return: A list of knowledge base name strings.
        """
        return list(self._entries.keys())

    def add_entry(
        self,
        kb_name: str,
        kb_path: str,
    ) -> None:
        """Add or update a KB entry and persist the registry.

        :param kb_name: The knowledge base name.
        :param kb_path: Path to the KB directory.
        """
        self._entries[kb_name] = KBEntry(kb_name=kb_name, kb_path=kb_path)
        self.dump()

    def __iadd__(
        self,
        entry: KBEntry,
    ) -> Self:
        """Add a :class:`KBEntry` via the ``+=`` operator.

        :param entry: The :class:`KBEntry` to add.
        :return: This :class:`KBManager` instance.
        """
        self._entries[entry.kb_name] = entry
        return self

    def __isub__(
        self,
        name: str,
    ) -> Self:
        """Remove a KB entry by name via the ``-=`` operator.

        :param name: The knowledge base name to remove.
        :return: This :class:`KBManager` instance.
        """
        self._entries.pop(name, None)
        return self

    def __getitem__(
        self,
        kb_name: str,
    ) -> KBEntry:
        """Get a :class:`KBEntry` by name via bracket access.

        :param kb_name: The knowledge base name.
        :return: The matching :class:`KBEntry`.
        :raises KeyError: If *kb_name* is not found in the registry.
        """
        return self.get_entry(kb_name)

    def __setitem__(
        self,
        kb_name: str,
        kb_path: str,
    ) -> None:
        """Add or update a KB entry via bracket assignment.

        :param kb_name: The knowledge base name.
        :param kb_path: Path to the KB directory.
        """
        self._entries[kb_name] = KBEntry(kb_name=kb_name, kb_path=kb_path)

    def __contains__(
        self,
        kb_name: str,
    ) -> bool:
        """Check whether a KB name is registered.

        :param kb_name: The knowledge base name.
        :return: ``True`` if *kb_name* exists in the registry.
        """
        return kb_name in self._entries

    def __iter__(
        self,
    ):
        """Iterate over registry entries as :class:`KBModel` instances.

        :return: An iterator of :class:`KBModel`.
        """
        return iter(
            KBModel(kb_name=e.kb_name, kb_path=e.kb_path)
            for e in self._entries.values()
        )

    def __repr__(
        self,
    ) -> str:
        """Return a string representation showing registered KB names.

        :return: A string of the form ``KBManager([...])``.
        """
        return f"KBManager({self.names})"
