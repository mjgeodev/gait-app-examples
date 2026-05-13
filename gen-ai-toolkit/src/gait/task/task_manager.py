# -*- coding: utf-8 -*-
"""Abstract TaskManager and in-memory implementation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Self

from ..utils import generate_small_uuid
from .task_info import TaskInfo, TaskStatus


class TaskManager(ABC):
    """Abstract base class for managing background tasks."""

    @classmethod
    def instance(
            cls,
    ) -> TaskManager:
        """Return a new in-memory task manager instance."""
        return TaskManagerInMemory()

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
    async def create_task(
            self,
            message: str,
    ) -> str:
        """Create a new pending task and return its ID.

        :param message: Initial task message.
        :return: The unique task identifier.
        """
        pass

    @abstractmethod
    async def update_task_status(
            self,
            task_id: str,
            status: TaskStatus,
            message: str | None = None,
            error: str | None = None,
    ) -> None:
        """Update the status of a background task.

        :param task_id: The unique task identifier.
        :param status: The new task status.
        :param message: Optional status message.
        :param error: Optional error message if task failed.
        """
        pass

    @abstractmethod
    async def get_task(
            self,
            task_id: str,
    ) -> TaskInfo | None:
        """Get task info by ID, or None if not found.

        :param task_id: The unique task identifier.
        :return: The TaskInfo if found, None otherwise.
        """
        pass

    @abstractmethod
    async def delete_task(
            self,
            task_id: str,
    ) -> bool:
        """Delete a task from the store.

        :param task_id: The unique task identifier.
        :return: True if deleted, False if not found.
        """
        pass

    @abstractmethod
    async def list_tasks(
            self,
    ) -> list[TaskInfo]:
        """List all tasks.

        :return: A list of TaskInfo objects.
        """
        pass

    async def close(
            self,
    ) -> None:
        """Close the task manager and release resources."""
        pass


class TaskManagerInMemory(TaskManager):
    """In-memory implementation of TaskManager.

    Task information is stored in a per-process dictionary and will be
    lost on application restart.
    """

    def __init__(
            self,
    ) -> None:
        self._tasks: dict[str, TaskInfo] = {}

    async def create_task(
            self,
            message: str,
    ) -> str:
        task_id = generate_small_uuid()
        self._tasks[task_id] = TaskInfo(
            task_id=task_id,
            status=TaskStatus.PENDING,
            message=message,
            started_at=datetime.now(timezone.utc),
        )
        return task_id

    async def update_task_status(
            self,
            task_id: str,
            status: TaskStatus,
            message: str | None = None,
            error: str | None = None,
    ) -> None:
        if task_id in self._tasks:
            info = self._tasks[task_id]
            info.status = status
            if message is not None:
                info.message = message
            if error is not None:
                info.error = error
            if status in (TaskStatus.COMPLETED, TaskStatus.FAILED):
                info.completed_at = datetime.now(timezone.utc)

    async def get_task(
            self,
            task_id: str,
    ) -> TaskInfo | None:
        return self._tasks.get(task_id)

    async def delete_task(
            self,
            task_id: str,
    ) -> bool:
        if task_id in self._tasks:
            del self._tasks[task_id]
            return True
        return False

    async def list_tasks(
            self,
    ) -> list[TaskInfo]:
        return list(self._tasks.values())
