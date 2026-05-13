from abc import ABC
from typing import Union

from .fel1_to_sql import FEL1ToSQL
from .fel2_to_sql import FEL2ToSQL
from .fel_base import FEL1, FEL2


class FELToSQL(ABC):
    """
    Abstract class that provides a unified interface for generating SQL
    from both FEL1 and FEL2 instances.
    """
    __slots__ = "fel1_to_sql", "fel2_to_sql",

    def __init__(
            self,
            fel1_to_sql: FEL1ToSQL,
            fel2_to_sql: FEL2ToSQL,
    ) -> None:
        """
        Initialize the FELToSQL class.

        :param fel1_to_sql: Instance of FEL1ToSQL for handling FEL1 queries.
        :param fel2_to_sql: Instance of FEL2ToSQL for handling FEL2 spatial queries.
        """
        self.fel1_to_sql = fel1_to_sql
        self.fel2_to_sql = fel2_to_sql

    def __call__(
            self,
            fel: Union[FEL1, FEL2],
    ) -> str:
        """Generate SQL for either FEL1 or FEL2 instances.
        
        Args:
            fel: Either a FEL1 or FEL2 instance
            
        Returns:
            SQL string for the query
        """
        if isinstance(fel, FEL1):
            return self.fel1_to_sql(fel)
        elif isinstance(fel, FEL2):
            return self.fel2_to_sql(fel)
        else:
            raise ValueError(f"Unsupported FEL type: {type(fel)}")
