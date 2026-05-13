from typing import TYPE_CHECKING

from .task_info import TaskInfo, TaskStatus

if TYPE_CHECKING:
    from .task_manager import TaskManager, TaskManagerInMemory

_LAZY_IMPORTS = {
    "TaskManager": ("task_manager", "TaskManager"),
    "TaskManagerInMemory": ("task_manager", "TaskManagerInMemory"),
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
