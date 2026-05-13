from typing import Literal

from ..summ_stat import SummaryStatisticModel


class ChatDataSummStat(SummaryStatisticModel):
    """
    Summary Statistics parameters.

    :var type: Discriminator field, always "summ_stat"
    """
    type: Literal["summ_stat"] = "summ_stat"
