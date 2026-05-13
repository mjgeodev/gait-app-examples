import os
import re
from abc import ABCMeta, abstractmethod
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Set, Tuple

try:
    from typing import override
except ImportError:
    from typing_extensions import override


class OperatorReplacer:
    """A utility class for replacing comparison operators with natural language equivalents.

    This class converts mathematical and comparison operators (<=, >=, !=, <>, ==, <, >, =)
    into their natural language equivalents for improved text processing and readability.
    The class pre-compiles regex patterns for efficient repeated use.

    Example:
        >>> replacer = OperatorReplacer()
        >>> replacer.replace("x >= 10 and y != 5")
        'x greater than or equal to 10 and y not equal to 5'
    """

    def __init__(
        self,
        additional_patterns: Optional[List[Tuple[str, str]]] = None,
    ):
        """Initialize the OperatorReplacer with pre-compiled regex patterns.

        Sets up regex patterns for replacing comparison operators with their
        natural language equivalents. Patterns are pre-compiled for better
        performance during repeated use.

        :param additional_patterns: Optional list of additional (pattern, replacement) tuples
            to extend the default operator replacements. Each tuple contains a regex pattern
            string and its replacement text. These patterns are appended to the default patterns.
        :type additional_patterns: Optional[List[Tuple[str, str]]]
        """
        # Pre-compile patterns for better performance with repeated use
        self.patterns = [
            (re.compile(r"\s*<=\s*"), " less than or equal to "),
            (re.compile(r"\s*>=\s*"), " greater than or equal to "),
            (re.compile(r"\s*!=\s*"), " not equal to "),
            (re.compile(r"\s*<>\s*"), " not equal to "),
            (re.compile(r"\s*==\s*"), " equals "),
            (re.compile(r"\s*<\s*"), " less than "),
            (re.compile(r"\s*>\s*"), " greater than "),
            (re.compile(r"\s*=\s*"), " is "),
        ]

        # Add additional patterns if provided
        if additional_patterns:
            for pattern_str, replacement in additional_patterns:
                self.patterns.append((re.compile(pattern_str), replacement))

    def replace(
        self,
        text,
    ):
        """Replace comparison operators in text with natural language equivalents.

        Processes the input text by applying all pre-compiled regex patterns to
        replace mathematical operators with their natural language counterparts.
        Also normalizes whitespace by collapsing multiple spaces into single spaces
        and trimming leading/trailing whitespace.

        :param text: The input text containing comparison operators to replace
        :type text: str
        :return: Text with operators replaced by natural language equivalents
        :rtype: str

        Example:
            >>> replacer = OperatorReplacer()
            >>> replacer.replace("value >= 100")
            'value greater than or equal to 100'
        """
        result = text
        for pattern, replacement in self.patterns:
            result = pattern.sub(replacement, result)
        return re.sub(r"\s+", " ", result).strip()


class StopWords(metaclass=ABCMeta):
    @staticmethod
    def _is_float(
        word: str,
    ) -> bool:
        """Check if a word is a valid floating point number.

        :param word: The word to check.
        :type word: str
        :return: True if the word is a valid floating point number, False otherwise.
        :rtype: bool
        """
        try:
            _ = float(word)
            return True
        except ValueError:
            return False

    def _remove_stop_words(
        self,
        words: List[str],
        stop_words: Set[str],
    ) -> str:
        """Remove stop words from a list of words and clean non-alphanumeric characters.

        Processes a list of words by filtering out stop words, preserving floating point
        numbers, and cleaning punctuation from remaining words.

        :param words: List of words to process
        :type words: List[str]
        :param stop_words: Set of stop words to filter out
        :type stop_words: Set[str]
        :return: Space-separated string of cleaned words
        :rtype: str
        """
        clean_words = []
        for word in words:
            if word in stop_words:
                continue
            elif self._is_float(word):
                clean_words.append(word)
            else:
                clean_word = "".join(char for char in word if char.isalnum())
                if clean_word:  # Only add non-empty words
                    clean_words.append(clean_word)

        return " ".join(clean_words)

    @abstractmethod
    def remove_stop_words(
        self,
        text,
    ) -> str:
        """Remove stop words from the input text.

        Tokenizes the input text, filters out stop words and non-alphabetic tokens,
        and returns the cleaned text as a space-separated string.

        :param text: The input text to filter
        :type text: str
        :return: Text with stop words removed
        :rtype: str
        """
        pass


@dataclass(slots=True)
class StopWordsNLTK(StopWords):
    """A class for removing stop words from text using NLTK.

    This class provides functionality to filter out stop words from text input
    using NLTK's stopwords corpus and word tokenization. It supports lazy loading
    of NLTK resources and custom stop words.

    :param tokenizer_model: NLTK tokenizer model name, defaults to "punkt"
    :type tokenizer_model: str
    :param stopwords_model: NLTK stopwords model name, defaults to "stopwords"
    :type stopwords_model: str
    :param language: Language for stop words, defaults to "english"
    :type language: str
    :param include_words: A list of words to include tho they are in the exclude list.
    :type include_words: Set[str]
    :param exclude_words: Additional custom words to exclude
    :type exclude_words: Set[str]
    :param nltk_data_path: Optional custom NLTK data path
    :type nltk_data_path: str, optional
    """

    tokenizer_model: str = "punkt"
    stopwords_model: str = "stopwords"
    language: str = "english"
    include_words: Set[str] = field(default_factory=set)
    exclude_words: Set[str] = field(default_factory=set)
    nltk_data_path: Optional[str] = None  # Optional custom NLTK data path

    _word_tokenize: Optional[Callable[[str], list]] = field(
        default=None, init=False, repr=False
    )
    _stop_words: Optional[Set[str]] = field(default=None, init=False, repr=False)

    def __post_init__(
        self,
    ):
        """Post-initialization to set up NLTK resources and stop words.

        Initializes NLTK tokenizer and stopwords, downloads required NLTK data
        if not already present, and sets up the internal stop words set by
        combining default language stop words with custom exclude words and
        removing any include words.

        :raises ImportError: If NLTK package is not installed
        """
        self.include_words = {word.lower() for word in self.include_words}
        try:
            import nltk
            from nltk.corpus import stopwords
            from nltk.data import find

            # Set custom NLTK data path if provided
            if self.nltk_data_path and os.path.exists(self.nltk_data_path):
                nltk.data.path.insert(0, self.nltk_data_path)

            # Check if packages are already downloaded before downloading
            # Can use environment variable: NLTK_DATA
            try:
                find(f"tokenizers/{self.tokenizer_model}")
            except LookupError:
                if not self.nltk_data_path:  # Only download if no custom path
                    nltk.download(self.tokenizer_model)

            try:
                find(f"corpora/{self.stopwords_model}")
            except LookupError:
                if not self.nltk_data_path:  # Only download if no custom path
                    nltk.download(self.stopwords_model)

            self._stop_words = set(stopwords.words(self.language)) | self.exclude_words
            self._stop_words -= self.include_words
            self._word_tokenize = nltk.tokenize.word_tokenize
        except ImportError:
            raise ImportError(
                "StopWords uses the 'nltk' package. Install with: pip install nltk"
            )

    @override
    def remove_stop_words(
        self,
        text: str,
    ) -> str:
        """Remove stop words from the input text.

        Tokenizes the input text, filters out stop words and non-alphabetic tokens,
        and returns the cleaned text as a space-separated string.

        :param text: The input text to filter
        :type text: str
        :return: Text with stop words removed
        :rtype: str
        """
        words = self._word_tokenize(text.lower())
        return self._remove_stop_words(words, self._stop_words)


@dataclass(slots=True)
class StopWordsSimple(StopWords):
    """A simple stop words implementation without external dependencies.

    This class provides basic stop word filtering functionality using a predefined
    set of common English stop words. It removes punctuation and filters words
    without requiring NLTK or other external libraries.

    :param stop_words: Custom stop words to use, defaults to None (uses built-in set)
    :type stop_words: Optional[Set[str]]
    """

    stop_words: Optional[Set[str]] = field(default=None)

    def __post_init__(
        self,
    ):
        """Initialize with default stop words if none provided.

        Sets up a comprehensive set of common English stop words if no custom
        stop words were provided during initialization. This ensures the class
        is always ready to filter text.
        """
        if self.stop_words is None:
            # Basic set of common English stop words
            self.stop_words = {
                "a",
                "an",
                "and",
                "are",
                "as",
                "at",
                "be",
                "by",
                "for",
                "from",
                "has",
                "he",
                "in",
                "is",
                "it",
                "its",
                "of",
                "on",
                "that",
                "the",
                "to",
                "was",
                "will",
                "with",
                "i",
                "you",
                "we",
                "they",
                "this",
                "but",
                "or",
                "not",
                "can",
                "had",
                "have",
                "his",
                "her",
                "him",
                "she",
                "me",
                "my",
                "us",
                "our",
                "their",
                "them",
            }

    def remove_stop_words(
        self,
        text,
    ) -> str:
        """Remove stop words from the input text using simple string processing.

        Converts text to lowercase, removes punctuation, splits into words,
        and filters out stop words. This is a lightweight alternative to
        NLTK-based processing.

        :param text: The input text to filter
        :type text: str
        :return: Text with stop words removed
        :rtype: str
        """
        words = text.lower().split()
        return self._remove_stop_words(words, self.stop_words)


@dataclass(slots=True)
class StopWordsNoop(StopWords):
    """A no-op implementation of StopWords that returns text unchanged.

    This class provides a pass-through implementation that doesn't remove
    any stop words, returning the original text unchanged. Useful for
    testing or when stop word removal is not desired.
    """

    def remove_stop_words(
        self,
        text: str,
    ) -> str:
        """Return the input text unchanged.

        This no-op implementation simply returns the original text without
        any processing or stop word removal.

        :param text: The input text to process
        :type text: str
        :return: The original text unchanged
        :rtype: str
        """
        return text


if __name__ == "__main__":
    stopwords = StopWordsSimple()
    print(stopwords.remove_stop_words("Hello a 123.4    World!"))
