from dataclasses import dataclass
from typing import ClassVar


@dataclass(slots=True, frozen=True)
class Actions:
    """Action routing constants for flow execution paths.

    :var NO_ROUTE: No route action indicating a query should be handled by a fallback agent.
    :var FEL: Action indicating to forward the flow to FEL.
    :var FEL1: Action indicating a single-layer FEL query (FELNode0 routes here).
    :var FEL2: Action indicating a two-layer spatial FEL query (FELNode0 routes here).
    :var SUMMARY: Action indicating a summary statistic query should be executed.
    :var WITHIN: Action indicating a "summarize within" query should be executed.
    """

    NO_ROUTE: ClassVar[str] = "no_route"
    FEL: ClassVar[str] = "fel"
    FEL1: ClassVar[str] = "fel1"
    FEL2: ClassVar[str] = "fel2"
    SUMMARY: ClassVar[str] = "summary"
    WITHIN: ClassVar[str] = "within"
