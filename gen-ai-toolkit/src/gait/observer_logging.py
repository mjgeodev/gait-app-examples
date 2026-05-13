from __future__ import annotations

import logging
from dataclasses import dataclass, field

from .observer import ObserverBase


@dataclass(slots=True)
class ObserverLogging(ObserverBase):
    """Logging observer that logs messages using Python's logging module.

    Uses ObserverBase for unified message formatting with category prefixes.
    Messages are logged at INFO level, with exception categories using logger.exception()
    for proper traceback handling.
    """

    # The maximum length of the category prefix.
    category_len: int = 10
    level: int = logging.INFO
    logger: logging.Logger = field(default_factory=lambda: logging.getLogger('ObserverLogging'))

    def __post_init__(
            self,
    ) -> None:
        self.logger.setLevel(self.level)

    def _emit(
            self,
            formatted_message: str,
            category: str | None = None,
            is_exception: bool = False,
            **kwargs,
    ) -> None:
        """Emit the formatted message to the logging system.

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
