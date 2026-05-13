from __future__ import annotations

import asyncio
import csv
import json
import os
from pathlib import Path

from .feedback import Feedback
from .feedback_manager import FeedbackManager
from ..utils import get_filesystem


_FIELDS = list(Feedback.model_fields.keys())


def _row_to_feedback(row: dict) -> Feedback:
    """Convert a CSV DictReader row to a Feedback instance."""
    comment = row["feedback_comment"]
    return Feedback(
        feedback_id=row["feedback_id"],
        feedback_dt=row["feedback_dt"],
        kb_name=row["kb_name"],
        prompt=row["prompt"],
        response=json.loads(row["response"]) if row["response"] else {},
        feedback_comment=comment if comment else None,
    )


class FeedbackCSV(FeedbackManager):
    """CSV-based implementation of FeedbackManager.

    Note: This backend uses an asyncio.Lock for per-instance concurrency safety,
    but does not provide cross-process file locking. Suitable for single-process
    deployments only.
    """

    def __init__(
            self,
            csv_path: str | Path,
    ) -> None:
        """Initialize the CSV feedback manager.

        :param csv_path: Path to the CSV file.
        """
        self.csv_path = os.path.expanduser(str(csv_path))
        self.csv_fs = get_filesystem(self.csv_path)
        self._lock = asyncio.Lock()

        # Ensure the CSV file exists and has the correct header
        if not self.csv_fs.exists(self.csv_path):
            with self.csv_fs.open(path=self.csv_path, mode="w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(_FIELDS)

    def _add(self, feedback: Feedback) -> None:
        with self.csv_fs.open(self.csv_path, mode="a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(
                [
                    feedback.feedback_id,
                    feedback.feedback_dt.isoformat(),
                    feedback.kb_name,
                    feedback.prompt,
                    json.dumps(feedback.response, ensure_ascii=False),
                    feedback.feedback_comment or "",
                ]
            )

    async def add_feedback(
            self,
            feedback: Feedback,
    ) -> None:
        """Add a new feedback entry to the CSV file.

        :param feedback: The Feedback object to store.
        """
        async with self._lock:
            await asyncio.to_thread(self._add, feedback)

    def _list_all(self, kb_name: str | None) -> list[Feedback]:
        feedbacks = []
        with self.csv_fs.open(self.csv_path, mode="r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                if kb_name is not None and row["kb_name"] != kb_name:
                    continue
                feedbacks.append(_row_to_feedback(row))
        return feedbacks

    async def list_all_feedbacks(
            self,
            kb_name: str | None = None,
    ) -> list[Feedback]:
        """Retrieve all feedback entries from the CSV file, optionally filtered by knowledge base name.

        :param kb_name: If provided, only return feedbacks matching this knowledge base name.
        :return: A list of Feedback objects.
        """
        async with self._lock:
            return await asyncio.to_thread(self._list_all, kb_name)

    def _get(self, feedback_id: str) -> Feedback | None:
        with self.csv_fs.open(self.csv_path, mode="r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                if row["feedback_id"] == feedback_id:
                    return _row_to_feedback(row)
        return None

    async def get_feedback(
            self,
            feedback_id: str,
    ) -> Feedback | None:
        """Retrieve a specific feedback entry by ID.

        :param feedback_id: The ID of the feedback to retrieve.
        :return: The Feedback object if found, None otherwise.
        """
        async with self._lock:
            return await asyncio.to_thread(self._get, feedback_id)

    def _delete(self, feedback_id: str) -> bool:
        rows = []
        found = False
        with self.csv_fs.open(self.csv_path, mode="r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                if row["feedback_id"] == feedback_id:
                    found = True
                else:
                    rows.append(row)

        if found:
            with self.csv_fs.open(self.csv_path, mode="w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=_FIELDS)
                writer.writeheader()
                writer.writerows(rows)
        return found

    async def delete_feedback(
            self,
            feedback_id: str,
    ) -> bool:
        """Permanently delete a feedback entry.

        :param feedback_id: The ID of the feedback to delete.
        :return: True if the entry was found and deleted, False if the ID was not found.
        """
        async with self._lock:
            return await asyncio.to_thread(self._delete, feedback_id)
