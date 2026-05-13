from typing import Literal

from ..fel import FEL2


class ChatDataFEL2(FEL2):
    type: Literal["fel2"] = "fel2"
