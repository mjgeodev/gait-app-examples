from __future__ import annotations

import os
import re
import json
from pathlib import Path
from typing import List, Tuple

from .dialog import Dialog
from .flow.flow_base import Node
from .observer import Observer
from .scratchpad import Scratchpad
from .utils import get_filesystem

Pattern = re.Pattern[str]


class ReplacePrompt(Node):
    """A node that performs regex pattern replacement on text.

    This node applies a sequence of regex pattern replacements to text stored
    in the scratchpad using re.sub(). Each pattern is applied sequentially to
    the result of the previous replacement. Supports configurable scratchpad key,
    optional patterns list, and loading patterns from a JSON file.
    """

    def __init__(
            self,
            patterns_path: str | Path | None = None,
            patterns: List[Tuple[str, str]] | None = None,
            scratchpad_key: str = "prompt",
            **kwargs
            ) -> None:
        """Initialize a NodeReplace object.

        :param patterns: A list of tuples containing (regex_pattern, replacement_text).
                        Each pattern will be applied sequentially using re.sub().
                        Defaults to an empty list if not provided.
        :param patterns_path: Optional path to a JSON file containing patterns.
                            If provided, patterns from this file will be used.
                            The JSON file should contain a list of [regex_pattern, replacement_text] pairs.
        :param scratchpad_key: The scratchpad key to read from and write to.
                              Defaults to "prompt".
        :param kwargs: Additional keyword arguments passed to Node.
        """
        super().__init__(**kwargs)
        self.scratchpad_key = scratchpad_key

        # Determine which patterns to use
        args = [patterns_path,
                os.path.expanduser(os.path.join(os.getenv("GAIT_HOME", "~"), "Replace.json")),
                ]
        # Get the first non-none value.
        path_name = next((arg for arg in args if arg is not None), None)
        if path_name is not None:
            # Load patterns from a JSON file (supports local, S3, GCS, Azure paths)
            path_name = os.path.expanduser(path_name)
            fs = get_filesystem(path_name)
            if fs.exists(path_name):
                with fs.open(path_name, mode="r", encoding="UTF-8") as f:
                    items = json.load(f)
            else:
                items = patterns or []
        else:
            items = patterns or []

        # Compile patterns once during initialization for performance
        self.compiled_patterns: List[Tuple[Pattern, str]] = [
            (re.compile(
                item["pattern"], re.IGNORECASE),
             item["replacement"])
            for item in items
        ]

    def _sub(
            self,
            text: str,
    ) -> str:
        for compiled_pattern, replacement in self.compiled_patterns:
            text = compiled_pattern.sub(replacement, text)
        return text

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Execute the node and perform pattern replacements on the text.

        Retrieves text from the scratchpad, applies all patterns sequentially
        using re.sub() with a case-insensitive flag, and stores the result back.

        :param scratchpad: A scratchpad instance containing the configured key.
        :param observer: An Observer instance for logging.
        :param dialog: An optional Dialog instance.
        :return: The DEFAULT action to continue the flow.
        """
        text = str(scratchpad.get(self.scratchpad_key, ""))
        text = self._sub(text)
        scratchpad[self.scratchpad_key] = text
        return Node.DEFAULT

    async def aexec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
            dialog: Dialog | None = None,
    ) -> str:
        """Asynchronously execute the node and perform pattern replacements.

        Async version that properly awaits scratchpad and observer operations.
        Retrieves text from the scratchpad, applies all patterns sequentially
        using re.sub() with a case-insensitive flag, and stores the result back.

        :param scratchpad: A scratchpad instance containing the configured key.
        :param observer: An Observer instance for logging.
        :param dialog: An optional Dialog instance.
        :return: The DEFAULT action to continue the flow.
        """
        text = str(await scratchpad.get_async(self.scratchpad_key, ""))
        text = self._sub(text)
        await scratchpad.set_async(self.scratchpad_key, text)
        return Node.DEFAULT
