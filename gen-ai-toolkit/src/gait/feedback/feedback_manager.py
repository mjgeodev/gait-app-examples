from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Self

from .feedback import Feedback

FEEDBACK_PROVIDERS = ("csv", "json", "sqlite", "postgresql")


class FeedbackManager(ABC):
    """Abstract base class for managing feedback storage and retrieval."""

    @staticmethod
    def create(
            provider: str,
            **kwargs: Any,
    ) -> FeedbackManager:
        """Create a FeedbackManager instance for the given provider.

        :param provider: One of "csv", "json", "sqlite", or "postgresql".
        :param kwargs: Provider-specific arguments forwarded to the constructor.
            - csv: ``csv_path`` (str | Path)
            - json: ``json_path`` (str | Path)
            - sqlite: ``db_url`` (str, optional), ``schema`` (str | None)
            - postgresql: ``db_url`` (str, required), ``schema`` (str | None)
        :return: A concrete FeedbackManager instance.
        """
        if provider == "csv":
            from .feedback_csv import FeedbackCSV
            return FeedbackCSV(**kwargs)

        if provider == "json":
            from .feedback_json import FeedbackJSON
            return FeedbackJSON(**kwargs)

        if provider == "sqlite":
            from .feedback_sql import FeedbackSQL, FEEDBACK_PREFIXES
            if "db_url" not in kwargs:
                kwargs["db_url"] = f"{FEEDBACK_PREFIXES['sqlite']}feedback.db"
            return FeedbackSQL(**kwargs)

        if provider == "postgresql":
            from .feedback_sql import FeedbackSQL
            if "db_url" not in kwargs:
                raise ValueError("db_url is required for postgresql provider.")
            return FeedbackSQL(**kwargs)

        raise ValueError(f"Unknown feedback provider: {provider!r}. Use one of {FEEDBACK_PROVIDERS}.")

    async def __aenter__(
            self,
    ) -> Self:
        """Enter the asynchronous context manager."""
        return self

    async def __aexit__(
            self,
            exc_type,
            exc_val,
            exc_tb,
    ) -> bool:
        """Exit the asynchronous context manager."""
        await self.close()
        return False

    @abstractmethod
    async def add_feedback(
            self,
            feedback: Feedback,
    ) -> None:
        """Add a new feedback entry.

        :param feedback: The Feedback object to store.
        """
        pass

    @abstractmethod
    async def list_all_feedbacks(
            self,
            kb_name: str | None = None,
    ) -> list[Feedback]:
        """Retrieve all feedback entries, optionally filtered by knowledge base name.

        :param kb_name: If provided, only return feedbacks matching this knowledge base name.
        :return: A list of Feedback objects.
        """
        pass

    @abstractmethod
    async def get_feedback(
            self,
            feedback_id: str,
    ) -> Feedback | None:
        """Retrieve a specific feedback entry by ID.

        :param feedback_id: The ID of the feedback to retrieve.
        :return: The Feedback object if found, None otherwise.
        """
        pass

    @abstractmethod
    async def delete_feedback(
            self,
            feedback_id: str,
    ) -> bool:
        """Permanently delete a feedback entry.

        :param feedback_id: The ID of the feedback to delete.
        :return: True if the entry was found and deleted, False if the ID was not found.
        """
        pass

    async def close(
            self,
    ) -> None:
        """Close the feedback manager and release all allocated resources.

        This method should be called when the feedback manager is no longer needed
        to ensure proper cleanup of database connections and other resources.
        """
        pass
