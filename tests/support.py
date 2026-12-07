from __future__ import annotations

from labanasm.compiler import Compilation, compile_text
from labanasm.machine import Execution
from labanasm.semantics import format_time

BASE_INIT = """init:
    set support.L, P.mid
    set support.R, P.mid
    set arm.L, P.low
    set arm.R, P.low
    set facing, F
"""


def program(body: str, init: str = BASE_INIT) -> str:
    return init.rstrip() + "\n\n" + body.strip() + "\n"


def compile_laban(text: str, name: str = "<test>") -> Compilation:
    return compile_text(text, name)


def codes(comp: Compilation) -> list[str]:
    return [d.code for d in comp.execution.diagnostics]


def errors(comp: Compilation) -> list[str]:
    return [d.code for d in comp.execution.diagnostics if d.severity == "error"]


def warnings(comp: Compilation) -> list[str]:
    return [d.code for d in comp.execution.diagnostics if d.severity != "error"]


def has_error(comp: Compilation, code: str) -> bool:
    return code in errors(comp)


def final(comp: Compilation, target: str) -> dict:
    state = comp.execution.final_state
    if target in state["arms"]:
        return state["arms"][target]
    return state["supports"][target]


def initial(comp: Compilation, target: str) -> dict:
    state = comp.execution.initial_state
    if target in state["arms"]:
        return state["arms"][target]
    return state["supports"][target]


def phase_at(comp: Compilation, t: str | float | int):
    from fractions import Fraction

    target = Fraction(str(t))
    for phase in comp.execution.timeline:
        if phase.start <= target < phase.end:
            return phase
    return None


def final_time(comp: Compilation) -> str:
    return format_time(comp.execution.final_time)


def action(comp: Compilation, action_id: str):
    return next(a for a in comp.analysis.actions if a.id == action_id)
