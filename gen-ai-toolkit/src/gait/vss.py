"""Vector Store and Search (VSS) implementations."""
from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from functools import lru_cache
from typing import Any, Self, Type

import numpy as np
import torch
from pydantic import BaseModel, PrivateAttr
from sentence_transformers.util import dot_score

from .router.score_corpus_id import ScoreCorpusId
from .utils import get_filesystem

logger = logging.getLogger(__name__)


class VSS(BaseModel, ABC):
    """Abstract base class for vector store and search.

    This class defines the interface for storing and searching corpus embeddings.
    """

    @property
    @abstractmethod
    def corpus_embeddings(
            self,
    ) -> np.ndarray:
        """Get the corpus embedding vectors.

        :return: The corpus embedding vectors.
        :rtype: np.ndarray
        """
        pass

    @corpus_embeddings.setter
    @abstractmethod
    def corpus_embeddings(
            self,
            value: np.ndarray,
    ) -> None:
        """Set the corpus embedding vectors.

        :param value: The embedding vectors to set.
        :type value: np.ndarray
        """
        pass

    @abstractmethod
    def __call__(
            self,
            query_embeddings: np.ndarray,
            top_k: int = 5,
            score_threshold: float = 0.0,
            **kwargs: Any,
    ) -> list[list[ScoreCorpusId]]:
        """Search and return the top ``top_k`` results.

        :param query_embeddings: Query embedding vectors.
        :type query_embeddings: np.ndarray
        :param top_k: Number of top results to return per query.
        :type top_k: int
        :param score_threshold: Minimum similarity score for results.
        :type score_threshold: float
        :param kwargs: Additional keyword arguments.
        :type kwargs: Any
        :return: List of result lists, one per query, each containing scored corpus IDs.
        :rtype: list[list[ScoreCorpusId]]
        """
        raise NotImplementedError("VSS __call__ not implemented.")

    @abstractmethod
    def dump(
            self,
            kb_path: str,
            vss_dir: str,
    ) -> None:
        """Save the embeddings to ``{kb_path}/{vss_dir}/data.npz``.

        :param kb_path: Knowledge base root path.
        :type kb_path: str
        :param vss_dir: Subdirectory name (e.g. ``"FEL0"``).
        :type vss_dir: str
        """
        raise NotImplementedError("VSS dump not implemented.")

    @abstractmethod
    def __iadd__(
            self,
            embedding: np.ndarray,
    ) -> Self:
        """Append an embedding vector to the corpus.

        :param embedding: Embedding to add (1-D or 2-D array).
        :type embedding: np.ndarray
        :return: Self.
        :rtype: VSS
        """
        raise NotImplementedError("VSS __iadd__ not implemented.")

    @classmethod
    def load(
            cls,
            kb_path: str,
            vss_dir: str,
    ) -> "VSS":
        """Load an index from ``{kb_path}/{vss_dir}/data.npz``.

        Delegates to :meth:`VSSNumpy.load`.

        :param kb_path: Knowledge base root path.
        :type kb_path: str
        :param vss_dir: Subdirectory name (e.g. ``"FEL0"``).
        :type vss_dir: str
        :return: Loaded index instance.
        :rtype: VSS
        """
        return VSSNumpy.load(kb_path, vss_dir)

    @classmethod
    def load_cache(
            cls,
            kb_path: str,
            vss_dir: str,
    ) -> "VSS":
        """Load an index from disk with caching.

        Delegates to :meth:`VSSNumpy.load_cache`.

        :param kb_path: Knowledge base root path.
        :type kb_path: str
        :param vss_dir: Subdirectory name (e.g. ``"FEL0"``).
        :type vss_dir: str
        :return: Cached loaded index instance.
        :rtype: VSS
        """
        return VSSNumpy.load_cache(kb_path, vss_dir)

    @classmethod
    def instance(
            cls,
    ) -> Self:
        """Get a cached singleton instance of the default index.

        :return: A cached instance of VSSNumpy.
        :rtype: Self
        """
        return VSSNumpy()


class VSSNumpy(VSS):
    """In-memory vector store and search using Numpy and dot-product scoring.

    Uses dot product scoring with ``torch.topk`` for efficient similarity search
    on small to medium-sized corpora that fit in memory.
    """

    _corpus_embeddings: np.ndarray = PrivateAttr(default_factory=lambda: np.array([]))

    def __init__(
            self,
            corpus_embeddings: np.ndarray | None = None,
            **kwargs: Any,
    ):
        """Initialize VSSNumpy.

        :param corpus_embeddings: Initial corpus embeddings to index.
        :type corpus_embeddings: np.ndarray, optional
        :param kwargs: Additional keyword arguments passed to parent.
        :type kwargs: Any
        """
        super().__init__(**kwargs)
        if corpus_embeddings is not None:
            self._corpus_embeddings = corpus_embeddings

    @property
    def corpus_embeddings(
            self,
    ) -> np.ndarray:
        """Get the corpus embeddings.

        :return: The corpus embeddings.
        :rtype: np.ndarray
        """
        return self._corpus_embeddings

    @corpus_embeddings.setter
    def corpus_embeddings(
            self,
            value: np.ndarray,
    ) -> None:
        """Set the corpus embeddings.

        :param value: The corpus embeddings to set.
        :type value: np.ndarray
        """
        self._corpus_embeddings = value

    def __call__(
            self,
            query_embeddings: np.ndarray,
            top_k: int = 5,
            score_threshold: float = 0.5,
            **kwargs: Any,
    ) -> list[list[ScoreCorpusId]]:
        """Search using dot-product similarity.

        :param query_embeddings: Query embedding vectors with shape
            ``(num_queries, embedding_dim)``.
        :type query_embeddings: np.ndarray
        :param top_k: Number of top results to return per query.
        :type top_k: int
        :param score_threshold: Minimum similarity score for results.
        :type score_threshold: float
        :param kwargs: Additional keyword arguments (unused).
        :type kwargs: Any
        :return: List of result lists, one per query.
        :rtype: list[list[ScoreCorpusId]]
        """
        if self._corpus_embeddings.size == 0:
            return [[] for _ in range(len(query_embeddings))]

        # Compute similarity scores using dot product
        scores = dot_score(query_embeddings, self._corpus_embeddings)

        # Get top-k results using torch.topk
        top_k_actual = min(top_k, scores.shape[1])
        top_k_score, top_k_index = torch.topk(scores, k=top_k_actual, dim=1)

        resp = []
        for i in range(len(scores)):
            results = []
            for index, score in zip(top_k_index[i], top_k_score[i]):
                # Filter by score threshold
                if score > score_threshold:
                    results.append(
                        ScoreCorpusId(score=float(score), corpus_id=int(index))
                    )
            resp.append(results)

        return resp

    def dump(
            self,
            kb_path: str,
            vss_dir: str,
    ) -> None:
        """Save the embeddings to ``{kb_path}/{vss_dir}/data.npz``.

        :param kb_path: Knowledge base root path.
        :type kb_path: str
        :param vss_dir: Subdirectory name (e.g. ``"FEL0"``).
        :type vss_dir: str
        """
        kb_path = os.path.expanduser(kb_path)
        fs = get_filesystem(kb_path)
        base_path = f"{kb_path}{fs.sep}{vss_dir}"
        fs.mkdirs(base_path, exist_ok=True)
        npz_path = f"{base_path}{fs.sep}data.npz"
        with fs.open(npz_path, mode="wb") as f:
            np.savez_compressed(f, embeddings=self._corpus_embeddings)

    @classmethod
    def load(
            cls,
            kb_path: str,
            vss_dir: str,
    ) -> "VSSNumpy":
        """Load an index from ``{kb_path}/{vss_dir}/data.npz``.

        :param kb_path: Knowledge base root path.
        :type kb_path: str
        :param vss_dir: Subdirectory name (e.g. ``"FEL0"``).
        :type vss_dir: str
        :return: Loaded index instance.
        :rtype: VSSNumpy
        """
        kb_path = os.path.expanduser(kb_path)
        fs = get_filesystem(kb_path)
        base_path = f"{kb_path}{fs.sep}{vss_dir}"
        npz_path = f"{base_path}{fs.sep}data.npz"
        logger.info(f"Loading VSS from {npz_path}")
        with fs.open(npz_path, mode="rb") as f:
            with np.load(f) as data:
                embeddings = data["embeddings"].copy()

        return cls(corpus_embeddings=embeddings)

    @classmethod
    @lru_cache(maxsize=3)
    def load_cache(
            cls: Type["VSSNumpy"],
            kb_path: str,
            vss_dir: str,
    ) -> "VSSNumpy":
        """Load an index from disk with caching.

        Cached across calls for the same ``kb_path`` and ``vss_dir``.
        Use ``VSSNumpy.load_cache.cache_clear()`` to clear the cache.

        :param kb_path: Knowledge base root path.
        :type kb_path: str
        :param vss_dir: Subdirectory name (e.g. ``"FEL0"``).
        :type vss_dir: str
        :return: Cached loaded index instance.
        :rtype: VSSNumpy
        """
        return cls.load(kb_path, vss_dir)

    def __iadd__(
            self,
            embedding: np.ndarray,
    ) -> Self:
        """Append an embedding vector to the corpus.

        :param embedding: Embedding to add (1-D or 2-D array).
        :return: Self.
        :rtype: VSSNumpy
        """
        if embedding.ndim == 1:
            embedding = embedding.reshape(1, -1)
        if self._corpus_embeddings.size == 0:
            self._corpus_embeddings = embedding
        else:
            self._corpus_embeddings = np.concatenate(
                [self._corpus_embeddings, embedding], axis=0
            )
        return self
