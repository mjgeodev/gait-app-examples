from __future__ import annotations

import importlib
import inspect
import os
import threading
from abc import ABCMeta, abstractmethod
from datetime import datetime, timedelta
from typing import Any
from typing import Callable, Dict, Optional

import requests
from rich.pretty import pprint


class ParamsCallable(metaclass=ABCMeta):
    """Abstract base class for parameter factories.

    Implementations must provide a __call__ method that takes a dictionary of
    parameters and returns a modified dictionary.
    """

    @abstractmethod
    def __call__(
        self,
        params,
    ) -> Dict[str, Any]:
        """Augment parameters with additional key-value pairs.

        :param params: The original parameters.
        :return: The modified parameters.
        """
        pass


class ParamsFactory(ParamsCallable):
    """
    Dynamically loads and invokes a callable (class or function) specified
    by the GAIT_PARAMS_FACTORY environment variable to retrieve a dictionary of parameters.

    The env var should contain a fully qualified name like:
        "mymodule.submodule.MyKeyProvider"
        "mypackage.get_api_key"

    Returns empty dict if the environment variable is not set.
    """

    def __init__(
        self,
        env_var: str | None = None,
    ) -> None:
        """Initialize ParamsFactory with optional environment variable name.

        :param env_var: Environment variable name to check for the callable path.
                       Defaults to "GAIT_PARAMS_FACTORY".
        """
        self.env_var = env_var or "GAIT_PARAMS_FACTORY"
        self._callable = None

    def __call__(
        self,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Load and invoke a callable from the environment to augment parameters.

        Dynamically loads a callable from the path specified in the environment variable
        and invokes it with the provided parameters. If the environment variable is not
        set, returns the original parameters unchanged.

        :param params: The original parameters dictionary.
        :return: The augmented parameters dictionary.
        :raises ImportError: If the module cannot be imported.
        :raises AttributeError: If the callable is not found in the module.
        :raises TypeError: If the target is not callable.
        """
        func_path = os.environ.get(self.env_var)

        if not func_path:
            return params

        callable_obj = self._load_callable(func_path)

        # If it's a class, instantiate it first
        if inspect.isclass(callable_obj):
            instance = callable_obj()
            return instance(params)

        # Otherwise, it's already a callable (function, lambda, etc.)
        return callable_obj(params)

    def _load_callable(
        self,
        dotted_path: str,
    ) -> Callable:
        """Import and return a callable from a fully qualified dotted path.

        Dynamically imports the specified module and retrieves the callable
        (class or function) from it. The result is cached to avoid repeated imports.

        :param dotted_path: Fully qualified path (e.g., "mymodule.MyClass" or "package.module.func").
        :return: The imported callable (class or function).
        :raises ValueError: If the dotted path does not contain a dot separator.
        :raises ImportError: If the module cannot be imported.
        :raises AttributeError: If the attribute is not found in the module.
        :raises TypeError: If the attribute is not callable.
        """
        if self._callable:
            return self._callable

        if "." not in dotted_path:
            raise ValueError(
                f"Invalid path '{dotted_path}': expected 'module.ClassName' or " f"'package.module.callable_name'"
            )

        module_path, attr_name = dotted_path.rsplit(".", 1)

        # Validate that every component is a legal Python identifier to
        # prevent injection of arbitrary strings into importlib.
        for part in module_path.split("."):
            if not part.isidentifier():
                raise ValueError(f"Invalid module path component '{part}' in '{dotted_path}'")
        if not attr_name.isidentifier():
            raise ValueError(f"Invalid attribute name '{attr_name}' in '{dotted_path}'")

        try:
            module = importlib.import_module(module_path)
        except ImportError as e:
            raise ImportError(f"Could not import module '{module_path}': {e}") from e

        try:
            callable_obj = getattr(module, attr_name)
        except AttributeError as e:
            raise AttributeError(f"Module '{module_path}' has no attribute '{attr_name}'") from e

        if not callable(callable_obj):
            raise TypeError(f"'{dotted_path}' is not callable")

        self._callable = callable_obj
        return callable_obj


class KVFactory(ParamsCallable):
    """
    Thread-safe key/value provider that fetches values from a URL
    and caches them for a configurable expiration period.

    Returns a dict mapping the provided key name to the retrieved value.
    """

    def __init__(
        self,
        key: str,
        url: str,
        expiration_minutes: float = 60,
    ) -> None:
        """Initialize KVFactory with URL-based value caching.

        Creates a thread-safe factory that fetches and caches a value from a URL
        with automatic expiration.

        :param key: The parameter key to use when merging with params dict.
        :param url: The URL to fetch the value from.
        :param expiration_minutes: Cache expiration time in minutes. Defaults to 60.
        """
        self.key = key
        self.url = url
        self.expiration_minutes = expiration_minutes
        self._value: Optional[str] = None
        self._expires_at: Optional[datetime] = None
        self._lock = threading.Lock()

    def __call__(
        self,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Augment parameters with cached URL-fetched value.

        Thread-safe retrieval with double-check locking pattern to minimize
        contention. Fetches a fresh value if cached value is expired or missing.

        :param params: The original parameters dictionary.
        :return: Updated parameters with the fetched value merged under the key.
        :raises RuntimeError: If fetching the value from the URL fails.
        """
        # Fast path: check without lock first
        if not self._is_valid():
            # Slow path: acquire lock and refresh
            with self._lock:
                # Double-check after acquiring the lock (another thread may have refreshed)
                if not self._is_valid():
                    self._refresh_value()

        return params | {self.key: self._value}

    def _is_valid(
        self,
    ) -> bool:
        """Check if the cached value exists and hasn't expired.

        :return: True if a valid cached value exists and expiration time has not passed,
                 False otherwise.
        """
        return self._value is not None and self._expires_at is not None and datetime.now() < self._expires_at

    def _refresh_value(
        self,
    ) -> None:
        """Fetch a new value from the URL and update the expiration timestamp.

        Makes an HTTP GET request to the configured URL with a 30-second timeout,
        extracts the response text, and updates the expiration timestamp.

        :raises RuntimeError: If the HTTP request fails or returns an error status.
        """
        try:
            response = requests.get(self.url, timeout=30)
            response.raise_for_status()
            self._value = response.text.strip()
            self._expires_at = datetime.now() + timedelta(minutes=self.expiration_minutes)
        except requests.RequestException as e:
            raise RuntimeError(f"Failed to fetch value from '{self.url}': {e}") from e

    def invalidate(
        self,
    ) -> None:
        """Manually invalidate the cached value, forcing a refresh on the next call.

        Thread-safe operation that clears the cached value and expiration timestamp.
        The next call to __call__ will trigger a fresh fetch from the URL.
        """
        with self._lock:
            self._value = None
            self._expires_at = None


class ParamsPPrint(ParamsCallable):
    """
    Debugging tool that pretty-prints parameters using rich.pretty.

    Augments parameters by printing them in an expanded, colorized format
    using the Rich library. Useful for inspecting parameter dictionaries
    during development and debugging.
    """

    def __init__(
        self,
        label: str | None = None,
    ) -> None:
        """Initialize ParamsPPrint with optional debug label.

        :param label: Optional label to display before parameters.
                     If None, no label is printed.
        """
        self.label = label

    def __call__(
        self,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Pretty-print parameters and return them unchanged.

        Prints the parameters dictionary in expanded format using rich.pretty.pprint()
        for better readability during debugging. The parameters are returned unchanged,
        allowing this factory to be used as a debugging pass-through in parameter chains.

        :param params: The parameters dictionary to print and return.
        :return: The original parameters dictionary, unmodified.
        """
        if self.label:
            print(f"\n[DEBUG] {self.label}")
        else:
            print("\n[DEBUG] Parameters:")
        pprint(params, expand_all=True)
        return params
