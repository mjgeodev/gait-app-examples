from __future__ import annotations

from abc import ABC, abstractmethod

from .fel_layer import Layer
from ..sql_sanitize import sanitize_identifier


class FEL2ToSQL(ABC):
    """
    Abstract class to generate SQL for FEL2 spatial relations.
    """

    def __init__(
            self,
            objectid: str | None = None,
            geometry: str | None = None,
            alias: str | None = None,
            crs_inp: str | None = None,
            crs_out: str | None = None,
    ) -> None:
        """
        Initialize the FEL2ToSQL class.

        :param objectid: The objectid column name. The default is "OBJECTID".
        :param geometry: The geometry column name. The default is "geometry".
        :param alias: The alias for the geometry column. The default is "geometry".
        :param crs_inp: The input coordinate reference system. The default is None.
        :param crs_out: The output coordinate reference system. The default is None.
        """
        self.objectid = sanitize_identifier(objectid or "OBJECTID")
        self.geometry = sanitize_identifier(geometry or "geometry")
        self.alias = sanitize_identifier(alias or "geometry")
        self.crs_inp = crs_inp
        self.crs_out = crs_out

    def __call__(
            self,
            layer1: Layer,
            layer2: Layer,
            where1: str | None = None,
            where2: str | None = None,
            relation: str | None = None,
            distance: float | None = None,
            unit: str | None = None,
            st_as: str | None = None,
    ) -> str | None:
        """Generate SQL for a FEL2 spatial relation.

        :param st_as: Optional geometry format specification. None, WKB, WKT, or GeoJSON.
        :return: SQL string for the spatial relation.
        """
        match (relation or "").lower():
            case "contain" | "contains":
                return self._contains(
                    layer1,
                    layer2,
                    where1,
                    where2,
                    st_as)
            case "intersect" | "intersects":
                return self._intersects(
                    layer1,
                    layer2,
                    where1,
                    where2,
                    st_as)
            case "within":
                return self._within(
                    layer1,
                    layer2,
                    where1,
                    where2,
                    st_as)
            case "withindistance":
                return self._within_distance(
                    layer1,
                    layer2,
                    where1,
                    where2,
                    distance,
                    unit,
                    st_as)
            case _:
                raise ValueError(f"Unknown relation: {relation}")

    @abstractmethod
    def _contains(
            self,
            layer1: Layer,
            layer2: Layer,
            where1: str | None = None,
            where2: str | None = None,
            st_as: str | None = None,
    ) -> str | None:
        """
        Abstract method to generate SQL for the 'contains' spatial relation.
        """
        raise NotImplementedError("Subclasses must implement _contains method")

    @abstractmethod
    def _intersects(
            self,
            layer1: Layer,
            layer2: Layer,
            where1: str | None = None,
            where2: str | None = None,
            st_as: str | None = None,
    ) -> str | None:
        """
        Abstract method to generate SQL for the 'intersects' spatial relation.
        """
        raise NotImplementedError("Subclasses must implement _intersects method")

    @abstractmethod
    def _within(
            self,
            layer1: Layer,
            layer2: Layer,
            where1: str | None = None,
            where2: str | None = None,
            st_as: str | None = None,
    ) -> str | None:
        """
        Abstract method to generate SQL for the 'within' spatial relation.
        """
        raise NotImplementedError("Subclasses must implement _within method")

    @abstractmethod
    def _within_distance(
            self,
            layer1: Layer,
            layer2: Layer,
            where1: str | None = None,
            where2: str | None = None,
            distance: float | None = None,
            unit: str | None = None,
            st_as: str | None = None,
    ) -> str | None:
        """
        Abstract method to generate SQL for the 'withinDistance' spatial relation.
        """
        raise NotImplementedError("Subclasses must implement _within_distance method")
