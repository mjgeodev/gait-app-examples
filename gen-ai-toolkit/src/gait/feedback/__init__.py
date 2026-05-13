from typing import TYPE_CHECKING

# Lightweight import
from .feedback import Feedback

if TYPE_CHECKING:
    from .feedback_csv import FeedbackCSV
    from .feedback_json import FeedbackJSON
    from .feedback_manager import FeedbackManager
    from .feedback_manager import FEEDBACK_PROVIDERS
    from .feedback_sql import FeedbackSQL, FEEDBACK_PREFIXES

_LAZY_IMPORTS = {
    "FeedbackCSV": ("feedback_csv", "FeedbackCSV"),
    "FeedbackJSON": ("feedback_json", "FeedbackJSON"),
    "FeedbackManager": ("feedback_manager", "FeedbackManager"),
    "FeedbackSQL": ("feedback_sql", "FeedbackSQL"),
    "FEEDBACK_PROVIDERS": ("feedback_manager", "FEEDBACK_PROVIDERS"),
    "FEEDBACK_PREFIXES": ("feedback_sql", "FEEDBACK_PREFIXES"),
}


def __getattr__(name: str):
    if name in _LAZY_IMPORTS:
        module_name, attr_name = _LAZY_IMPORTS[name]
        from importlib import import_module
        module = import_module(f".{module_name}", package=__name__)
        attr = getattr(module, attr_name)
        globals()[name] = attr
        return attr
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
