from typing import Literal

from ..summ_within import SummarizeWithinModel


class ChatDataSummWithin(SummarizeWithinModel):
    type: Literal["summ_within"] = "summ_within"
