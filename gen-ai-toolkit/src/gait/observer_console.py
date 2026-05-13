from __future__ import annotations

from dataclasses import dataclass

from .observer import ObserverBase


@dataclass(slots=True, frozen=True)
class ObserverConsole(ObserverBase):
    """Console observer that prints events to the console.

    Uses ObserverBase for unified message formatting with category prefixes.
    Outputs formatted messages directly to standard output.
    """

    # The maximum length of the category prefix.
    category_len: int = 10

    def _emit(
            self,
            formatted_message: str,
            category: str | None = None,
            is_exception: bool = False,
            **kwargs,
    ) -> None:
        """Emit the formatted message to console (stdout).

        :param formatted_message: The already formatted message with category prefix.
        :param category: The event category.
        :param is_exception: Whether this is an exception event.
        :param kwargs: Additional event metadata.
        """
        print(formatted_message)
