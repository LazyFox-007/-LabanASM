"""Convenience pipeline: source -> checked analysis -> MotionIR -> execution."""

from __future__ import annotations

from dataclasses import dataclass

from .checker import compile_source
from .ir import Analysis, build_ir
from .machine import Execution, execute


@dataclass
class Compilation:
    analysis: Analysis
    execution: Execution
    motion_ir: dict

    @property
    def status(self) -> str:
        return self.execution.status


def compile_text(text: str, source_name: str = "<memory>") -> Compilation:
    analysis = compile_source(text, source_name)
    # MotionIR is an immutable compile product.  Execution must not change it:
    # runtime action states and diagnostics live in Execution only.
    motion_ir = build_ir(analysis)
    execution = execute(analysis)
    return Compilation(analysis, execution, motion_ir)
