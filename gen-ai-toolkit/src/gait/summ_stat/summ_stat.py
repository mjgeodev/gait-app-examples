from __future__ import annotations

# https://pro.arcgis.com/en/pro-app/latest/tool-reference/analysis/summary-statistics.htm
#
import json
import logging
import os
from functools import lru_cache
from typing import Iterator, Self

from pydantic import BaseModel, Field

from ..field_statistic import FieldStatistic
from ..utils import get_filesystem

logger = logging.getLogger(__name__)


class SummaryStatisticModel(BaseModel):
    """Configuration for summary statistics computation.

    :ivar layer: The input layer name.
    :ivar where: Optional SQL where clause.
    :ivar field_statistics: List of field statistics to compute. Defaults to an empty list.
    :ivar case_field: Optional list of fields to group by (case fields). Defaults to None.
    """

    layer: str
    where: str | None = None
    field_statistics: list[FieldStatistic] = Field(default_factory=list)
    case_field: list[str] | None = None


class SummaryStatisticTextMeta(BaseModel):
    """Text and metadata pair for summary statistics.

    :ivar text: The text content.
    :ivar meta: The associated summary statistics metadata.
    """

    text: str
    meta: SummaryStatisticModel


class SummaryStatisticCollection(BaseModel):
    """A collection of summary statistics text and metadata pairs.

    :ivar text_meta: List of summary statistics text and metadata pairs. Defaults to an empty list.
    """

    text_meta: list[SummaryStatisticTextMeta] = Field(default_factory=list)

    @classmethod
    def load(
        cls,
        filename: str,
    ) -> Self:
        """Load a JSON file into a SummaryStatisticCollection object.

        The JSON file should be a bare array of objects, each with
        ``text`` and ``meta`` fields, where ``meta`` contains ``layer``,
        ``where``, ``field_statistics``, and ``case_field`` fields.

        Supports:
        - local files
        - file:// URLs
        - S3 URLs (s3://)
        - Google cloud storage (gcs://)
        - Azure (az://)

        :param filename: The filename to load.
        :return: A SummaryStatisticCollection instance loaded from the file.
        """
        logger.info(f"Loading SummaryStatisticCollection from {filename}")
        filename = os.path.expanduser(filename)
        filesystem = get_filesystem(filename)
        with filesystem.open(
            filename,
            mode="r",
            encoding="UTF-8",
        ) as fp:
            items = json.load(fp)
            text_meta = [SummaryStatisticTextMeta.model_validate(item) for item in items]
            return cls(text_meta=text_meta)

    @classmethod
    @lru_cache(typed=False)
    def load_cache(
        cls,
        filename: str,
    ) -> Self:
        """Load a JSON file and cache it.

        Use SummStatCollection.load_cache.cache_clear() to clear the cache.

        :param filename: The filename to load.
        :return: A cached SummStatCollection instance loaded from the file.
        """
        return cls.load(filename)

    def dump(
        self,
        filename: str,
        indent: int = 2,
    ) -> None:
        """Dump the SummStatCollection object to a JSON file.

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
        item: SummaryStatisticTextMeta,
    ) -> Self:
        """Append a SummaryStatisticTextMeta item to the collection using the += operator.

        Allows convenient addition of items to the collection using in-place addition:
        ``collection += SummaryStatisticTextMeta(text="...", meta=...)``

        :param item: A SummaryStatisticTextMeta instance to append to the collection.
        :return: Self for chaining operations.
        """
        self.text_meta.append(item)
        return self

    def __iter__(
        self,
    ) -> Iterator[SummaryStatisticTextMeta]:
        """Iterate over messages in the sliding window.

        :return: An iterator over the messages.
        """
        return iter(self.text_meta)
