from __future__ import annotations

from abc import ABC, abstractmethod

from .fel_layers import Layer
from ..sql_sanitize import sanitize_identifier


class FEL1ToSQL(ABC):
    # __slots__ = "layers", "objectid", "geometry"
    """
    Abstract class to generate SQL for FEL1 attribute-based queries.
    This class does not perform spatial operations.
    """

    def __init__(
            self,
            objectid: str | None = None,
            geometry: str | None = None,
            alias: str | None = None,
    ) -> None:
        """
        Initialize the FEL1ToSQL class.

        :param objectid: The objectid column name. The default is "OBJECTID"
        :param geometry: The geometry column name. The default is "geometry"
        :param alias: The alias for the geometry column. The default is "geometry"
        """
        self.objectid = sanitize_identifier(objectid or "OBJECTID")
        self.geometry = sanitize_identifier(geometry or "geometry")
        self.alias = sanitize_identifier(alias or "geometry")

    @abstractmethod
    def __call__(
            self,
            layer: Layer,
            where: str,
            st_as: str | None = None,
    ) -> str | None:
        raise NotImplementedError("Subclasses must implement _generate_sql method")
