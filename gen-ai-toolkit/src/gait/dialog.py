from __future__ import annotations

import copy
from abc import ABC, abstractmethod
from contextlib import suppress
from typing import Iterator, Self

from .types import MessageType
from .utils import u_message


class Dialog(ABC):
    """Abstract base class for implementing a sequence of chat messages.

    This class provides the interface for managing a dialog consisting of messages
    between different roles (e.g., user, assistant, system). Each message is a
    dictionary containing role and content information.

    Message Format:
        Each message should be a dictionary with the following structure:
        
        - **role** (str): The role of the message sender (e.g., 'user', 'assistant', 'system')
        - **content** (str): The actual content/text of the message

    Example:
        >>> dialog = Dialog.instance()
        >>> dialog += "Hello, world!"
        >>> print(dialog.is_empty())
        False

    Note:
        This is an abstract class and cannot be instantiated directly.
        Use :meth:`Dialog.instance()` to create a concrete implementation.
    """

    def __enter__(
            self,
    ) -> Self:
        """Enter the runtime context for the dialog object.

        Allows the dialog to be used with the ``with`` statement for automatic
        resource management.

        Returns:
            Dialog: The dialog instance itself.

        Example:
            >>> with Dialog.instance() as dialog:
            ...     dialog += "Hello"
        """
        return self

    def __exit__(
            self,
            exc_type,
            exc_val,
            exc_tb,
    ) -> bool:
        """Exit the runtime context for the dialog object.

        Automatically closes any open resources when exiting the ``with`` statement.

        Args:
            exc_type: The exception type (if any exception occurred).
            exc_val: The exception value (if any exception occurred).
            exc_tb: The exception traceback (if any exception occurred).

        Note:
            This method calls :meth:`close()` to ensure proper cleanup.
        """
        self.close()
        return False

    def __del__(
            self,
    ):
        """Destructor called when the dialog object is being garbage collected.

        Ensures that any open resources are properly closed when the object
        is destroyed.

        Note:
            This method calls :meth:`close()` to ensure proper cleanup.
            It's recommended to use the context manager interface instead
            of relying on the destructor for resource management.
        """
        with suppress(Exception):
            self.close()

    @abstractmethod
    def __iadd__(
            self,
            message: MessageType | str,
    ) -> Self:
        """Add a message to the dialog using the += operator (in-place addition).

        This method modifies the current dialog instance by adding a new message.
        If a string is provided, it will be converted to a user message.

        Args:
            message (MessageType | str): The message to add. Can be either a
                properly formatted message dictionary or a string (which will
                be converted to a user message).

        Returns:
            Dialog: The current dialog instance after adding the message.

        Example:
            >>> dialog = Dialog.instance()
            >>> dialog += "Hello, world!"
            >>> dialog += {"role": "assistant", "content": "Hi there!"}
        """

    @abstractmethod
    def __add__(
            self,
            message: MessageType | str,
    ) -> Self:
        """Create a new dialog with an added message using the + operator.

        This method creates a new dialog instance containing all messages from
        the current dialog plus the new message. The original dialog is unchanged.

        Args:
            message (MessageType | str): The message to add. Can be either a
                properly formatted message dictionary or a string (which will
                be converted to a user message).

        Returns:
            Dialog: A new dialog instance with the added message.

        Example:
            >>> dialog1 = Dialog.instance()
            >>> dialog1 += "Hello"
            >>> dialog2 = dialog1 + "World"
            >>> # dialog1 still contains only "Hello"
            >>> # dialog2 contains both "Hello" and "World"
        """

    @abstractmethod
    def __iter__(
            self,
    ) -> Iterator[MessageType]:
        """Return an iterator over the chat messages in the dialog.

        Allows the dialog to be used in for loops and other iteration contexts.

        Returns:
            Iterator[MessageType]: An iterator that yields each message in the dialog.

        Example:
            >>> dialog = Dialog.instance()
            >>> dialog += "Hello"
            >>> dialog += "World"
            >>> for message in dialog:
            ...     print(message["content"])
            Hello
            World
        """

    @abstractmethod
    def clone(
            self,
    ) -> Self:
        """Create a deep copy of the dialog.

        Returns a new dialog instance containing all the same messages as the
        current dialog. Changes to the cloned dialog will not affect the original.

        Returns:
            Dialog: A new dialog instance with the same messages.

        Example:
            >>> original = Dialog.instance()
            >>> original += "Hello"
            >>> cloned = original.clone()
            >>> cloned += "World"
            >>> # original still contains only "Hello"
            >>> # cloned contains both "Hello" and "World"
        """

    @abstractmethod
    def close(
            self,
    ) -> None:
        """Close the dialog and release any associated resources.

        This method should be called when the dialog is no longer needed to
        ensure proper cleanup of resources. For in-memory implementations,
        this may be a no-op, but for dialogs that use external storage,
        this method should handle closing connections, files, etc.

        Note:
            This method is automatically called when using the dialog as a
            context manager or when the object is garbage collected.

        Example:
            >>> dialog = Dialog.instance()
            >>> # ... use dialog ...
            >>> dialog.close()  # Explicit cleanup
        """

    @abstractmethod
    def is_empty(
            self,
    ) -> bool:
        """Check whether the dialog contains any messages.

        Returns:
            bool: True if the dialog has no messages, False if it contains
                one or more messages.

        Example:
            >>> dialog = Dialog.instance()
            >>> print(dialog.is_empty())
            True
            >>> dialog += "Hello"
            >>> print(dialog.is_empty())
            False
        """

    @abstractmethod
    def __len__(
            self,
    ) -> int:
        """Return the number of messages in the dialog.

        Returns:
            int: The total number of messages currently stored in the dialog.

        Example:
            >>> dialog = Dialog.instance()
            >>> print(len(dialog))
            0
            >>> dialog += "Hello"
            >>> dialog += "World"
            >>> print(len(dialog))
            2
        """

    @abstractmethod
    def token_counter(
            self,
            model: str,
    ) -> int:
        """Count the total number of tokens in all dialog messages for a given model.

        Uses the LiteLLM token counter to calculate the total tokens across all
        messages in the dialog for the specified model.

        Args:
            model (str): The model identifier (e.g., 'gpt-4', 'azure/gpt-4.1').
                Must be a valid model supported by LiteLLM's token_counter.

        Returns:
            int: The total number of tokens across all messages in the dialog.

        Example:
            >>> dialog = Dialog.instance()
            >>> dialog += "Hello, world!"
            >>> dialog += {\"role\": \"assistant\", \"content\": \"Hi there!\"}
            >>> tokens = dialog.token_counter('gpt-4')
            >>> print(tokens)
            15
        """

    @property
    @abstractmethod
    def last_message(
            self,
    ) -> MessageType | None:
        """Return the last message in the dialog, or None if empty.

        :return: The most recently added message, or None.
        :rtype: MessageType | None
        """

    @classmethod
    def instance(
            cls,
    ) -> "Dialog":
        """Create a default dialog instance.

        This is a factory method that returns a concrete implementation of the
        Dialog interface. Currently returns a :class:`DialogInMemory` instance.

        Returns:
            Dialog: A new dialog instance ready for use.

        Example:
            >>> dialog = Dialog.instance()
            >>> dialog += "Hello, world!"
            >>> print(dialog.is_empty())
            False
        """
        return DialogInMemory()


class DialogSlidingWindow(Dialog):
    def __init__(
            self,
            window_size: int,
            messages: list[MessageType] | None = None,
    ) -> None:
        """Initialize a sliding window dialog.

        :param window_size: Maximum number of messages to keep in the window.
        :param messages: Initial messages (will be trimmed to window_size if needed).
        :raises ValueError: If window_size is not positive.
        """
        if window_size <= 0:
            raise ValueError("Window size must be positive")

        self._window_size = window_size
        self._messages = list(messages)[-window_size:] if messages else []

    def __iadd__(
            self,
            message: MessageType | str,
    ) -> Self:
        """Add a message to the dialog, maintaining the sliding window size.

        :param message: The message to add.
        :return: The current instance after adding the message.
        """
        msg = u_message(message) if isinstance(message, str) else message
        self._messages.append(msg)

        # Trim messages to maintain window size
        if len(self._messages) > self._window_size:
            self._messages = self._messages[-self._window_size:]

        return self

    def __add__(
            self,
            message: MessageType | str,
    ) -> Self:
        """Create a new dialog with the added message.

        :param message: The message to add.
        :return: A new DialogSlidingWindow instance with the added message.
        """
        new_dialog = self.clone()
        new_dialog += message
        return new_dialog

    def __iter__(
            self,
    ) -> Iterator[MessageType]:
        """Iterate over messages in the sliding window.

        :return: An iterator over the messages.
        """
        return iter(self._messages)

    def clone(
            self,
    ) -> Self:
        """Create a deep copy of the dialog.

        :return: A new DialogSlidingWindow instance with the same messages.
        """
        return type(self)(self._window_size, copy.deepcopy(self._messages))

    def close(
            self,
    ) -> None:
        """Close the dialog (no-op for in-memory storage)."""
        pass

    def is_empty(
            self,
    ) -> bool:
        """Check if the dialog has no messages.

        :return: True if the dialog has no messages, False otherwise.
        """
        return len(self._messages) == 0

    def __len__(
            self,
    ) -> int:
        """Return the number of messages in the sliding window.

        Returns:
            int: The current number of messages in the sliding window,
                which is at most the window size.

        Example:
            >>> dialog = DialogSlidingWindow(window_size=3)
            >>> print(len(dialog))
            0
            >>> dialog += "Hello"
            >>> dialog += "World"
            >>> print(len(dialog))
            2
        """
        return len(self._messages)

    @property
    def last_message(
            self,
    ) -> MessageType | None:
        """Return the last message in the sliding window, or None if empty.

        :return: The most recently added message, or None.
        :rtype: MessageType | None
        """
        return self._messages[-1] if self._messages else None

    def token_counter(
            self,
            model: str,
    ) -> int:
        """Count the total number of tokens in all dialog messages for a given model.

        Uses the LiteLLM token counter to calculate the total tokens across all
        messages in the sliding window for the specified model.

        Args:
            model (str): The model identifier (e.g., 'gpt-4', 'azure/gpt-4.1').
                Must be a valid model supported by LiteLLM's token_counter.

        Returns:
            int: The total number of tokens across all messages.
        """
        if not self._messages:
            return 0
        from litellm import token_counter
        return token_counter(model=model, messages=self._messages)


class DialogInMemory(Dialog):
    """In-memory implementation of the Dialog interface.

    This class stores all dialog messages in memory using a Python list.
    It's suitable for most use cases where persistence is not required
    and the number of messages is manageable in memory.

    Attributes:
        _messages (List[MessageType]): Internal list storing all dialog messages.

    Example:
        >>> dialog = DialogInMemory()
        >>> dialog += "Hello, world!"
        >>> dialog += {"role": "assistant", "content": "Hi there!"}
        >>> print(len(list(dialog)))
        2
    """

    def __init__(
            self,
            messages: list[MessageType] | None = None,
    ) -> None:
        """Initialize a new in-memory dialog.

        Args:
            messages (List[MessageType], optional): Initial list of messages
                to populate the dialog. If None, starts with an empty dialog.
                Defaults to None.

        Example:
            >>> # Empty dialog
            >>> dialog1 = DialogInMemory()
            >>> 
            >>> # Dialog with initial messages
            >>> initial_messages = [
            ...     {"role": "user", "content": "Hello"},
            ...     {"role": "assistant", "content": "Hi there!"}
            ... ]
            >>> dialog2 = DialogInMemory(initial_messages)
        """
        self._messages = list(messages) if messages else []

    def __iadd__(
            self,
            message: MessageType | str,
    ) -> Self:
        """Add a message to the dialog using the += operator (in-place addition).

        If a string is provided, it will be automatically converted to a user message
        using the utility function.

        Args:
            message (MessageType | str): The message to add. Can be either a
                properly formatted message dictionary or a string (which will
                be converted to a user message).

        Returns:
            Dialog: The current dialog instance after adding the message.

        Example:
            >>> dialog = DialogInMemory()
            >>> dialog += "Hello, world!"  # String converted to user message
            >>> dialog += {"role": "assistant", "content": "Hi there!"}  # Direct message
        """
        if isinstance(message, str):
            self._messages.append(u_message(message))
        else:
            self._messages.append(message)
        return self

    def __add__(
            self,
            message: MessageType | str,
    ) -> Self:
        """Create a new dialog with an added message using the + operator.

        This method creates a new DialogInMemory instance containing all messages
        from the current dialog plus the new message. The original dialog remains
        unchanged.

        Args:
            message (MessageType | str): The message to add. Can be either a
                properly formatted message dictionary or a string (which will
                be converted to a user message).

        Returns:
            Dialog: A new DialogInMemory instance with the added message.

        Example:
            >>> dialog1 = DialogInMemory()
            >>> dialog1 += "Hello"
            >>> dialog2 = dialog1 + "World"  # Creates new instance
            >>> print(len(list(dialog1)))  # Still 1
            >>> print(len(list(dialog2)))  # Now 2
        """
        dialog = self.clone()
        dialog += message
        return dialog

    def __iter__(
            self,
    ) -> Iterator[MessageType]:
        """Return an iterator over the messages in the dialog.

        Returns:
            Iterator[MessageType]: An iterator that yields each message in the
                order they were added to the dialog.

        Example:
            >>> dialog = DialogInMemory()
            >>> dialog += "Hello"
            >>> dialog += "World"
            >>> for message in dialog:
            ...     print(message["content"])
            Hello
            World
        """
        return iter(self._messages)

    def clone(
            self,
    ) -> Self:
        """Create a deep copy of the dialog.

        Returns a new DialogInMemory instance with a copy of all messages.
        Changes to the cloned dialog will not affect the original dialog.

        Returns:
            Dialog: A new DialogInMemory instance containing copies of all messages.

        Example:
            >>> original = DialogInMemory()
            >>> original += "Hello"
            >>> cloned = original.clone()
            >>> cloned += "World"
            >>> print(len(list(original)))  # Still 1
            >>> print(len(list(cloned)))    # Now 2
        """
        return type(self)(copy.deepcopy(self._messages))

    def close(
            self,
    ) -> None:
        """Close the dialog and release resources.

        For in-memory dialogs, this is a no-op since there are no external
        resources to close. This method is provided for interface compatibility.

        Note:
            This method does not clear the messages from memory. The dialog
            can still be used after calling close().
        """
        return

    def is_empty(
            self,
    ) -> bool:
        """Check whether the dialog contains any messages.

        Returns:
            bool: True if the dialog has no messages, False if it contains
                one or more messages.

        Example:
            >>> dialog = DialogInMemory()
            >>> print(dialog.is_empty())
            True
            >>> dialog += "Hello"
            >>> print(dialog.is_empty())
            False
        """
        return len(self._messages) == 0

    def __len__(
            self,
    ) -> int:
        """Return the number of messages in the dialog.

        Returns:
            int: The total number of messages stored in memory.

        Example:
            >>> dialog = DialogInMemory()
            >>> print(len(dialog))
            0
            >>> dialog += "Hello"
            >>> dialog += "World"
            >>> print(len(dialog))
            2
        """
        return len(self._messages)

    @property
    def last_message(
            self,
    ) -> MessageType | None:
        """Return the last message in the dialog, or None if empty.

        :return: The most recently added message, or None.
        :rtype: MessageType | None
        """
        return self._messages[-1] if self._messages else None

    def token_counter(
            self,
            model: str,
    ) -> int:
        """Count the total number of tokens in all dialog messages for a given model.

        Uses the LiteLLM token counter to calculate the total tokens across all
        messages stored in memory for the specified model.

        Args:
            model (str): The model identifier (e.g., 'gpt-4', 'azure/gpt-4.1').
                Must be a valid model supported by LiteLLM's token_counter.

        Returns:
            int: The total number of tokens across all messages.
        """
        if not self._messages:
            return 0
        from litellm import token_counter
        return token_counter(model=model, messages=self._messages)


class DialogSummarizing(Dialog):
    """Dialog implementation that automatically summarizes older messages.

    When the dialog exceeds a token threshold, older messages are compressed
    into a single summary message using a provided summarization function.
    Recent messages are always kept verbatim to preserve immediate context.

    This is a drop-in replacement for DialogInMemory that prevents unbounded
    token growth in long conversations.
    """

    def __init__(
            self,
            model: str,
            summarize_fn=None,
            max_tokens: int = 8000,
            keep_recent: int = 8,
            messages: list[MessageType] | None = None,
    ) -> None:
        """Initialize a summarizing dialog.

        :param model: Model identifier for token counting (e.g. 'openai/gpt-4.1').
        :param summarize_fn: Async callable (list[MessageType]) -> str that produces
            a summary of the given messages. If None, a default LLM-based summarizer is used.
        :param max_tokens: Token threshold that triggers summarization.
        :param keep_recent: Number of recent messages to always keep verbatim.
        :param messages: Optional initial messages.
        """
        self._model = model
        self._max_tokens = max_tokens
        self._keep_recent = keep_recent
        self._messages: list[MessageType] = list(messages) if messages else []
        self._summary: str | None = None
        self._summary_covers: int = 0
        self._needs_summarization = False
        self._summarize_fn = summarize_fn or self._default_summarize_fn

    async def _default_summarize_fn(
            self,
            messages: list[MessageType],
    ) -> str:
        """Default summarizer that uses the same LLM to compress messages."""
        from litellm import acompletion
        from .params_factory import ParamsFactory
        summary_prompt = [
            {"role": "system", "content": (
                "You are a conversation memory compressor. Produce a structured summary "
                "that preserves ALL of the following:\n"
                "1. Every location mentioned and what was discussed about each\n"
                "2. Every question the user asked (preserve the user's exact intent)\n"
                "3. All data retrieved: temperatures, wind speeds, alerts, outlooks, probabilities\n"
                "4. User preferences and any conclusions reached\n"
                "5. Topics discussed: e.g. hiking, fire alerts, forecasts, severe weather\n\n"
                "Format as a bullet list grouped by location. "
                "Do NOT include raw tool call syntax — just the information content. "
                "Do NOT omit any topic even if it seems minor."
            )},
            {"role": "user", "content": "\n".join(
                f"{getattr(m, 'role', None) or (m.get('role', 'unknown') if isinstance(m, dict) else 'unknown')}: "
                f"{getattr(m, 'content', None) or (m.get('content', '') if isinstance(m, dict) else '') or '[tool call/result]'}"
                for m in messages
                if (getattr(m, 'content', None) or (m.get('content', '') if isinstance(m, dict) else ''))
            )},
        ]
        params = {
            "model": self._model,
            "messages": summary_prompt,
            "temperature": 0.0,
        }
        params = ParamsFactory()(params)
        resp = await acompletion(**params)
        return resp.choices[0].message.content or ""

    async def maybe_summarize(self, observer=None) -> bool:
        """Check token count and summarize if over threshold.

        Call this before passing messages to the LLM. This is async because
        summarization requires an LLM call.

        :param observer: Optional observer to emit summarization events.
        :return: True if summarization was performed, False otherwise.
        """
        from litellm import token_counter

        effective = self._get_effective_messages()
        tokens = token_counter(model=self._model, messages=effective)

        if tokens <= self._max_tokens:
            return False

        # Determine which messages to summarize (old) vs keep (recent)
        # Always preserve the system prompt (index 0) if present
        start_idx = 0
        if self._messages and self._messages[0].get("role") == "system":
            start_idx = 1

        # Find the boundary — keep the last keep_recent messages intact
        boundary = max(start_idx, len(self._messages) - self._keep_recent)

        # Don't split tool_call / tool result pairs
        # Walk backwards from boundary to find a safe split point
        boundary = self._find_safe_boundary(boundary)

        if boundary <= start_idx:
            return False  # Nothing old enough to summarize

        messages_to_summarize = self._messages[start_idx:boundary]
        if not messages_to_summarize:
            return False

        msgs_before = len(self._messages)
        tokens_before = tokens

        # Include previous summary context in what we summarize
        if self._summary:
            messages_to_summarize = [
                {"role": "system", "content": f"[Previous summary]: {self._summary}"}
            ] + messages_to_summarize

        if observer:
            await observer.acall(
                f"Compressing {len(messages_to_summarize)} old messages "
                f"({tokens_before:,} tokens > {self._max_tokens:,} threshold)…",
                category="summarization",
            )

        self._summary = await self._summarize_fn(messages_to_summarize)
        # Remove the summarized messages
        self._messages = (
            (self._messages[:start_idx] if start_idx > 0 else [])
            + self._messages[boundary:]
        )
        self._summary_covers += (boundary - start_idx)

        tokens_after = token_counter(
            model=self._model,
            messages=self._get_effective_messages(),
        )

        if observer:
            await observer.acall(
                f"Compressed {msgs_before} → {len(self._messages)} messages, "
                f"{tokens_before:,} → {tokens_after:,} tokens. "
                f"Total summarized: {self._summary_covers} messages.",
                category="summarization",
            )

        return True

    def _find_safe_boundary(self, boundary: int) -> int:
        """Adjust boundary so we don't split tool_call/tool result pairs."""
        # If the message at boundary-1 is an assistant with tool_calls,
        # the tool results follow it — move boundary forward past them
        while boundary < len(self._messages):
            prev = self._messages[boundary - 1] if boundary > 0 else None
            if prev and prev.get("role") == "assistant" and prev.get("tool_calls"):
                # This assistant message has tool calls — results follow
                boundary += 1
            elif boundary < len(self._messages) and self._messages[boundary].get("role") == "tool":
                # Don't orphan a tool result
                boundary += 1
            else:
                break
        return boundary

    def _get_effective_messages(self) -> list[MessageType]:
        """Return the message list as the LLM would see it (with summary injected)."""
        if not self._summary:
            return self._messages

        result = []
        # Keep system prompt if present
        start_idx = 0
        if self._messages and self._messages[0].get("role") == "system":
            result.append(self._messages[0])
            start_idx = 1

        # Inject summary
        result.append({
            "role": "system",
            "content": f"[Conversation summary up to this point]: {self._summary}",
        })

        # Append remaining messages
        result.extend(self._messages[start_idx:])
        return result

    def __iadd__(
            self,
            message: MessageType | str,
    ) -> Self:
        if isinstance(message, str):
            self._messages.append(u_message(message))
        else:
            self._messages.append(message)
        return self

    def __add__(
            self,
            message: MessageType | str,
    ) -> Self:
        dialog = self.clone()
        dialog += message
        return dialog

    def __iter__(
            self,
    ) -> Iterator[MessageType]:
        """Iterate over effective messages (with summary injected if present)."""
        return iter(self._get_effective_messages())

    def clone(
            self,
    ) -> Self:
        new = type(self)(
            model=self._model,
            summarize_fn=self._summarize_fn,
            max_tokens=self._max_tokens,
            keep_recent=self._keep_recent,
            messages=copy.deepcopy(self._messages),
        )
        new._summary = self._summary
        new._summary_covers = self._summary_covers
        return new

    def close(self) -> None:
        pass

    def is_empty(self) -> bool:
        return len(self._messages) == 0

    def __len__(self) -> int:
        return len(self._messages)

    @property
    def last_message(self) -> MessageType | None:
        return self._messages[-1] if self._messages else None

    def token_counter(self, model: str) -> int:
        effective = self._get_effective_messages()
        if not effective:
            return 0
        from litellm import token_counter
        return token_counter(model=model, messages=effective)


class DialogManager(ABC):
    """Abstract base class for managing dialog instances.

    This class defines the interface for dialog management systems that can
    store and retrieve Dialog instances by their unique identifiers.
    """

    @abstractmethod
    def set_dialog(
            self,
            dialog_id: str,
            dialog: Dialog,
    ) -> None:
        """Store a dialog instance with the given identifier.

        :param dialog_id: Unique identifier for the dialog
        :type dialog_id: str
        :param dialog: Dialog instance to store
        :type dialog: Dialog
        """
        pass

    @abstractmethod
    def get_dialog(
            self,
            dialog_id: str,
    ) -> Dialog:
        """Retrieve a dialog instance by its identifier.

        :param dialog_id: Unique identifier for the dialog
        :type dialog_id: str
        :returns: Dialog instance associated with the identifier
        :rtype: Dialog
        """
        pass

    @abstractmethod
    def delete_dialog(
            self,
            dialog_id: str,
    ) -> bool:
        """Remove a dialog instance by its identifier.

        :param dialog_id: Unique identifier for the dialog
        :type dialog_id: str
        :returns: True if the dialog was found and removed, False otherwise
        :rtype: bool
        """
        pass

    @classmethod
    def instance(
            cls,
    ) -> "DialogManager":
        """Return a new dialog manager instance.
        """
        return DialogManagerInMemory()


class DialogManagerInMemory(DialogManager):
    """Implementation of DialogManager using an in-memory dictionary.

    This implementation stores dialog instances in an internal dictionary
    and creates new Dialog instances automatically when requested dialogs
    don't exist.
    """

    def __init__(
            self,
    ):
        """Initialize the local dialog manager with an empty dialog dictionary."""
        self._dialogs: dict[str, Dialog] = {}

    def set_dialog(
            self,
            dialog_id: str,
            dialog: Dialog,
    ) -> None:
        """Store a dialog instance with the given identifier.

        :param dialog_id: Unique identifier for the dialog
        :type dialog_id: str
        :param dialog: Dialog instance to store
        :type dialog: Dialog
        """
        self._dialogs[dialog_id] = dialog

    def get_dialog(
            self,
            dialog_id: str,
    ) -> Dialog:
        """Retrieve a dialog instance by its identifier.

        If the dialog doesn't exist, creates a new Dialog instance using
        Dialog.instance() and stores it for future retrieval.

        :param dialog_id: Unique identifier for the dialog
        :type dialog_id: str
        :returns: Dialog instance associated with the identifier
        :rtype: Dialog
        """
        if dialog_id not in self._dialogs:
            self._dialogs[dialog_id] = Dialog.instance()
        return self._dialogs[dialog_id]

    def delete_dialog(
            self,
            dialog_id: str,
    ) -> bool:
        """Remove a dialog instance by its identifier.

        :param dialog_id: Unique identifier for the dialog
        :type dialog_id: str
        :returns: True if the dialog was found and removed, False otherwise
        :rtype: bool
        """
        dialog = self._dialogs.pop(dialog_id, None)
        if dialog is None:
            return False
        with suppress(Exception):
            dialog.close()
        return True
