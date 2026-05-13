from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from functools import lru_cache
from typing import Self

from pydantic import BaseModel, Field

from .route import Route
from ..utils import get_filesystem

logger = logging.getLogger(__name__)


class Routes(BaseModel):
    """Container for managing a list of semantic routes.

    This class provides utilities for storing, accessing, and serializing semantic routes
    that define intent patterns for routing and classification tasks.

    :param routes: List of routes.
    :type routes: list[Route]
    """
    routes: list[Route] = Field(default_factory=list)

    def __iadd__(
            self,
            route: Route,
    ) -> Self:
        """Add a route to the routes list using the += operator.

        :param route: The route to add.
        :type route: Route
        :return: The updated Routes object.
        :rtype: Self
        """
        self.routes.append(route)
        return self

    def __iter__(
            self,
    ) -> Iterator[Route]:
        """Iterate over all routes.

        :return: Iterator over routes.
        :rtype: Iterator[Route]
        """
        return iter(self.routes)

    def __len__(
            self,
    ) -> int:
        """Return the number of routes in the collection.

        :return: The count of routes.
        :rtype: int
        """
        return len(self.routes)

    def __getitem__(
            self,
            name: str,
    ) -> Route | None:
        """Get a route by name.

        :param name: The name of the route to retrieve.
        :type name: str
        :return: The route with the specified name, or None if not found.
        :rtype: Route | None
        """
        return next((_ for _ in self.routes if _.name == name), None)

    @staticmethod
    def _resolve_path(routes_path: str):
        """Resolve routes_path to a file path, appending Routes.json if it's a directory.

        :param routes_path: File or directory path.
        :return: Tuple of (filesystem, resolved_path).
        """
        routes_path = os.path.expanduser(routes_path)
        fs = get_filesystem(routes_path)
        if fs.isdir(routes_path):
            routes_path = f"{routes_path.rstrip('/')}{fs.sep}Routes.json"
        return fs, routes_path

    def dump(
            self,
            routes_path: str,
            indent: int = 2,
    ) -> None:
        """Dump routes to a file in JSON format.

        :param routes_path: Filename to dump routes to.
        :type routes_path: str
        :param indent: Indent to use for dumping routes. Defaults to 2.
        :type indent: int
        :return: None
        :rtype: None
        """
        json_data = self.model_dump_json(indent=indent)
        fs, routes_path = self._resolve_path(routes_path)
        with fs.open(
                routes_path,
                mode="w",
                encoding="UTF-8",
        ) as fp:
            fp.write(json_data)

    @staticmethod
    def load(
            routes_path: str,
    ) -> Routes:
        """Load routes from a JSON file and return a Routes object.

        If the file does not exist, returns an empty Routes object with a warning log message.

        :param routes_path: Path to load routes from.
        :type routes_path: str
        :return: The loaded Routes object, or an empty Routes object if the file does not exist.
        :rtype: Routes
        """
        fs, routes_path = Routes._resolve_path(routes_path)
        if fs.exists(routes_path):
            logger.info(f"Loading Routes from {routes_path}")
            with fs.open(
                    routes_path,
                    mode="r",
                    encoding="UTF-8",
            ) as fp:
                return Routes.model_validate_json(fp.read())
        else:
            logger.warning(f"Routes file not found: {routes_path}. Returning empty Routes object.")
            return Routes()

    @classmethod
    @lru_cache(typed=False)
    def load_cache(
            cls,
            routes_path: str,
    ) -> Routes:
        """Load routes from a JSON file with caching.

        Use ``Routes.load_cache.cache_clear()`` to clear the cache.

        :param routes_path: Path to load routes from.
        :return: Cached Routes object.
        :rtype: Routes
        """
        return cls.load(routes_path)
