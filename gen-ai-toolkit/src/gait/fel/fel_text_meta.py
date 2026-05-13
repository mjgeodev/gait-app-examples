"""TextMeta list persistence for FEL (Find Existing Location).

Loads and dumps lists of ``TextMeta`` instances from/to ``data.json``
files under a FEL-level subdirectory (``FEL0/``, ``FEL1/``, ``FEL2/``).
"""

from __future__ import annotations

import json
import logging
import os
from functools import lru_cache
from typing import List, Self

from .fel_base import TextMeta
from ..utils import get_filesystem

logger = logging.getLogger(__name__)


class FELTextMeta:
    """Manages a list of :class:`TextMeta` for a single FEL level.

    Reads and writes ``data.json`` under ``{kb_path}/{fel_dir}/``.

    :param examples: List of TextMeta instances.
    :param fel_dir: Subdirectory name (``"FEL0"``, ``"FEL1"``, or ``"FEL2"``).
    """

    def __init__(
            self,
            examples: List[TextMeta] | None = None,
            fel_dir: str = "",
    ) -> None:
        self.examples = examples or []
        self.fel_dir = fel_dir

    def dump(
            self,
            kb_path: str,
    ) -> None:
        """Save the TextMeta list to ``{kb_path}/{fel_dir}/data.json``.

        :param kb_path: Knowledge base root path.
        """
        kb_path = os.path.expanduser(kb_path)
        fs = get_filesystem(kb_path)
        base_path = f"{kb_path}{fs.sep}{self.fel_dir}"
        fs.mkdirs(base_path, exist_ok=True)
        json_data = [tm.model_dump() for tm in self.examples]
        json_path = f"{base_path}{fs.sep}data.json"
        with fs.open(json_path, "w", encoding="utf-8") as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(
            cls,
            kb_path: str,
            fel_dir: str,
    ) -> "FELTextMeta":
        """Load a TextMeta list from ``{kb_path}/{fel_dir}/data.json``.

        :param kb_path: Knowledge base root path.
        :param fel_dir: Subdirectory name (``"FEL0"``, ``"FEL1"``, or ``"FEL2"``).
        :return: Loaded FELTextMeta instance.
        :rtype: FELTextMeta
        """
        kb_path = os.path.expanduser(kb_path)
        fs = get_filesystem(kb_path)
        base_path = f"{kb_path}{fs.sep}{fel_dir}"
        json_path = f"{base_path}{fs.sep}data.json"
        logger.info(f"Loading FELTextMeta from {json_path}")
        with fs.open(json_path, "r", encoding="utf-8") as f:
            examples = [TextMeta.model_validate(entry) for entry in json.load(f)]
        return cls(examples=examples, fel_dir=fel_dir)

    @classmethod
    @lru_cache(maxsize=3)
    def load_cache(
            cls,
            kb_path: str,
            fel_dir: str,
    ) -> "FELTextMeta":
        """Load a TextMeta list with caching.

        Cached across calls for the same ``kb_path`` and ``fel_dir``.
        Use ``FELTextMeta.load_cache.cache_clear()`` to clear the cache.

        :param kb_path: Knowledge base root path.
        :param fel_dir: Subdirectory name (``"FEL0"``, ``"FEL1"``, or ``"FEL2"``).
        :return: Cached FELTextMeta instance.
        :rtype: FELTextMeta
        """
        return cls.load(kb_path, fel_dir)

    def __iadd__(
            self,
            text_meta: TextMeta,
    ) -> Self:
        """Append a TextMeta instance to the list.

        :param text_meta: TextMeta to add.
        :return: Self.
        :rtype: Self
        """
        self.examples.append(text_meta)
        return self
