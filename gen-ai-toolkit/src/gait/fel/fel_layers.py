from __future__ import annotations

import logging
import os
from functools import lru_cache
from typing import Iterator, List, Self

from pydantic import BaseModel, Field

from .fel_layer import Layer
from ..monad import Option, option
from ..utils import get_filesystem

logger = logging.getLogger(__name__)


class Layers(BaseModel):
    """
    A class representing a collection of geospatial layers.

    Attributes
    ----------
    layers : List[Layer]
        The list of geospatial layers.
    """

    layers: List[Layer] = Field(default_factory=list)

    class Config:
        slots = True
        frozen = True

    def __add__(
            self,
            that: Self,
    ) -> Self:
        """Add two Layers instances together.

        :param that: The other Layers instance to add.
        :return: A new Layers instance with combined attributes.
        """
        name_layer = {_.name: _ for _ in self.layers}
        for layer in that.layers:
            if layer.name not in name_layer:
                name_layer[layer.name] = layer
            else:
                name_layer[layer.name] += layer

        return Layers(layers=list(name_layer.values()))

    def __iter__(
            self,
    ) -> Iterator[Layer]:
        """Return an iterator over the layers.

        :return: An iterator over the Layer instances.
        """
        return iter(self.layers)

    @property
    def has_layers(
            self,
    ) -> bool:
        """Check if the Layers object has layers.

        :return: True if the Layers object contains layers, False otherwise.
        """
        return bool(self.layers)

    # @lru_cache(typed=False)
    # By default, typed is False. If set to True, the cache will store results for different types
    # separately, even if their values are identical.
    # This is very relevant to int and float.
    # If typed is False, 1 and 1.0 will be considered the same key.
    def find_layer(
            self,
            name: str | None,
    ) -> Layer | None:
        """Final a layer. This will search by either name, alias, or uri.


        :param name: The name of the layer.
        :return: The Layer instance if found, None otherwise.
        """
        name_lower = name.lower() if name else ""
        return next((layer for layer in self.layers if
                     (layer.uri == name
                      or layer.name.lower() == name_lower
                      or layer.alias.lower() == name_lower
                      )), None)

    def find_layer_opt(
            self,
            name: str,
    ) -> Option[Layer]:
        """@Deprecated - use find_layer_cache instead.

        Return the option of a Layer instance with the given name.

        :param name: The name of the layer.
        :return: Option containing the Layer instance if found, Empty otherwise.
        """
        name_lower = name.lower()
        return option(next((layer for layer in self.layers if layer.name.lower() == name_lower), None))

    @staticmethod
    def load(
            filename: str,
    ) -> "Layers":
        """Static method to load a JSON file into a Layers object.

        Supports:
        - local files
        - file:// URLs
        - S3 URLs (s3://)
        - Google cloud storage (gcs://)
        - Azure (az://)

        :param filename: The filename to load.
        """
        filename = os.path.expanduser(filename)
        filesystem = get_filesystem(filename)
        if filesystem.isdir(filename):
            filename = f"{filename.rstrip('/')}{filesystem.sep}Layers.json"
        logger.info(f"Loading Layers from {filename}")
        with filesystem.open(
                filename,
                mode="r",
                encoding="UTF-8",
        ) as fp:
            return Layers.model_validate_json(fp.read())

    @classmethod
    @lru_cache(typed=False)
    def load_cache(
            cls,
            filename: str,
    ) -> "Layers":
        """Static method to load a JSON file and cache it.

        Use Layers.load_cache.cache_clear() to clear the cache.

        :param filename: The filename to load.
        """
        return cls.load(filename)

    def prune(
            self,
            min_len_values: int = 1,
    ) -> "Layers":
        """Return a new Layers instance with pruned layers with no columns.

        :param min_len_values: The minimum number of values per column.
        :return: A new Layers instance with pruned layers.
        """
        return Layers(layers=self.prune_layers(min_len_values))

    def prune_layers(
            self,
            min_len_values: int = 1,
    ) -> List[Layer]:
        """Return a list of Layer instances with pruned columns.

        :param min_len_values: The minimum number of values in a column.
        :return: A list of pruned Layer instances.
        """
        layers = [layer.prune_columns(min_len_values) for layer in self.layers]
        return [_ for _ in layers if _.has_columns]

    def dump(
            self,
            filename: str,
            indent: int = 2,
    ) -> None:
        """Dump the Layers object to a JSON file.

        Supports multiple file systems:
        - local files
        - S3 URLs (s3://)
        - file:// URLs
        - Google cloud storage URLs (gcs://)
        - Azure URLs (az://)

        :param filename: The filename to dump the object to.
        :param indent: The indentation to use for the JSON file.
        """
        json_data = self.model_dump_json(indent=indent)
        filename = os.path.expanduser(filename)
        filesystem = get_filesystem(filename)
        if filesystem.isdir(filename):
            filename = f"{filename.rstrip('/')}{filesystem.sep}Layers.json"
        with filesystem.open(
                filename,
                mode="w",
                encoding="UTF-8",
        ) as fp:
            fp.write(json_data)

    def to_ddl(
            self,
    ) -> str:
        """Return the SQL DDL for the layers.

        :return: A string containing SQL DDL statements for all layers.
        """
        ddl_statements = [layer.to_ddl() for layer in self.layers]
        return "\n\n".join(ddl_statements)

    @property
    def attributes(
            self,
    ) -> str:
        """Get combined attributes from all layers.

        Concatenates the attributes of all layers in this collection,
        separated by double newlines for readability.

        :return: A string containing the attributes of all layers joined by double newlines.
        """
        return "\n\n".join([_.attributes for _ in self.layers])
