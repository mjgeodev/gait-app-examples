"""Knowledge Base (KBase) — a container referencing all components of a GAIT KB.

A KB folder has this layout::

    kb_path/
        Layers.json
        FEL0/data.json, data.npz
        FEL1/data.json, data.npz
        FEL2/data.json, data.npz
        Routes.json
        graphs/
        skills/
        feedback/
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from .fel.fel_layers import Layers
from .fel.fel_text_meta import FELTextMeta
from .graphs import Graphs
from .router import Routes
from .skills import Skills
from .vss import VSS, VSSNumpy


class KBase:
    """Knowledge Base — a unified reference to all components of a GAIT KB.

    :param kb_name: The KB name.
    :param kb_path: Root directory of the knowledge base.
    :param layers: Layers instance (loaded from Layers.json).
    :param fel0: FEL0 text metadata.
    :param vss0: FEL0 vector store.
    :param fel1: FEL1 text metadata.
    :param vss1: FEL1 vector store.
    :param fel2: FEL2 text metadata.
    :param vss2: FEL2 vector store.
    :param routes: Routes instance (loaded from Routes.json).
    :param graphs: Graphs collection for this KB.
    :param skills: Skills collection for this KB.
    """

    def __init__(
            self,
            kb_name: str,
            kb_path: str,
            layers: Layers | None = None,
            fel0: FELTextMeta | None = None,
            vss0: VSS | None = None,
            fel1: FELTextMeta | None = None,
            vss1: VSS | None = None,
            fel2: FELTextMeta | None = None,
            vss2: VSS | None = None,
            routes: Routes | None = None,
            graphs: Graphs | None = None,
            skills: Skills | None = None,
    ) -> None:
        self.kb_name = kb_name
        self.kb_path = kb_path
        self.layers = layers
        self.fel0 = fel0
        self.vss0 = vss0
        self.fel1 = fel1
        self.vss1 = vss1
        self.fel2 = fel2
        self.vss2 = vss2
        self.routes = routes
        self.graphs = graphs
        self.skills = skills

    @staticmethod
    def load(
            kb_path: str,
            kb_name: str | None = None,
    ) -> KBase:
        """Load all KB components from the given path.

        :param kb_path: Root directory of the knowledge base.
        :param kb_name: The KB name. Defaults to the stem of *kb_path*.
        :return: Fully loaded KBase instance.
        :rtype: KBase
        """
        kb_path = os.path.expanduser(kb_path)
        if kb_name is None:
            kb_name = Path(kb_path).stem

        # Layers
        try:
            layers = Layers.load(kb_path)
        except (FileNotFoundError, OSError):
            layers = Layers()

        # FEL text meta + vector stores
        fel0 = vss0 = fel1 = vss1 = fel2 = vss2 = None
        for level, fel_dir in enumerate(("FEL0", "FEL1", "FEL2")):
            try:
                fel = FELTextMeta.load(kb_path, fel_dir)
            except (FileNotFoundError, OSError):
                fel = FELTextMeta(fel_dir=fel_dir)
            try:
                vss = VSSNumpy.load(kb_path, fel_dir)
            except (FileNotFoundError, OSError):
                vss = VSSNumpy()
            if level == 0:
                fel0, vss0 = fel, vss
            elif level == 1:
                fel1, vss1 = fel, vss
            else:
                fel2, vss2 = fel, vss

        # Routes
        routes = Routes.load(kb_path)

        # Graphs
        graphs = Graphs.load(kb_path)

        # Skills
        skills = Skills.load(kb_path)

        return KBase(
            kb_name=kb_name,
            kb_path=kb_path,
            layers=layers,
            fel0=fel0, vss0=vss0,
            fel1=fel1, vss1=vss1,
            fel2=fel2, vss2=vss2,
            routes=routes,
            graphs=graphs,
            skills=skills,
        )

    @classmethod
    @lru_cache(typed=False)
    def load_cache(
            cls,
            kb_path: str,
            kb_name: str | None = None,
    ) -> "KBase":
        """Load all KB components with caching.

        Use ``KBase.load_cache.cache_clear()`` to clear the cache.

        :param kb_path: Root directory of the knowledge base.
        :param kb_name: The KB name. Defaults to the stem of *kb_path*.
        :return: Cached KBase instance.
        :rtype: KBase
        """
        return cls.load(kb_path, kb_name)
