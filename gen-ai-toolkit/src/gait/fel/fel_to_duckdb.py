"""
DuckDB implementation of FELToSQL.
"""

from .fel1_to_duckdb import FEL1ToDuckDB
from .fel2_to_duckdb import FEL2ToDuckDB
from .fel_to_sql import FELToSQL


class FELToDuckDB(FELToSQL):
    """
    Implementation of FELToSQL for DuckDB SQL dialect.
    
    This class provides a unified interface for generating DuckDB SQL
    from both FEL1 (attribute-based) and FEL2 (spatial) queries.
    """

    def __init__(
            self,
            objectid: str = "OBJECTID",
            geometry: str = "geometry",
    ) -> None:
        """
        Initialize the FELToDuckDB class.

        :param objectid: The objectid column name.
        :param geometry: The geometry column name.
        """
        fel1_to_sql = FEL1ToDuckDB(objectid=objectid)
        fel2_to_sql = FEL2ToDuckDB(objectid=objectid, geometry=geometry)
        
        super().__init__(fel1_to_sql=fel1_to_sql, fel2_to_sql=fel2_to_sql)