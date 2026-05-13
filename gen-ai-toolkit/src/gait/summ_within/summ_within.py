from __future__ import annotations

# https://pro.arcgis.com/en/pro-app/latest/tool-reference/analysis/summarize-within.htm
#
import json
import logging
import os
from functools import lru_cache
from typing import Iterator, Self

from pydantic import BaseModel, Field

from ..utils import get_filesystem
from ..field_statistic import FieldStatistic

logger = logging.getLogger(__name__)


class SummarizeWithinModel(BaseModel):
    """Configuration for Summarize Within spatial analysis.

    Overlays a polygon layer with another layer to summarize the number of points,
    length of the lines, or area of the polygons within each polygon, and calculate
    attribute field statistics about the features within the polygons.

    This is useful for performing spatial aggregations and statistics calculations
    where you want to understand the characteristics of features that fall within
    boundary polygons.

    Example scenarios using Summarize Within:

    * From a layer of watershed boundaries and a layer of land-use boundaries by land-use type,
      calculate total acreage of land-use type for each watershed.
    * From a layer of parcels in a county and a layer of city boundaries, summarize the
      average value of vacant parcels within each city boundary.
    * From a layer of counties and a layer of roads, summarize the total mileage of roads
      by road type in each county.

    :ivar layer1: The polygon layer to summarize within.
    :ivar layer2: The layer to be summarized.
    :ivar where1: Optional SQL-like WHERE clause for filtering the polygon layer.
    :ivar where2: Optional SQL-like WHERE clause for filtering the summary layer.
    :ivar field_statistics: List of field statistics to compute for layer2 attributes.
    """
    layer1: str = Field(..., description="The polygon layer to summarize within.")
    layer2: str = Field(..., description="The layer to be summarized.")
    where1: str | None = Field(None, description="Optional SQL-like WHERE clause for filtering the polygon layer.")
    where2: str | None = Field(None, description="Optional SQL-like WHERE clause for filtering the summary layer.")
    field_statistics: list[FieldStatistic] = Field(
        default_factory=list,
        description="List of field in the layer 2 to use for computing the summary statistics.")


class SummarizeWithinTextMeta(BaseModel):
    """Text and metadata pair for Summarize Within analysis.

    Combines descriptive text with Summarize Within configuration metadata,
    allowing for storing both human-readable descriptions and structured
    analysis parameters together.

    :ivar text: The text content describing the analysis or its results.
    :ivar meta: The associated SummarizeWithinModel configuration metadata.
    """

    text: str
    meta: SummarizeWithinModel


class SummarizeWithinCollection(BaseModel):
    """A collection of Summarize Within text and metadata pairs.

    Provides a container for managing multiple Summarize Within analyses,
    with support for loading/saving from various file systems, iteration,
    and in-place addition operations.

    Supports loading and dumping from:
    - Local files
    - S3 URLs (s3://)
    - Google Cloud Storage (gcs://)
    - Azure (az://)

    :ivar text_meta: List of Summarize Within text and metadata pairs.
    """

    text_meta: list[SummarizeWithinTextMeta] = Field(default_factory=list)

    @classmethod
    def load(
            cls,
            filename: str,
    ) -> SummarizeWithinCollection:
        """Load a JSON file into a SummarizeWithinCollection object.

        The JSON file should be a bare array of objects, each with
        ``text`` and ``meta`` fields, where ``meta`` contains ``layer1``,
        ``layer2``, ``where1``, ``where2``, and ``field_statistics`` fields.

        Supports:
        - local files
        - file:// URLs
        - S3 URLs (s3://)
        - Google cloud storage (gcs://)
        - Azure (az://)

        :param filename: The filename to load.
        :return: A SummarizeWithinCollection instance loaded from the file.
        """
        filename = os.path.expanduser(filename)
        filesystem = get_filesystem(filename)
        logger.info(f"Loading SummarizeWithinCollection from {filename}")
        with filesystem.open(
                filename,
                mode="r",
                encoding="UTF-8",
        ) as fp:
            items = json.load(fp)
            text_meta = [SummarizeWithinTextMeta.model_validate(item) for item in items]
            return cls(text_meta=text_meta)

    @classmethod
    @lru_cache(typed=False)
    def load_cache(
            cls,
            filename: str,
    ) -> SummarizeWithinCollection:
        """Load a JSON file and cache it.

        Use SummarizeWithinCollection.load_cache.cache_clear() to clear the cache.

        :param filename: The filename to load.
        :return: A cached SummarizeWithinCollection instance loaded from the file.
        """
        return cls.load(filename)

    def dump(
            self,
            filename: str,
            indent: int = 2,
    ) -> None:
        """Dump the SummarizeWithinCollection object to a JSON file.

        Supports multiple file systems:
        - local files
        - S3 URLs (s3://)
        - file:// URLs
        - Google cloud storage URLs (gcs://)
        - Azure URLs (az://)

        :param filename: The filename to dump the object to.
        :param indent: The indentation to use for the JSON file.
        :return: None
        """
        json_data = [item.model_dump() for item in self.text_meta]
        filename = os.path.expanduser(filename)
        filesystem = get_filesystem(filename)
        with filesystem.open(
                filename,
                mode="w",
                encoding="UTF-8",
        ) as fp:
            json.dump(json_data, fp, ensure_ascii=False, indent=indent)

    def __iadd__(
            self,
            item: SummarizeWithinTextMeta,
    ) -> Self:
        """Append a SummarizeWithinTextMeta item to the collection using the += operator.

        Allows convenient addition of items to the collection using in-place addition:
        ``collection += SummarizeWithinTextMeta(text="...", meta=...)``

        :param item: A SummarizeWithinTextMeta instance to append to the collection.
        :return: Self for chaining operations.
        """
        self.text_meta.append(item)
        return self

    def __iter__(
            self,
    ) -> Iterator[SummarizeWithinTextMeta]:
        """Iterate over items in the collection.

        :return: An iterator over the text and metadata pairs.
        """
        return iter(self.text_meta)
