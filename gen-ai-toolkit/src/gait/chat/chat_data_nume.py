from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class ChatDataNume(BaseModel):
    """Numeric response data.

    :var type: Discriminator field, always "nume"
    :var nume: The numeric value (integer or float)
    """

    type: Literal["nume"] = "nume"
    nume: int | float
