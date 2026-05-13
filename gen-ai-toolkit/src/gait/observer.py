from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Self


class Observer(ABC):

    @abstractmethod
    def __call__(
            self,
            message: str,
            category: str | None = None,
            **kwargs,
    ) -> None:
        """Abstract method to handle observer events.

        Supported categories: 'start', 'end', 'iteration', 'content', 'function',
        'observation', 'exception', 'agent_start', 'agent_end', 'handoff'

        :param message: The formatted message for the event.
        :param category: Event category/type.
        :param kwargs: Additional keyword arguments for the event.
        """
        pass

    @abstractmethod
    async def acall(
            self,
            message: str,
            category: str | None = None,
            **kwargs,
    ) -> None:
        """Abstract async method to handle observer events.

        Supported categories: 'start', 'end', 'iteration', 'content', 'function',
        'observation', 'exception', 'agent_start', 'agent_end', 'handoff'

        :param message: The formatted message for the event.
        :param category: Event category/type.
        :param kwargs: Additional keyword arguments for the event.
        """
        pass

    def __enter__(
            self,
    ) -> Self:
        """Enter a context manager.

        :return: Self.
        """
        return self

    def __exit__(
            self,
            _exc_type,
            _exc_val,
            _exc_tb,
    ) -> bool:
        """Exit a context manager.

        :return: False to propagate any exceptions.
        """
        return False

    async def __aenter__(
            self,
    ) -> Self:
        """Enter an async context manager.

        :return: Self.
        """
        return self

    async def __aexit__(
            self,
            _exc_type,
            _exc_val,
            _exc_tb,
    ) -> bool:
        """Exit an async context manager.

        :return: False to propagate any exceptions.
        """
        return False

    @classmethod
    def instance(
            cls,
    ) -> "Observer":
        """Create an instance of an Observer.

        :return: An instance of ObserverConsole.
        """
        from .observer_console import ObserverConsole
        return ObserverConsole()


@dataclass(slots=True, frozen=True)
class ObserverNoop(Observer):
    """No-op GAIT observer."""

    def __call__(
            self,
            message: str,
            category: str | None = None,
            **kwargs,
    ) -> None:
        return

    async def acall(
            self,
            message: str,
            category: str | None = None,
            **kwargs,
    ) -> None:
        return


class ObserverBase(Observer):
    """Base class for concrete observer implementations with unified message formatting.

    This class provides common functionality for formatting observer event messages
    with category prefixes and default message handling, reducing code duplication
    across concrete observer implementations (Console, Logging, Loguru, etc.).

    Concrete implementations should:
    1. Set the `category_len` attribute for prefix width (default: 10)
    2. Override `_emit()` to define how to output formatted messages
    3. Optionally override `_handle_exception()` for exception-specific behavior

    The message formatting follows this pattern:
    - If a category is provided: "[category       ] message"
    - If no category: "message"
    - If a message is None/empty: "No message"
    """

    category_len: int = 10

    def _prepare_message(
            self,
            message: str,
    ) -> str:
        """Prepare the message for output, using default if empty.

        :param message: The message to prepare.
        :return: The message or 'No message' if a message is None or empty.
        """
        return message if message else "No message"

    def _format_message(
            self,
            message: str,
            category: str | None = None,
    ) -> str:
        """Format the message with category prefix based on category_len.

        Produces formatted output:
        - "[category    ] message" if a category is provided
        - "message" if no category

        :param message: The message to format.
        :param category: Optional category prefix.
        :return: The formatted message.
        """
        _msg = self._prepare_message(message)
        if category:
            _cat = f"[{category[:self.category_len]:<{self.category_len}}] "
            return _cat + _msg
        return _msg

    @abstractmethod
    def _emit(
            self,
            formatted_message: str,
            category: str | None = None,
            is_exception: bool = False,
            **kwargs,
    ) -> None:
        """Emit the formatted message to the appropriate output.

        Concrete implementations override this to define output behavior
        (print to console, log to file, send to service, etc.).

        :param formatted_message: The formatted message ready for output.
        :param category: The event category (may be used for routing).
        :param is_exception: True if this is an exception event.
        :param kwargs: Additional event metadata.
        """
        pass

    def __call__(
            self,
            message: str,
            category: str | None = None,
            **kwargs,
    ) -> None:
        """Handle observer events with unified message formatting.

        :param message: The event message.
        :param category: Optional category for the event.
        :param kwargs: Additional event metadata.
        """
        is_exception = category == "exception"
        formatted_message = self._format_message(message, None if is_exception else category)
        self._emit(formatted_message, category=category, is_exception=is_exception, **kwargs)

    async def acall(
            self,
            message: str,
            category: str | None = None,
            **kwargs,
    ) -> None:
        """Handle async observer events with unified message formatting.

        Default implementation delegates to synchronous __call__.
        Override in subclasses for true async behavior.

        :param message: The event message.
        :param category: Optional category for the event.
        :param kwargs: Additional event metadata.
        """
        self.__call__(message, category=category, **kwargs)
