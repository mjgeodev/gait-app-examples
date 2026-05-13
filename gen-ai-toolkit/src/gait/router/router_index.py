from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable

import numpy as np
from pydantic import BaseModel, PrivateAttr
from sentence_transformers.util import dot_score, semantic_search

from .score_corpus_id import ScoreCorpusId


class RouterIndex(BaseModel, ABC):
    """Index and search a corpus of embeddings.
    """

    @property
    @abstractmethod
    def corpus_embeddings(
            self,
    ) -> np.ndarray:
        """Get the embedding vectors.

        :return: The corpus embedding vectors
        :rtype: np.ndarray
        """
        pass

    @corpus_embeddings.setter
    @abstractmethod
    def corpus_embeddings(
            self,
            value: np.ndarray,
    ) -> None:
        """Set the embedding vectors.

        :param value: The embedding vectors to set
        :type value: np.ndarray
        """
        pass

    @abstractmethod
    def __call__(
            self,
            query_embeddings: np.ndarray,
            top_k: int,
            **kwargs,
    ) -> list[list[ScoreCorpusId]]:
        """Search and return the top `top_k` sentences.

        :param query_embeddings: Query embedding vectors
        :type query_embeddings: np.ndarray
        :param top_k: Number of top results to return
        :type top_k: int
        :param kwargs: Additional keyword arguments
        :return: List of top matching results with scores and corpus IDs
        :rtype: list[list[ScoreCorpusId]]
        """
        raise NotImplementedError("RouterIndex __call__ not implemented.")

    @classmethod
    def instance(
            cls,
    ) -> RouterIndexLocal:
        """Create a new instance of the default router index.

        :return: A new instance of the default router index.
        :rtype: RouterIndex
        """
        return RouterIndexLocal()


class RouterIndexLocal(RouterIndex):
    """Local index to search through a corpus of embeddings.

    :param score_function: The scoring function.
    :type: Callable
    """
    score_function: Callable = dot_score

    _corpus_embeddings: np.ndarray = PrivateAttr(default_factory=lambda: np.array([]))

    def __init__(
            self,
            corpus_embeddings: np.ndarray | None = None,
            **kwargs,
    ):
        """Initialize RouterIndexLocal.

        :param corpus_embeddings: Optional initial corpus embeddings
        :type corpus_embeddings: np.ndarray | None
        :param kwargs: Additional keyword arguments passed to parent
        """
        super().__init__(**kwargs)
        if corpus_embeddings is not None:
            self._corpus_embeddings = corpus_embeddings

    @property
    def corpus_embeddings(
            self,
    ) -> np.ndarray:
        return self._corpus_embeddings

    @corpus_embeddings.setter
    def corpus_embeddings(
            self,
            value: np.ndarray,
    ) -> None:
        self._corpus_embeddings = value

    def __call__(
            self,
            query_embeddings: np.ndarray,
            top_k: int,
            **kwargs,
    ) -> list[list[ScoreCorpusId]]:
        """Search and return the top `top_k` sentences from the local corpus.

        :param query_embeddings: Query embedding vectors
        :type query_embeddings: np.ndarray
        :param top_k: Number of top results to return
        :type top_k: int
        :param kwargs: Additional keyword arguments passed to semantic_search
        :return: List of top matching results with scores and corpus IDs
        :rtype: list[ScoreCorpusId]
        """
        results = semantic_search(
            query_embeddings=query_embeddings,
            corpus_embeddings=self._corpus_embeddings,
            score_function=self.score_function,
            top_k=top_k,
            **kwargs,
        )
        resp = []
        for hits in results:
            resp.append([ScoreCorpusId(score=hit['score'], corpus_id=hit['corpus_id']) for hit in hits])
        return resp
