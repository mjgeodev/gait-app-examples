from typing import Literal

from pydantic import BaseModel


class ChatDataText(BaseModel):
    """Text response data.

    :var type: Discriminator field, always "text"
    :var text: The text content
    """

    type: Literal["text"] = "text"
    text: str
