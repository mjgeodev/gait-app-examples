from __future__ import annotations

import sys

from .observer import ObserverBase


class ObserverLoguru(ObserverBase):
    """Loguru observer that logs messages using the loguru library.

    Uses ObserverBase for unified message formatting with category prefixes.
    Messages are logged with proper traceback handling for exception categories.
    """

    def __init__(
            self,
            level: str = "INFO",
            category_len: int = 10,
    ) -> None:
        """Initialize ObserverLoguru.

        :param level: Logging level (default 'INFO').
        :param category_len: Maximum length of the category prefix (default 10).
        """
        try:
            import loguru
        except ImportError:
            raise ImportError("Please run `pip install loguru` to use ObserverLoguru.")
        self.logger = loguru.logger
        self.category_len = category_len
        self.logger.remove()

        self.logger.add(
            sys.stderr,
            format="{time:HH:mm:ss} | {level} | {message}",
            filter="gait",
            level=level,
        )

    def __enter__(
            self,
    ) -> "ObserverLoguru":
        """Enter a context manager.

        :return: An ObserverLoguru instance.
        """
        return self

    def __exit__(
            self,
            _exc_type,
            _exc_val,
            _exc_tb,
    ) -> bool:
        """Exit a context manager.

        Close open resources.
        """
        if self.logger is not None:
            self.logger.complete()
        return False

    async def __aenter__(
            self,
    ) -> "ObserverLoguru":
        """Enter an async context manager.

        :return: An ObserverLoguru instance.
        """
        return self

    async def __aexit__(
            self,
            _exc_type,
            _exc_val,
            _exc_tb,
    ) -> bool:
        """Exit an async context manager.

        Close open resources.
        """
        if self.logger is not None:
            self.logger.complete()
        return False

    def _emit(
            self,
            formatted_message: str,
            category: str | None = None,
            is_exception: bool = False,
            **kwargs,
    ) -> None:
        """Emit the formatted message to the loguru logging system.

        Exception events use logger.exception() for traceback, others use logger.info().

        :param formatted_message: The already formatted message.
        :param category: The event category.
        :param is_exception: Whether this is an exception event.
        :param kwargs: Additional event metadata.
        """
        if is_exception:
            self.logger.exception(formatted_message)
        else:
            self.logger.info(formatted_message)
