from typing import Literal

from ..fel import FEL1


class ChatDataFEL1(FEL1):
    type: Literal["fel1"] = "fel1"
