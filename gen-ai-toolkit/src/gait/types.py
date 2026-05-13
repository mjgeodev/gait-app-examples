from enum import Enum
from typing import Callable, Dict, Union

from .scratchpad import Scratchpad

MessageType = Dict[str, str]
InstructionType = Union[str, Callable[[Scratchpad], str]]


class MessageRole(Enum):
    """Message role.
    """
    SYSTEM = "system"
    ASSISTANT = "assistant"
    USER = "user"
    TOOL = "tool"
