"""LabanASM: a textual, symbolically executable movement language.

This package implements the 0.1 vertical slice described in docs/.  It has no
third-party dependencies.
"""

__version__ = "0.1.1"

from .compiler import Compilation, compile_text
from .checker import compile_source
from .machine import Execution, execute, execution_to_dict
from .ir import build_ir

__all__ = [
    "__version__",
    "compile_text",
    "compile_source",
    "execute",
    "build_ir",
    "Compilation",
    "Execution",
    "execution_to_dict",
]
