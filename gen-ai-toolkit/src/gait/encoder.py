"""Embedding encoder classes for semantic search."""
from __future__ import annotations

import os
from abc import ABC, abstractmethod
from functools import lru_cache
from typing import Any

import numpy as np
from numpy.linalg import norm
from pydantic import BaseModel, Field, PrivateAttr
from sentence_transformers import SentenceTransformer


class Encoder(BaseModel, ABC):
    """Abstract base class for encoding text into embeddings.

    This class defines the interface for encoding documents and queries into
    vector embeddings. Subclasses should implement both document and query
    encoding methods, allowing for specialized encoding strategies if needed.
    """

    @property
    @abstractmethod
    def name(
            self,
    ) -> str:
        """Encoder name in ``"provider:model_name"`` format.

        Used to record which encoder produced a set of embeddings
        (e.g. in ``meta.json``).

        :return: Encoder identifier string.
        :rtype: str
        """
        ...

    @abstractmethod
    def encode_document(
            self,
            sentences: str | list[str],
            **kwargs: Any,
    ) -> np.ndarray:
        """Encode documents (corpus) into embeddings.

        Used during indexing phase to create embeddings for a corpus of documents.

        :param sentences: Single document or list of documents to encode.
        :type sentences: str | list[str]
        :param kwargs: Additional keyword arguments for encoding.
        :type kwargs: Any
        :return: Encoded document embeddings as numpy array with shape
            (embedding_dim,) for single sentence or (num_sentences, embedding_dim)
            for multiple sentences.
        :rtype: np.ndarray
        """
        raise NotImplementedError("Subclasses must implement 'encode_document' method")

    @abstractmethod
    def encode_query(
            self,
            sentences: str | list[str],
            **kwargs: Any,
    ) -> np.ndarray:
        """Encode queries into embeddings.

        Used during inference when encoding user queries for semantic search.

        :param sentences: Single query or list of queries to encode.
        :type sentences: str | list[str]
        :param kwargs: Additional keyword arguments for encoding.
        :type kwargs: Any
        :return: Encoded query embeddings as numpy array with shape
            (embedding_dim,) for single sentence or (num_sentences, embedding_dim)
            for multiple sentences.
        :rtype: np.ndarray
        """
        raise NotImplementedError("Subclasses must implement 'encode_query' method")

    def __call__(
            self,
            sentences: str | list[str],
            **kwargs: Any,
    ) -> np.ndarray:
        """Encode sentences by delegating to :meth:`encode_document`.

        This allows any ``Encoder`` to be used as a callable, which is the
        interface expected by :class:`SemanticRouter`.

        :param sentences: Single sentence or list of sentences to encode.
        :type sentences: str | list[str]
        :param kwargs: Additional keyword arguments forwarded to ``encode_document``.
        :type kwargs: Any
        :return: Encoded embeddings as numpy array.
        :rtype: np.ndarray
        """
        return self.encode_document(sentences, **kwargs)

    @classmethod
    @lru_cache(maxsize=None)
    def from_name(
            cls,
            name: str,
    ) -> "Encoder":
        """Create an Encoder from a ``"provider:model_name"`` string.

        This is the inverse of the :attr:`name` property.  The *name* is
        typically read from a persisted ``meta.json`` file.

        If *name* contains no ``':'``, the ``local`` provider is assumed.

        Supported providers: ``local``, ``litellm``, ``fastembed``.

        The result is cached per *name*, so the same encoder instance is
        returned for repeated calls with the same argument.

        :param name: Encoder identifier, e.g. ``"local:BAAI/bge-large-en-v1.5"``.
        :type name: str
        :return: A configured encoder instance.
        :rtype: Encoder
        :raises ValueError: If the provider is unknown.
        """
        if ":" not in name:
            provider, model = "local", name
        else:
            provider, model = name.split(":", 1)
        if provider == "local":
            return EncoderLocal(model_name_or_path=model)
        if provider == "litellm":
            return EncoderLitellm(model_name=model)
        if provider == "fastembed":
            return EncoderFastembed(model_name=model)
        raise ValueError(
            f"Unknown encoder provider '{provider}'. Use 'local', 'litellm', or 'fastembed'."
        )

    @classmethod
    @lru_cache(maxsize=1)
    def instance(
            cls,
    ) -> "Encoder":
        """Get a cached singleton instance of the default encoder.

        Returns a singleton instance of EncoderLocal with the default
        configuration. The instance is cached and reused across multiple calls.

        :return: A cached instance of EncoderLocal.
        :rtype: Encoder
        """
        return EncoderLocal()


class EncoderLocal(Encoder):
    """Encoder using SentenceTransformer for local embedding generation.

    This implementation encodes both documents and queries using a local
    SentenceTransformer model, suitable for offline and privacy-preserving
    embeddings.

    :ivar model_name_or_path: Name or path of the SentenceTransformer model to use.
        Default is ``"BAAI/bge-large-en-v1.5"``.
    :ivar device: Device to use for the model (e.g., ``"cuda"``, ``"cpu"``).
        If ``None``, automatically selects available device.
    :ivar normalize_embeddings: Whether to normalize embeddings to unit length. Default: ``True``.
    :ivar show_progress_bar: Whether to show progress bar during encoding. Default: ``False``.
    :ivar model_kwargs: Additional keyword arguments to pass to SentenceTransformer initialization.
    """

    model_name_or_path: str = Field(
        default_factory=lambda: os.getenv("EMB_MODEL_NAME", "BAAI/bge-large-en-v1.5"),
        description="Name or path of the SentenceTransformer model.",
    )
    device: str | None = Field(
        default=None,
        description="Device to use for the model (e.g., 'cuda', 'cpu').",
    )
    normalize_embeddings: bool = Field(
        default=True,
        description="Whether to normalize embeddings to unit length.",
    )
    show_progress_bar: bool = Field(
        default=False,
        description="Whether to show progress bar during encoding.",
    )
    model_kwargs: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional keyword arguments for SentenceTransformer.",
    )

    _model: SentenceTransformer = PrivateAttr(default=None)

    @property
    def name(
            self,
    ) -> str:
        """Return ``"local:<model_name_or_path>"``."""
        return f"local:{self.model_name_or_path}"

    @property
    def model(
            self,
    ) -> SentenceTransformer:
        """Lazy-load and cache the SentenceTransformer model.

        The model is only initialized on first access, improving startup
        performance for cases where the encoder is instantiated but not
        immediately used.

        :return: The SentenceTransformer model instance.
        :rtype: SentenceTransformer
        """
        if self._model is None:
            self._model = SentenceTransformer(
                model_name_or_path=self.model_name_or_path,
                device=self.device,
                **self.model_kwargs,
            )
        return self._model

    def encode_document(
            self,
            sentences: str | list[str],
            **kwargs: Any,
    ) -> np.ndarray:
        """Encode documents using SentenceTransformer.

        :param sentences: Single document or list of documents to encode.
        :type sentences: str | list[str]
        :param kwargs: Additional keyword arguments passed to the model's encode method.
        :type kwargs: Any
        :return: Encoded document embeddings as numpy array with shape
            (embedding_dim,) for single sentence or (num_sentences, embedding_dim)
            for multiple sentences.
        :rtype: np.ndarray
        """
        sentences = sentences.lower() if isinstance(sentences, str) else [s.lower() for s in sentences]
        return self.model.encode(
            sentences=sentences,
            normalize_embeddings=self.normalize_embeddings,
            show_progress_bar=self.show_progress_bar,
            convert_to_numpy=True,
            convert_to_tensor=False,
            **kwargs,
        )

    def encode_query(
            self,
            sentences: str | list[str],
            **kwargs: Any,
    ) -> np.ndarray:
        """Encode queries using SentenceTransformer.

        :param sentences: Single query or list of queries to encode.
        :type sentences: str | list[str]
        :param kwargs: Additional keyword arguments passed to the model's encode method.
        :type kwargs: Any
        :return: Encoded query embeddings as numpy array with shape
            (embedding_dim,) for single sentence or (num_sentences, embedding_dim)
            for multiple sentences.
        :rtype: np.ndarray
        """
        sentences = sentences.lower() if isinstance(sentences, str) else [s.lower() for s in sentences]
        return self.model.encode(
            sentences=sentences,
            normalize_embeddings=self.normalize_embeddings,
            show_progress_bar=self.show_progress_bar,
            convert_to_numpy=True,
            convert_to_tensor=False,
            **kwargs,
        )


class EncoderLitellm(Encoder):
    """Encoder using litellm for embedding generation.

    This implementation calls the litellm embeddings API, supporting any
    model backend that litellm supports (OpenAI, Ollama, Azure, etc.).

    :ivar model_name: Model name with litellm prefix (e.g. ``"ollama/nomic-embed-text"``
        or ``"text-embedding-ada-002"``). Default override via ``EMB_MODEL_NAME``.
    :ivar api_base: Optional base URL for the embedding server (e.g. Ollama).
        When ``None``, litellm uses its default resolution. Override via ``OLLAMA_API_BASE``.
    :ivar normalize_embeddings: Whether to L2-normalize embeddings to unit length. Default: ``True``.
    :ivar batch_size: Max number of texts per API call. Default: ``32``.
    :ivar show_progress_bar: Whether to show a tqdm progress bar during batched embedding.
    """

    model_name: str = Field(
        default_factory=lambda: os.getenv("EMB_MODEL_NAME", "ollama/nomic-embed-text"),
        description="Embedding model name (with litellm prefix).",
    )
    api_base: str | None = Field(
        default_factory=lambda: os.getenv("OLLAMA_API_BASE"),
        description="Optional base URL for the embedding server.",
    )
    normalize_embeddings: bool = Field(
        default=True,
        description="Whether to L2-normalize embeddings to unit length.",
    )
    batch_size: int = Field(
        default=32,
        description="Max number of texts per Ollama API call.",
    )
    show_progress_bar: bool = Field(
        default=False,
        description="Whether to show a tqdm progress bar during batched embedding.",
    )

    @property
    def name(
            self,
    ) -> str:
        """Return ``"litellm:<model_name>"``."""
        return f"litellm:{self.model_name}"

    def _embed(
            self,
            texts: list[str],
    ) -> np.ndarray:
        """Call Ollama embeddings API via litellm, batching to stay within limits.

        :param texts: Texts to embed.
        :type texts: list[str]
        :return: Embedding matrix with shape ``(len(texts), embedding_dim)``.
        :rtype: np.ndarray
        """
        from litellm import embedding
        from tqdm.auto import tqdm

        offsets = range(0, len(texts), self.batch_size)
        batches = []
        for i in tqdm(offsets,
                desc="Embedding",
                disable=not self.show_progress_bar,
                dynamic_ncols=True,
        ):
            kwargs = dict(model=self.model_name, input=texts[i: i + self.batch_size])
            if self.api_base:
                kwargs["api_base"] = self.api_base
            response = embedding(**kwargs)
            batches.append(
                np.array(
                    [item["embedding"] for item in response.data],
                    dtype=np.float32,
                )
            )
        vectors = np.concatenate(batches, axis=0) if len(batches) > 1 else batches[0]
        if self.normalize_embeddings:
            norms = norm(vectors, axis=1, keepdims=True)
            norms = np.where(norms == 0, 1, norms)
            vectors = vectors / norms
        return vectors

    def encode_document(
            self,
            sentences: str | list[str],
            **kwargs: Any,
    ) -> np.ndarray:
        """Encode documents using Ollama embeddings.

        :param sentences: Single document or list of documents to encode.
        :type sentences: str | list[str]
        :param kwargs: Additional keyword arguments (unused, kept for API compatibility).
        :type kwargs: Any
        :return: Encoded document embeddings as numpy array with shape
            ``(embedding_dim,)`` for a single sentence or
            ``(num_sentences, embedding_dim)`` for multiple sentences.
        :rtype: np.ndarray
        """
        single = isinstance(sentences, str)
        texts = [sentences.lower()] if single else [s.lower() for s in sentences]
        vectors = self._embed(texts)
        return vectors[0] if single else vectors

    def encode_query(
            self,
            sentences: str | list[str],
            **kwargs: Any,
    ) -> np.ndarray:
        """Encode queries using litellm embeddings.

        :param sentences: Single query or list of queries to encode.
        :type sentences: str | list[str]
        :param kwargs: Additional keyword arguments (unused, kept for API compatibility).
        :type kwargs: Any
        :return: Encoded query embeddings as numpy array with shape
            ``(embedding_dim,)`` for a single sentence or
            ``(num_sentences, embedding_dim)`` for multiple sentences.
        :rtype: np.ndarray
        """
        single = isinstance(sentences, str)
        texts = [sentences.lower()] if single else [s.lower() for s in sentences]
        vectors = self._embed(texts)
        return vectors[0] if single else vectors


class EncoderFastembed(Encoder):
    """Encoder using FastEmbed for text embeddings.

    This implementation uses the FastEmbed library for fast, lightweight
    text embedding generation.

    :ivar model_name: FastEmbed model name. Default is ``"BAAI/bge-small-en-v1.5"``.
    :ivar model_kwargs: Additional keyword arguments for FastEmbed TextEmbedding initialization.
    """

    model_name: str = Field(
        default="BAAI/bge-small-en-v1.5",
        description="FastEmbed model name.",
    )
    model_kwargs: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional keyword arguments for FastEmbed TextEmbedding.",
    )

    _model: Any = PrivateAttr(default=None)

    @property
    def name(
            self,
    ) -> str:
        """Return ``"fastembed:<model_name>"``."""
        return f"fastembed:{self.model_name}"

    @property
    def model(
            self,
    ) -> Any:
        """Lazy-load and cache the FastEmbed TextEmbedding model.

        :return: The FastEmbed TextEmbedding model instance.
        :raises ImportError: If the fastembed library is not installed.
        """
        if self._model is None:
            try:
                from fastembed import TextEmbedding
            except ImportError:
                raise ImportError(
                    "fastembed is required to use EncoderFastembed."
                    " Install it with `pip install -U fastembed`."
                )
            self._model = TextEmbedding(model_name=self.model_name, **self.model_kwargs)
        return self._model

    def encode_document(
            self,
            sentences: str | list[str],
            **kwargs: Any,
    ) -> np.ndarray:
        """Encode documents using FastEmbed.

        :param sentences: Single document or list of documents to encode.
        :type sentences: str | list[str]
        :param kwargs: Additional keyword arguments passed to the embed method.
        :type kwargs: Any
        :return: Encoded document embeddings as numpy array.
        :rtype: np.ndarray
        """
        if isinstance(sentences, str):
            sentences = [sentences]
        return np.array(list(self.model.embed(sentences, **kwargs)))

    def encode_query(
            self,
            sentences: str | list[str],
            **kwargs: Any,
    ) -> np.ndarray:
        """Encode queries using FastEmbed.

        :param sentences: Single query or list of queries to encode.
        :type sentences: str | list[str]
        :param kwargs: Additional keyword arguments passed to the embed method.
        :type kwargs: Any
        :return: Encoded query embeddings as numpy array.
        :rtype: np.ndarray
        """
        if isinstance(sentences, str):
            sentences = [sentences]
        return np.array(list(self.model.embed(sentences, **kwargs)))
