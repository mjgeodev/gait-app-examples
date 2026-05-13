from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

from .feedback import Feedback
from .feedback_manager import FeedbackManager
from ..utils import get_filesystem


class FeedbackJSON(FeedbackManager):
    """JSON-based implementation of FeedbackManager.

    Note: This backend uses an asyncio.Lock for per-instance concurrency safety,
    but does not provide cross-process file locking. Suitable for single-process
    deployments only.
    """

    def __init__(
            self,
            json_path: str | Path,
    ) -> None:
        """Initialize the JSON feedback manager.

        :param json_path: Path to the JSON file.
        """
        self.json_path = os.path.expanduser(str(json_path))
        self.json_fs = get_filesystem(self.json_path)
        self._lock = asyncio.Lock()

        # Ensure the JSON file exists with an empty list
        if not self.json_fs.exists(self.json_path):
            with self.json_fs.open(path=self.json_path, mode="w", encoding="utf-8") as file:
                json.dump([], file, ensure_ascii=False)

    def _read_all(self) -> list[Feedback]:
        """Read all feedback entries from the JSON file."""
        with self.json_fs.open(self.json_path, mode="r", encoding="utf-8") as file:
            data = json.load(file)
        return [Feedback.model_validate(entry) for entry in data]

    def _write_all(self, feedbacks: list[Feedback]) -> None:
        """Write all feedback entries to the JSON file."""
        data = [fb.model_dump(mode="json") for fb in feedbacks]
        with self.json_fs.open(self.json_path, mode="w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

    async def add_feedback(
            self,
            feedback: Feedback,
    ) -> None:
        """Add a new feedback entry to the JSON file.

        :param feedback: The Feedback object to store.
        """
        async with self._lock:
            def _add():
                feedbacks = self._read_all()
                feedbacks.append(feedback)
                self._write_all(feedbacks)
            await asyncio.to_thread(_add)

    async def list_all_feedbacks(
            self,
            kb_name: str | None = None,
    ) -> list[Feedback]:
        """Retrieve all feedback entries from the JSON file, optionally filtered by knowledge base name.

        :param kb_name: If provided, only return feedbacks matching this knowledge base name.
        :return: A list of Feedback objects.
        """
        async with self._lock:
            feedbacks = await asyncio.to_thread(self._read_all)
        if kb_name is not None:
            feedbacks = [fb for fb in feedbacks if fb.kb_name == kb_name]
        return feedbacks

    async def get_feedback(
            self,
            feedback_id: str,
    ) -> Feedback | None:
        """Retrieve a specific feedback entry by ID.

        :param feedback_id: The ID of the feedback to retrieve.
        :return: The Feedback object if found, None otherwise.
        """
        async with self._lock:
            feedbacks = await asyncio.to_thread(self._read_all)
        for fb in feedbacks:
            if fb.feedback_id == feedback_id:
                return fb
        return None

    async def delete_feedback(
            self,
            feedback_id: str,
    ) -> bool:
        """Permanently delete a feedback entry.

        :param feedback_id: The ID of the feedback to delete.
        :return: True if the entry was found and deleted, False if the ID was not found.
        """
        async with self._lock:
            def _delete() -> bool:
                feedbacks = self._read_all()
                filtered = [fb for fb in feedbacks if fb.feedback_id != feedback_id]
                if len(filtered) == len(feedbacks):
                    return False
                self._write_all(filtered)
                return True
            return await asyncio.to_thread(_delete)
