from __future__ import annotations

import logging
import threading
from abc import ABC, abstractmethod
from functools import wraps
from typing import Callable, Generic, Iterator, TypeVar

T = TypeVar("T")
U = TypeVar("U")

logger = logging.getLogger(__name__)


class Option(Generic[T], ABC):
    """
    Abstract base class for Option monad implementation.
    Represents a value that may or may not exist.
    """

    @abstractmethod
    def is_some(
            self,
    ) -> bool:
        """Check if this Option contains a value."""
        pass

    @abstractmethod
    def is_empty(
            self,
    ) -> bool:
        """Check if this Option is empty."""
        pass

    @abstractmethod
    def map(
            self,
            func: Callable[[T], U],
    ) -> Option[U]:
        """
        Apply a function to the contained value if it exists.
        This is the functor operation.
        """
        pass

    @abstractmethod
    def flat_map(
            self,
            func: Callable[[T], Option[U]],
    ) -> Option[U]:
        """
        Apply a function that returns an Option to the contained value.
        This is the monadic bind operation (>>=).
        """
        pass

    @abstractmethod
    def filter(
            self,
            predicate: Callable[[T], bool],
    ) -> Option[T]:
        """Filter the Option based on a predicate."""
        pass

    @abstractmethod
    def get_or_else(
            self,
            default: U,
    ) -> T | U:
        """Get the value or return a default."""
        pass

    @abstractmethod
    def or_else(
            self,
            alternative: Option[T],
    ) -> Option[T]:
        """Return this Option if it has a value, otherwise return alternative."""
        pass

    def __bool__(
            self,
    ) -> bool:
        """Make Option work with boolean contexts."""
        return self.is_some()

    def __iter__(
            self,
    ) -> Iterator[T]:
        """Make Option iterable (yields 0 or 1 elements)."""
        if self.is_some():
            yield self.get()

    @abstractmethod
    def get(
            self,
    ) -> T:
        """Get the value (unsafe - throws exception if None)."""
        pass


class Some(Option[T]):
    """Represents an Option that contains a value."""
    __slots__ = ("_value",)

    def __init__(
            self,
            value: T,
    ):
        if value is None:
            raise ValueError("Some cannot contain None. Use Empty instead.")
        self._value = value

    def is_some(
            self,
    ) -> bool:
        return True

    def is_empty(
            self,
    ) -> bool:
        return False

    def map(
            self,
            func: Callable[[T], U],
    ) -> Option[U]:
        try:
            result = func(self._value)
            return Some(result) if result is not None else Empty()
        except Exception as e:
            logger.exception("Exception in Some.map: %s", e)
            return Empty()

    def flat_map(
            self,
            func: Callable[[T], Option[U]],
    ) -> Option[U]:
        try:
            return func(self._value)
        except Exception as e:
            logger.exception("Exception in Some.flat_map: %s", e)
            return Empty()

    def filter(
            self,
            predicate: Callable[[T], bool],
    ) -> Option[T]:
        try:
            return self if predicate(self._value) else Empty()
        except Exception as e:
            logger.exception("Exception in Some.filter: %s", e)
            return Empty()

    def get_or_else(
            self,
            default: U,
    ) -> T:
        return self._value

    def or_else(
            self,
            alternative: Option[T],
    ) -> Option[T]:
        return self

    def get(
            self,
    ) -> T:
        return self._value

    def __eq__(
            self,
            other,
    ) -> bool:
        return isinstance(other, Some) and self._value == other._value

    def __repr__(
            self,
    ) -> str:
        return f"Some({self._value!r})"

    def __hash__(
            self,
    ) -> int:
        return hash(("Some", self._value))


class Empty(Option[T]):
    """Represents an empty Option."""

    _instance = None
    _lock = threading.Lock()

    def __new__(
            cls,
    ):
        # Singleton pattern for Empty
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def is_some(
            self,
    ) -> bool:
        return False

    def is_empty(
            self,
    ) -> bool:
        return True

    def map(
            self,
            func: Callable[[T], U],
    ) -> Option[U]:
        return Empty()

    def flat_map(
            self,
            func: Callable[[T], Option[U]],
    ) -> Option[U]:
        return Empty()

    def filter(
            self,
            predicate: Callable[[T], bool],
    ) -> Option[T]:
        return Empty()

    def get_or_else(
            self,
            default: U,
    ) -> U:
        return default

    def or_else(
            self,
            alternative: Option[T],
    ) -> Option[T]:
        return alternative

    def get(
            self,
    ) -> T:
        raise ValueError("Cannot get value from Empty")

    def __eq__(
            self,
            other,
    ) -> bool:
        return isinstance(other, Empty)

    def __repr__(
            self,
    ) -> str:
        return "Empty"

    def __hash__(
            self,
    ) -> int:
        return hash("Empty")


# Convenience functions for creating Options

def some(
        value: T,
) -> Option[T]:
    """Create a Some with the given value."""
    return Some(value)


def empty() -> Option[T]:
    """Create an Empty."""
    return Empty()


def option(
        value: T,
) -> Option[T]:
    """Create an Option from a value (Some if not None, Empty if None)."""
    return Some(value) if value is not None else Empty()


def safe(
        func: Callable[..., T],
) -> Callable[..., Option[T]]:
    """
    Decorator to make a function return an Option instead of potentially raising exceptions.
    """

    @wraps(func)
    def wrapper(
            *args,
            **kwargs,
    ) -> Option[T]:
        try:
            result = func(*args, **kwargs)
            return option(result)
        except Exception as e:
            logger.exception("Exception in safe wrapper for %s: %s", func.__name__, e)
            return empty()

    return wrapper
