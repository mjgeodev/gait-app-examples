"""Abstract base class for FEL Geo (geographic) query operations."""
from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from typing import Optional, Self

from gait import ResponseFELGeo


class FELGeo(ABC):
    """Abstract base class for FEL Geo (geographic) query operations.

    This class provides both synchronous and asynchronous interfaces for
    executing FEL queries and extracting geographic data from results.
    """

    @abstractmethod
    def fel_geo(
            self,
            layer1: str,
            where1: Optional[str] = None,
            layer2: Optional[str] = None,
            where2: Optional[str] = None,
            relation: Optional[str] = None,
            distance: Optional[float] = None,
            unit: Optional[str] = None,
    ) -> ResponseFELGeo:
        """Extract geographic data from FEL query results (synchronous).

        Executes a FEL (Find Existing Location) query and returns geographic
        data including GeoJSON representation for matched features.

        :param layer1: The primary layer URI for the query
        :type layer1: str
        :param where1: Optional WHERE clause for the primary layer
        :type where1: str | None
        :param layer2: Optional secondary layer for spatial relationship query
        :type layer2: str | None
        :param where2: Optional WHERE clause for the secondary layer
        :type where2: str | None
        :param relation: Spatial relationship type (intersects, contains, within, etc.)
        :type relation: str | None
        :param distance: Distance for distance-based spatial relationships
        :type distance: float | None
        :param unit: Unit of measurement for distance parameter
        :type unit: str | None
        :return: Response containing geographic data and layer metadata
        :rtype: ResponseFELGeo
        """
        pass

    async def fel_geo_async(
            self,
            layer1: str,
            where1: Optional[str] = None,
            layer2: Optional[str] = None,
            where2: Optional[str] = None,
            relation: Optional[str] = None,
            distance: Optional[float] = None,
            unit: Optional[str] = None,
    ) -> ResponseFELGeo:
        """Extract geographic data from FEL query results (asynchronous).

        By default, this calls the synchronous fel_geo method.
        Subclasses can override this to provide true async implementation.

        :param layer1: The primary layer URI for the query
        :type layer1: str
        :param where1: Optional WHERE clause for the primary layer
        :type where1: str | None
        :param layer2: Optional secondary layer for spatial relationship query
        :type layer2: str | None
        :param where2: Optional WHERE clause for the secondary layer
        :type where2: str | None
        :param relation: Spatial relationship type (intersects, contains, within, etc.)
        :type relation: str | None
        :param distance: Distance for distance-based spatial relationships
        :type distance: float | None
        :param unit: Unit of measurement for distance parameter
        :type unit: str | None
        :return: Response containing geographic data and layer metadata
        :rtype: ResponseFELGeo
        """
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            None,
            self.fel_geo,
            layer1,
            where1,
            layer2,
            where2,
            relation,
            distance,
            unit,
        )

    def __enter__(
            self,
    ) -> Self:
        """Enter the context manager (synchronous mode)."""
        return self

    def __exit__(
            self,
            exc_type,
            exc_val,
            exc_tb,
    ) -> bool:
        """Exit the context manager (synchronous mode)."""
        return False

    async def __aenter__(
            self,
    ) -> Self:
        """Enter the async context manager (asynchronous mode)."""
        return self

    async def __aexit__(
            self,
            exc_type,
            exc_val,
            exc_tb,
    ) -> bool:
        """Exit the async context manager (asynchronous mode)."""
        return False
