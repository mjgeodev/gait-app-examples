"""Scratchpad implementations for session-based state management.

This module provides abstract and concrete implementations of scratchpads, which are key-value stores
designed to maintain session-scoped state across multiple function calls, agent interactions, and
workflow executions. Scratchpads support both synchronous and asynchronous access patterns.

Classes:
    Scratchpad: Abstract base class providing both synchronous and asynchronous access.
    ScratchpadInMemory: Concrete in-memory implementation of Scratchpad.

Constants:
    __SCRATCHPAD__: Special parameter name used to inject scratchpad into function calls.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import suppress
from typing import Any, Iterator, Self

__SCRATCHPAD__ = "scratchpad"


class Scratchpad(ABC):
    """Abstract base class for synchronous scratchpad implementations.

    A scratchpad is a session-scoped key-value store that maintains intermediate results and state
    across multiple function calls, agent interactions, and workflow executions. It provides both
    attribute-style and dictionary-style access patterns, as well as context manager support for
    proper resource management.

    Scratchpads are typically used in agent frameworks and flows to:

    - Store intermediate computation results
    - Share context between sequential function calls
    - Maintain conversation state and metadata
    - Track workflow execution progress

    Subclasses must implement all abstract methods to define storage and retrieval behavior.
    The concrete implementation determines how data is persisted (in-memory, database, etc.).

    Note:
        All implementations should support both attribute access (e.g., ``scratchpad.key``)
        and dictionary access (e.g., ``scratchpad['key']``) for flexibility.
    """

    def __enter__(
            self,
    ) -> Self:
        """Enter a context manager.

        Enables use of Scratchpad instances with the ``with`` statement for
        automatic resource management.

        :return: The Scratchpad instance.
        :rtype: Scratchpad
        """
        return self

    def __exit__(
            self,
            exc_type,
            exc_val,
            exc_tb,
    ) -> bool:
        """Exit a context manager.

        Ensures cleanup of open resources when exiting a ``with`` block.
        Called automatically whether the block exits normally or via exception.

        :param exc_type: The exception type if an exception occurred in the context.
        :type exc_type: type
        :param exc_val: The exception instance if an exception occurred.
        :type exc_val: Exception
        :param exc_tb: The exception traceback.
        :type exc_tb: traceback
        :return: None (exceptions are not suppressed)
        """
        self.close()
        return False

    async def __aenter__(
            self,
    ) -> Self:
        """Enter an async context manager.

        Enables use of Scratchpad instances with the ``async with`` statement for
        automatic async resource management.

        :return: The Scratchpad instance.
        :rtype: Scratchpad
        """
        return self

    async def __aexit__(
            self,
            exc_type,
            exc_val,
            exc_tb,
    ) -> bool:
        """Exit an async context manager.

        Ensures cleanup of open resources when exiting an ``async with`` block.
        Called automatically whether the block exits normally or via exception.

        :param exc_type: The exception type if an exception occurred in the context.
        :type exc_type: type
        :param exc_val: The exception instance if an exception occurred.
        :type exc_val: Exception
        :param exc_tb: The exception traceback.
        :type exc_tb: traceback
        :return: None (exceptions are not suppressed)
        """
        await self.close_async()
        return False

    def __del__(
            self,
    ):
        """Delete a Scratchpad instance.

        Ensures cleanup of open resources during garbage collection.
        This is a fallback mechanism for cases where the context manager is not used.
        """
        with suppress(Exception):
            self.close()

    @abstractmethod
    def to_dict(
            self,
    ) -> dict[str, Any]:
        """Get all key-value pairs from the scratchpad as a dictionary.

        Returns a shallow copy of all stored key-value pairs.
        Useful for serialization and debugging.

        :return: Dictionary containing all scratchpad key-value pairs.
        :rtype: dict[str, Any]
        """

    @abstractmethod
    def __iter__(
            self,
    ) -> Iterator[str]:
        """Iterate over keys in the scratchpad.

        Enables iteration over scratchpad keys using for loops.

        :return: An iterator of keys.
        :rtype: Iterator[str]
        """

    @abstractmethod
    def __len__(
            self,
    ) -> int:
        """Return the number of entries in the scratchpad.

        :return: The number of key-value pairs stored.
        :rtype: int
        """

    @abstractmethod
    def __contains__(
            self,
            key: str,
    ) -> bool:
        """Check if a key exists in the scratchpad.

        :param key: The key to check.
        :type key: str
        :return: True if the key exists, False otherwise.
        :rtype: bool
        """

    @abstractmethod
    def __setattr__(
            self,
            key: str,
            value: Any,
    ) -> None:
        """Set an attribute on the scratchpad using attribute-style access.

        Stores a value using attribute notation (e.g., ``scratchpad.key = value``).
        This provides an alternative to dictionary-style access.

        :param key: The attribute name to set.
        :type key: str
        :param value: The value to store.
        :type value: Any
        """

    @abstractmethod
    def __getattr__(
            self,
            key: str,
    ) -> Any:
        """Get an attribute from the scratchpad using attribute-style access.

        Retrieves a value using attribute notation (e.g., ``value = scratchpad.key``).
        Raises ``AttributeError`` if the key does not exist.
        Use ``get()`` for safe access with a default.

        :param key: The attribute name to retrieve.
        :type key: str
        :return: The stored value.
        :raises AttributeError: If the key does not exist.
        """

    @abstractmethod
    def __setitem__(
            self,
            key: str,
            value: Any,
    ) -> None:
        """Put a key-value pair into the scratchpad using dictionary-style access.

        Stores a value using dictionary notation (e.g., ``scratchpad['key'] = value``).

        :param key: The key to store.
        :type key: str
        :param value: The value to associate with the key.
        :type value: Any
        """

    @abstractmethod
    def __getitem__(
            self,
            key: str,
    ) -> Any:
        """Get a value from the scratchpad using dictionary-style access.

        Retrieves a value using dictionary notation (e.g., ``value = scratchpad['key']``).
        Raises ``KeyError`` if the key does not exist.
        Use ``get()`` for safe access with a default.

        :param key: The key to retrieve.
        :type key: str
        :return: The stored value.
        :raises KeyError: If the key does not exist.
        """

    @abstractmethod
    def get(
            self,
            key: str,
            default: Any = None,
    ) -> Any:
        """Get a value from the scratchpad with a default fallback.

        Safely retrieves a value, returning a default value if the key does not exist.
        This follows the same pattern as dict.get().

        :param key: The key to retrieve.
        :type key: str
        :param default: The default value to return if the key is not found. Defaults to None.
        :type default: Any
        :return: The stored value, or the default if the key does not exist.
        :rtype: Any
        """

    @abstractmethod
    async def get_async(
            self,
            key: str,
            default: Any = None,
    ) -> Any:
        """Asynchronously get a value from the scratchpad with a default fallback.

        :param key: The key to retrieve.
        :type key: str
        :param default: The default value to return if the key is not found. Defaults to None.
        :type default: Any
        :return: The stored value, or the default if the key does not exist.
        :rtype: Any
        """

    @abstractmethod
    def set(
            self,
            key: str,
            value: Any,
    ) -> None:
        """Set a value on the scratchpad.

        Stores a value using a method call (e.g., ``scratchpad.set("key", value)``).
        This provides an alternative to attribute and dictionary-style access.

        :param key: The key to set.
        :type key: str
        :param value: The value to store.
        :type value: Any
        """

    @abstractmethod
    async def set_async(
            self,
            key: str,
            value: Any,
    ) -> None:
        """Asynchronously set a value on the scratchpad.

        :param key: The key to set.
        :type key: str
        :param value: The value to store.
        :type value: Any
        """

    def close(
            self,
    ) -> None:
        """Close open resources and cleanup.

        Called automatically by the context manager or destructor.
        Implementations should override this to release any external resources.
        """
        pass

    async def close_async(
            self,
    ) -> None:
        """Close open resources and cleanup (async version).

        Called automatically by the async context manager or destructor.
        Implementations should override this to release any external resources.
        """
        pass

    def reset(
            self,
    ) -> None:
        """Reset the scratchpad to its original empty state.

        Clears all stored key-value pairs. Useful for resetting session state
        between iterations or test cases.
        """
        pass

    async def reset_async(
            self,
    ) -> None:
        """Reset the scratchpad to its original empty state (async version).

        Clears all stored key-value pairs. Useful for resetting session state
        between iterations or test cases.
        """
        pass

    @classmethod
    def instance(
            cls,
    ) -> "Scratchpad":
        """Create an instance of Scratchpad.

        :return: An instance of ScratchpadInMemory.
        """
        return ScratchpadInMemory()


class ScratchpadInMemory(Scratchpad):
    """Concrete in-memory implementation of Scratchpad.

    Stores all key-value pairs in a Python dictionary held in memory.
    This is the default implementation used when no persistent storage is required.

    Suitable for:
    - Single-threaded applications
    - Session-based workflows within a single process
    - Testing and prototyping
    - Scenarios where session data does not need to persist

    All data is lost when the instance is deleted or the process terminates.
    For persistent storage, implement a custom Scratchpad subclass using a database
    or file-based backend.

    Examples:
        Basic usage with attribute access::

            scratchpad = ScratchpadInMemory()
            scratchpad.user_id = "123"
            scratchpad.context = {"role": "admin"}
            print(scratchpad.user_id)  # "123"

        Using dictionary-style access::

            scratchpad["result"] = {"status": "success"}
            print(scratchpad["result"])

        With context manager::

            with ScratchpadInMemory() as scratchpad:
                scratchpad.task_state = "processing"
                # ... work with scratchpad ...
            # Resources automatically cleaned up
    """

    def __init__(
            self,
            data: dict[str, Any] | None = None,
    ):
        """Initialize an in-memory scratchpad.

        :param data: Optional initial dictionary of key-value pairs to populate the scratchpad.
                    If provided, a shallow copy is used so modifications don't affect the original.
        :type data: dict[str, Any] | None
        """
        self._scratchpad = dict(data) if data else {}

    def to_dict(
            self,
    ) -> dict[str, Any]:
        """Get all key-value pairs from the scratchpad.

        :return: A shallow copy of the key-value pairs.
        """
        return dict(self._scratchpad)

    def __iter__(
            self,
    ) -> Iterator[str]:
        """Iterate over keys in the scratchpad.

        :return: An iterator of keys.
        """
        return iter(self._scratchpad)

    def __len__(
            self,
    ) -> int:
        """Return the number of entries in the scratchpad.

        :return: The number of key-value pairs stored.
        """
        return len(self._scratchpad)

    def __contains__(
            self,
            key: str,
    ) -> bool:
        """Check if a key exists in the scratchpad.

        :param key: The key to check.
        :return: True if the key exists, False otherwise.
        """
        return key in self._scratchpad

    def __getattr__(
            self,
            key: str,
    ) -> Any:
        """Get an attribute from the scratchpad.

        :param key: The attribute name.
        :return: The attribute value.
        :raises AttributeError: If the attribute is not found.
        """
        try:
            return self._scratchpad[key]
        except KeyError:
            raise AttributeError(f"'{type(self).__name__}' object has no attribute '{key}'") from None

    def __setattr__(
            self,
            key: str,
            value: Any,
    ) -> None:
        """Set an attribute on the scratchpad.

        :param key: The attribute name.
        :param value: The attribute value.
        """
        # If we're setting the _scratchpad attribute itself, use the default behavior
        if key == "_scratchpad":
            object.__setattr__(self, key, value)
        else:
            # Otherwise, store the attribute in the _scratchpad dictionary
            self._scratchpad[key] = value

    def __setitem__(
            self,
            key: str,
            value: Any,
    ) -> None:
        """Put a key-value pair into the scratchpad.

        :param key: The key.
        :param value: The value.
        """
        self._scratchpad[key] = value

    def __getitem__(
            self,
            key: str,
    ) -> Any:
        """Get a value from the scratchpad.

        :param key: The key.
        :return: The value.
        :raises KeyError: If the key is not found.
        """
        return self._scratchpad[key]

    def get(
            self,
            key: str,
            default: Any = None,
    ) -> Any:
        """Get a value from the scratchpad.

        :param key: The key.
        :param default: The default value to return if the key is not found.
        :return: The value, or the default if the key is not found.
        """
        return self._scratchpad.get(key, default)

    def set(
            self,
            key: str,
            value: Any,
    ) -> None:
        """Set a value on the scratchpad.

        :param key: The key.
        :param value: The value to store.
        """
        self._scratchpad[key] = value

    async def get_async(
            self,
            key: str,
            default: Any = None,
    ) -> Any:
        """Get a value from the scratchpad (async version).

        :param key: The key.
        :param default: The default value to return if the key is not found.
        :return: The value, or the default if the key is not found.
        """
        return self._scratchpad.get(key, default)

    async def set_async(
            self,
            key: str,
            value: Any,
    ) -> None:
        """Set a value on the scratchpad (async version).

        :param key: The key.
        :param value: The value to store.
        """
        self._scratchpad[key] = value

    def reset(
            self,
    ) -> None:
        """Reset the scratchpad to its original state."""
        self._scratchpad.clear()

    async def reset_async(
            self,
    ) -> None:
        """Reset the scratchpad to its original state (async version)."""
        self._scratchpad.clear()

    def close(
            self,
    ) -> None:
        """Close open resources."""
        self._scratchpad.clear()

    async def close_async(
            self,
    ) -> None:
        """Close open resources (async version)."""
        self._scratchpad.clear()
