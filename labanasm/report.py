"""Human-readable rendering of symbolic execution."""

from __future__ import annotations

from typing import Iterable

from .ir import Action, SymValue, ValueKind
from .machine import Execution, Phase
from .semantics import format_time


def _vector(vec) -> str:
    if vec is None:
        return "none"
    return "(" + ",".join(str(x) for x in vec) + ")"


def format_value(value: SymValue | dict) -> str:
    if isinstance(value, SymValue):
        kind = value.kind
        spec = value.spec
        direction = value.direction
        level = value.level
        body = value.vector_body
        room = value.vector_room
        origin = value.origin
    else:
        kind = ValueKind(value["kind"])
        spec = value.get("spec")
        direction = value.get("direction")
        level = value.get("level")
        body = value.get("vector_body")
        room = value.get("vector_room")
        origin = value.get("origin", "explicit")

    if kind == ValueKind.LIMB_POSITION:
        suffix = f" [body={_vector(body)} room={_vector(room)}]"
        if origin == "default-init":
            suffix += " (default UNKNOWN would be expected, but this is a concrete value)"
        return f"{spec}{suffix}"
    if kind == ValueKind.SUPPORT_LEVEL:
        return f"{spec} (contact)"
    if kind == ValueKind.ANY:
        return "ANY (performer choice)"
    if kind == ValueKind.UNKNOWN:
        return "UNKNOWN (information absent)"
    if kind == ValueKind.NONE:
        return "NONE (no support)"
    return str(kind)


def _action_by_id(execution: Execution) -> dict[str, Action]:
    return {a.id: a for a in execution.analysis.actions}


def _action_summary(action: Action) -> str:
    if action.op == "MOVE":
        dest = action.destination.text() if action.destination else "?"
        return f"{action.id} MOVE {action.target} -> {dest} [{format_time(action.start)},{format_time(action.end)})"
    if action.op == "HOLD":
        return f"{action.id} HOLD {action.target} [{format_time(action.start)},{format_time(action.end)})"
    if action.op == "AIR":
        return f"{action.id} AIR [{format_time(action.start)},{format_time(action.end)})"
    if action.op == "LAND":
        dest = action.destination.text() if action.destination else "?"
        return f"{action.id} LAND {','.join(action.supports)} -> {dest} [{format_time(action.start)},{format_time(action.end)})"
    if action.op == "RELEASE":
        return f"{action.id} RELEASE {action.target} @{format_time(action.start)}"
    return f"{action.id} {action.op}"


def _phase_actions(phase: Phase, actions: dict[str, Action]) -> str:
    if not phase.active_ids:
        return "none"
    return "; ".join(_action_summary(actions[i]) for i in phase.active_ids if i in actions)


def _state_lines(state: dict, indent: str = "  ") -> list[str]:
    lines: list[str] = []
    arms = state.get("arms", {})
    supports = state.get("supports", {})
    for part in ("arm.L", "arm.R"):
        if part in arms:
            lines.append(f"{indent}{part} = {format_value(arms[part])}")
    for part in ("support.L", "support.R"):
        if part in supports:
            lines.append(f"{indent}{part} = {format_value(supports[part])}")
    body = state.get("body", {})
    lines.append(f"{indent}body: airborne={body.get('airborne')} level={body.get('level')}")
    cog = body.get("center_of_gravity", {})
    if cog:
        lines.append(
            f"{indent}centre of gravity: height={cog.get('height')} horizontal={cog.get('horizontal')}"
        )
    support_set = state.get("support_set", [])
    lines.append(f"{indent}support set: {', '.join(support_set) if support_set else 'none (no contact)'}")
    paths = state.get("paths", {})
    if paths:
        lines.append(f"{indent}path constraints: " + ", ".join(f"{k}=UNSPECIFIED" for k in paths))
    facing = state.get("facing", {})
    lines.append(f"{indent}facing = {facing.get('direction') or 'UNKNOWN'}")
    unknown = state.get("unknown", [])
    choices = state.get("choices", [])
    if unknown:
        lines.append(f"{indent}UNKNOWN slots: {', '.join(unknown)}")
    if choices:
        lines.append(f"{indent}ANY slots: {', '.join(choices)}")
    return lines


def render_report(execution: Execution) -> str:
    analysis = execution.analysis
    actions = _action_by_id(execution)
    lines: list[str] = []
    lines.append("LabanASM symbolic execution")
    lines.append(f"source: {analysis.source_name}")
    lines.append(f"semantic profile: LAB-GUEST-2005+ICKL / LabanASM 0.1.1 subset")
    if execution.status == "ok":
        lines.append(f"status: OK ({execution.guarantee})")
    else:
        lines.append("status: INVALID")
    if execution.partial_state is not None:
        lines.append(
            f"error at: {format_time(execution.error_time) if execution.error_time is not None else '?'}"
            " (final_state is the last valid state; partial_state is available in JSON)"
        )
    lines.append(f"duration: {format_time(analysis.program_duration)} ticks")
    lines.append("")

    lines.append(f"Initial state @0")
    lines.extend(_state_lines(execution.initial_state))
    lines.append("")

    lines.append("Semantic state timeline")
    if not execution.timeline:
        lines.append("  (no timed interval)")
    for phase in execution.timeline:
        lines.append(f"[{format_time(phase.start)}, {format_time(phase.end)})")
        lines.append(f"  actions: {_phase_actions(phase, actions)}")
        lines.extend(_state_lines(phase.state))
        for transition in phase.transitions:
            if transition["kind"] == "MOVE":
                lines.append(
                    f"  transition: {transition['target']} {transition['from']} -> {transition['to']}"
                    f" (path={transition['path']})"
                )
            elif transition["kind"] == "HOLD":
                lines.append(f"  hold: {transition['target']} stays {transition['value']}")
            elif transition["kind"] == "AIR":
                lines.append("  transition: both supports released (airborne)")
            elif transition["kind"] == "LAND":
                lines.append(
                    f"  transition: {', '.join(transition['targets'])} establish {transition['to']}"
                    f" at t={transition['completes_at']}"
                )
        if phase.notes:
            for note in phase.notes:
                lines.append(f"  note: {note}")
        lines.append("")

    lines.append(f"Final state @{format_time(execution.final_time)}")
    lines.extend(_state_lines(execution.final_state))
    unspecified = execution.final_state.get("unspecified", {})
    child = unspecified.get("child_segments", {})
    if child:
        lines.append(f"  unconstrained child segments: {', '.join(child)} (UNSPECIFIED)")
    lines.append("  path: UNSPECIFIED for every move; no straight or curved trajectory is inferred")
    lines.append("  dynamics: UNSPECIFIED")
    lines.append("  contacts/relations: UNSPECIFIED")
    lines.append("")

    if execution.diagnostics:
        lines.append("Diagnostics")
        for diagnostic in execution.diagnostics:
            lines.append("  " + diagnostic.render(analysis.source_name).replace("\n", "\n  "))
    else:
        lines.append("Diagnostics: none")
    return "\n".join(lines) + "\n"
