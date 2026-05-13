import re
from typing import List

from pydantic import BaseModel, Field


class PatternRepl(BaseModel):
    """Class to replace a pattern with its replacement.

    :param pattern: Pattern to replace
    :type pattern: str
    :param repl: Replacement pattern
    :type repl: str
    """
    pattern: str
    repl: str

    class Config:
        slots = True
        frozen = True


class PatternHint(BaseModel):
    """Class to match pattern with a list of hints.

    :param pattern: Pattern to match
    :type pattern: str
    :param hints: List of hints
    :type hints: List[str]
    """
    pattern: str
    hints: List[str] = Field(default_factory=list)

    class Config:
        slots = True
        frozen = True


class Aliases(BaseModel):
    aliases: List[PatternRepl] = Field(default_factory=list)
    excludes: List[str] = Field(default_factory=list)
    hints: List[PatternHint] = Field(default_factory=list)

    class Config:
        slots = True
        frozen = True

    def __post_init__(
            self,
    ):
        self.dollar_pattern = re.compile(r'\$\{([^}]+)\}')  # Find all ${key} placeholders

    def _replace(
            self,
            text: str,
    ) -> str:
        """
        Replace ${key} placeholders in text with values from aliases.

        Args:
            text: The text containing ${key} placeholders to replace

        Returns:
            Text with placeholders replaced by alias values
        """

        def _replace_match(
                match,
        ) -> str:
            key = match.group(1)
            for alias in self.aliases:
                if alias.pattern == key:
                    return alias.repl
            return match.group(0)

        return re.sub(self.dollar_pattern, _replace_match, text)

    def get_hints(
            self,
            text: str,
    ) -> List[str]:
        for hint in self.hints:
            if re.match(hint.pattern, text):
                return [re.sub(hint.pattern, _, text) for _ in hint.hints]
        return []

    def get_alias(
            self,
            text: str,
    ) -> str:
        """Get the alias to given text.

        :param text: The text to find an alias for it.
        """
        for alias in self.aliases:
            if re.match(alias.pattern, text):
                return re.sub(alias.pattern, alias.repl, text)
        return text

    def should_exclude(
            self,
            text: str,
    ) -> bool:
        """
        Check if a text should be excluded based on exclude patterns.

        Args:
            text: The text to check.

        Returns:
            True if the key should be excluded, False otherwise.
        """
        for pattern in self.excludes:
            if re.match(
                    pattern,
                    text):
                return True

        return False


if __name__ == "__main__":
    aliases = Aliases(
        aliases=[
            PatternRepl(pattern="foo", repl="bar"),
            PatternRepl(pattern="foo(.+)", repl="bar\\1")
        ],
        excludes=["foo", ".*_in$"],
    )
    print(aliases.get_alias("foo"))
    print(aliases.get_alias("foo123"))
    print(aliases.should_exclude("bar_in"))
    print(aliases.model_dump_json())
