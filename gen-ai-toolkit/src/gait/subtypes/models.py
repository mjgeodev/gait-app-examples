# -*- coding: utf-8 -*-
"""Pydantic models for managing ArcGIS layer subtypes."""

import logging
import os
from functools import lru_cache
from typing import List, Self

from pydantic import BaseModel, Field

from ..utils import get_filesystem

logger = logging.getLogger(__name__)


class NameCode(BaseModel):
    """Represents a subtype name and code pair.

    :param name: The name of the subtype.
    :param code: The code associated with the subtype.
    :rtype: NameCode
    """

    name: str
    code: int


class LayerNameCode(BaseModel):
    """Represents subtype information for a specific field in a layer.

    :param layer: The layer name or path.
    :param field: The field name that contains subtypes.
    :param name_code: List of subtype name-code pairs.
    :rtype: LayerNameCode
    """

    layer: str
    field: str
    name_code: List[NameCode] = Field(default_factory=list)


class LayerSubtypes(BaseModel):
    """Container for managing subtypes across multiple layers.

    Supports loading and dumping from:
    - Local files
    - S3 URLs (s3://)
    - Google Cloud Storage (gcs://)
    - Azure (az://)

    :param layer_name_code: List of LayerNameCode entries.
    :rtype: LayerSubtypes
    """

    layer_name_code: List[LayerNameCode] = Field(default_factory=list)

    @classmethod
    def load(
            cls,
            filename: str,
    ) -> Self:
        """Load a JSON file into a LayerSubtypes object.

        Supports:
        - local files
        - file:// URLs
        - S3 URLs (s3://)
        - Google cloud storage (gcs://)
        - Azure (az://)

        :param filename: The filename to load.
        :type filename: str
        :return: A LayerSubtypes instance loaded from the file.
        :rtype: LayerSubtypes
        """
        filesystem = get_filesystem(filename)
        logger.info(f"Loading LayerSubtypes from {filename}")
        with filesystem.open(
                os.path.expanduser(filename),
                mode="r",
                encoding="UTF-8",
        ) as fp:
            return cls.model_validate_json(fp.read())

    @classmethod
    @lru_cache(typed=False)
    def load_cache(
            cls,
            filename: str,
    ) -> Self:
        """Load a JSON file and cache it.

        Use LayerSubtypes.load_cache.cache_clear() to clear the cache.

        :param filename: The filename to load.
        :type filename: str
        :return: A cached LayerSubtypes instance loaded from the file.
        :rtype: LayerSubtypes
        """
        return cls.load(filename)

    def dump(
            self,
            filename: str,
            indent: int = 2,
    ) -> None:
        """Dump the LayerSubtypes object to a JSON file.

        Supports multiple file systems:
        - local files
        - S3 URLs (s3://)
        - file:// URLs
        - Google cloud storage URLs (gcs://)
        - Azure URLs (az://)

        :param filename: The filename to dump the object to.
        :type filename: str
        :param indent: The indentation to use for the JSON file. Defaults to 2.
        :type indent: int
        :return: None
        :rtype: None
        """
        json_data = self.model_dump_json(indent=indent)
        filesystem = get_filesystem(filename)
        with filesystem.open(
                os.path.expanduser(filename),
                mode="w",
                encoding="UTF-8",
        ) as fp:
            fp.write(json_data)
