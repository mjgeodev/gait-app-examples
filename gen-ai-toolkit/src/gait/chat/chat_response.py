from __future__ import annotations

from typing import Annotated, Union

from pydantic import BaseModel, Field

from .chat_data_fel import ChatDataFEL
from .chat_data_fel1 import ChatDataFEL1
from .chat_data_fel2 import ChatDataFEL2
from .chat_data_featureset import ChatDataFeatureSet
from .chat_data_nume import ChatDataNume
from .chat_data_oid import ChatDataOID
from .chat_data_recordset import ChatDataRecordSet
from .chat_data_summ_stat import ChatDataSummStat
from .chat_data_summ_within import ChatDataSummWithin
from .chat_data_table import ChatDataTable
from .chat_data_text import ChatDataText


class ChatResponse(BaseModel):
    """Response model containing message and extracted FEL parameters.

    ChatResponse represents the complete output of a chat flow execution,
    including the generated message and all extracted Find Existing Location
    (FEL) query parameters at different abstraction levels.

    :var message: The conversational response message to the user.
    :var data: The response data (polymorphic, can be any BaseModel subtype with "type" field).
    """

    message: str | None = Field(
        default=None, description="An optional response message."
    )

    # follow_on: list[str] = Field(
    #     default_factory=list, description="List of follow on messages"
    # )

    call: str | None = Field(
        default=None, description="Optional server endpoint to call."
    )

    data: Annotated[
        Union[
            None,
            ChatDataFEL,
            ChatDataFEL1,
            ChatDataFEL2,
            ChatDataFeatureSet,
            ChatDataRecordSet,
            ChatDataNume,
            ChatDataOID,
            ChatDataSummStat,
            ChatDataSummWithin,
            ChatDataTable,
            ChatDataText,
        ],
        Field(
            discriminator="type",
            description="The response data (polymorphic, determined by 'type' field)",
        ),
    ] = None
