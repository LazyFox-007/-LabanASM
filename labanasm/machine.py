"""Symbolic abstract machine for LabanASM 0.1.1.

No physics, no inverse kinematics and no interpolation are performed.  The
machine advances a symbolic state through half-open time intervals and checks
statements that depend on the evolving state: continuity, support contact,
airborne preconditions and the distinction between known / chosen / absent
information.

0.1.1 hardens three things:

* ``ANY`` is a finite choice domain.  An action is ``MUST`` valid when every
  choice satisfies it, ``MAY`` valid when at least one does, and
  ``INDETERMINATE`` when the domain cannot be enumerated (UNKNOWN).
* Each event is transactional.  Effects are checked before they become the
  last valid state; a failing event keeps a separate partial state.
* Action runtime states are separate from the immutable MotionIR.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from itertools import product
from typing import Iterable, Optional

from .diagnostics import Diagnostic, DiagnosticBag, Span
from .ir import (
    Action,
    Analysis,
    SymValue,
    ValueKind,
    diagnostics_to_dict,
    none_value,
)
from .semantics import (
    CHILD_SEGMENTS,
    FacingSpec,
    SUPPORT_PARTS,
    format_time,
)


class _Abort(Exception):
    """Internal control flow: a runtime error stops symbolic execution."""


class RuntimeStatus:
    SCHEDULED = "scheduled"
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class Validity:
    MUST = "MUST"
    MAY = "MAY"
    INDETERMINATE = "INDETERMINATE"


_VALIDITY_RANK = {
    Validity.MUST: 0,
    Validity.MAY: 1,
    Validity.INDETERMINATE: 2,
}


@dataclass
class ActionRuntime:
    status: str = RuntimeStatus.SCHEDULED
    validity: str = Validity.MUST
    failure_code: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "validity": self.validity,
            "failure_code": self.failure_code,
        }


@dataclass
class State:
    time: Fraction
    arms: dict[str, SymValue]
    supports: dict[str, SymValue]
    facing: FacingSpec

    def clone(self) -> "State":
        return State(self.time, dict(self.arms), dict(self.supports), self.facing)

    def concrete_support_count(self) -> int:
        return sum(1 for v in self.supports.values() if v.is_support)

    def airborne(self) -> Optional[bool]:
        vals = list(self.supports.values())
        if any(v.is_support for v in vals):
            return False
        if all(v.kind == ValueKind.NONE for v in vals):
            return True
        return None

    def body_level(self, active: Iterable[Action] = ()) -> str:
        active = list(active)
        vals = list(self.supports.values())
        if all(v.kind == ValueKind.NONE for v in vals):
            return "UNSPECIFIED"
        if any(v.kind == ValueKind.UNKNOWN for v in vals):
            return "UNKNOWN"
        if any(v.kind == ValueKind.ANY for v in vals):
            return "ANY"
        support_moves = [
            a
            for a in active
            if a.op == "MOVE" and a.target in SUPPORT_PARTS and a.destination is not None
        ]
        levels = {v.level for v in vals if v.is_support}
        if support_moves:
            targets = {a.destination.level for a in support_moves if a.destination}
            if len(levels) > 1 or targets != levels:
                return "TRANSITION"
            return next(iter(targets))
        if len(levels) > 1:
            return "CONFLICT"
        return next(iter(levels)) if levels else "UNSPECIFIED"


@dataclass
class Phase:
    start: Fraction
    end: Fraction
    active_ids: tuple[str, ...]
    state: dict
    transitions: tuple[dict, ...]
    notes: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return {
            "start": format_time(self.start),
            "end": format_time(self.end),
            "active": list(self.active_ids),
            "transitions": list(self.transitions),
            "state": self.state,
            "notes": list(self.notes),
        }


@dataclass
class Execution:
    analysis: Analysis
    status: str
    guarantee: str
    initial_state: dict
    final_state: dict
    final_time: Fraction
    timeline: list[Phase]
    events: list[dict]
    diagnostics: list[Diagnostic]
    action_states: dict[str, dict] = field(default_factory=dict)
    partial_state: Optional[dict] = None
    error_time: Optional[Fraction] = None
    static_blocked: bool = False

    @property
    def errors(self) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "error"]

    @property
    def warnings(self) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity != "error"]


def initial_state_from_analysis(analysis: Analysis) -> State:
    return State(
        time=Fraction(0),
        arms={part: analysis.initial_values[part] for part in ("arm.L", "arm.R")},
        supports={part: analysis.initial_values[part] for part in SUPPORT_PARTS},
        facing=analysis.initial_facing,
    )


def state_to_dict(state: State, active: Iterable[Action] = (), notes: Iterable[str] = ()) -> dict:
    active = list(active)
    unspecified_paths = {
        a.target: "UNSPECIFIED"
        for a in active
        if a.op == "MOVE" and a.target is not None and a.path == "UNSPECIFIED"
    }
    # Subdivision below the controlled limb is never inferred from a proximal
    # arm movement.  These slots stay visible as UNSPECIFIED at every instant.
    child_segments = {
        segment: "UNSPECIFIED"
        for part in ("arm.L", "arm.R")
        for segment in CHILD_SEGMENTS[part]
    }
    unknown = [
        part
        for part, value in {**state.arms, **state.supports}.items()
        if value.kind == ValueKind.UNKNOWN
    ]
    choices = [
        part
        for part, value in {**state.arms, **state.supports}.items()
        if value.kind == ValueKind.ANY
    ]
    body_level = state.body_level(active)
    return {
        "time": format_time(state.time),
        "facing": state.facing.to_dict(),
        "arms": {
            part: value.to_dict(resolve_facing=state.facing)
            for part, value in state.arms.items()
        },
        "supports": {part: value.to_dict() for part, value in state.supports.items()},
        "support_set": [part for part, value in state.supports.items() if value.is_support],
        "body": {
            "airborne": state.airborne(),
            "level": body_level,
            # Body level and centre-of-gravity height are separate concepts.
            # This slice derives body level from support level only; it does
            # not claim to know the centre of gravity.
            "center_of_gravity": {
                "height": "UNSPECIFIED",
                "horizontal": "UNSPECIFIED",
                "basis": "NOT_DERIVED",
            },
            "weight_distribution": "UNSPECIFIED",
        },
        "contacts": {"status": "UNSPECIFIED", "items": []},
        "relations": {"status": "UNSPECIFIED", "items": []},
        "dynamics": {"status": "UNSPECIFIED"},
        "paths": dict(unspecified_paths),
        "unknown": unknown,
        "choices": choices,
        "unspecified": {
            "paths": unspecified_paths,
            "dynamics": "UNSPECIFIED" if active else "UNSPECIFIED",
            "contacts": "UNSPECIFIED",
            "relations": "UNSPECIFIED",
            "child_segments": child_segments,
        },
        "notes": list(notes),
    }


class _Machine:
    def __init__(self, analysis: Analysis):
        self.analysis = analysis
        self.state = initial_state_from_analysis(analysis)
        self.bag = DiagnosticBag()
        self.timeline: list[Phase] = []
        self.events: list[dict] = []
        self.scheduled_ends: dict[Fraction, list[Action]] = {}
        self.runtime: dict[str, ActionRuntime] = {
            action.id: ActionRuntime() for action in analysis.actions
        }
        self.error_span: Optional[Span] = None
        self.error_time: Optional[Fraction] = None
        self.stopped_at: Optional[Fraction] = None
        self.partial_state: Optional[State] = None
        self.notes: dict[int, list[str]] = {}
        self.current_event_touched: set[str] = set()

    # -- runtime helpers ------------------------------------------------
    def rt(self, action: Action) -> ActionRuntime:
        return self.runtime[action.id]

    def _warn(self, code: str, message: str, span: Span, **kwargs) -> None:
        self.bag.warning(code, message, span, **kwargs)

    def _set_validity(self, action: Action, level: str, reason: str) -> None:
        runtime = self.rt(action)
        if _VALIDITY_RANK[level] > _VALIDITY_RANK[runtime.validity]:
            runtime.validity = level
            code = "W_MAY_VALID" if level == Validity.MAY else "W_INDETERMINATE"
            self._warn(code, f"{action.id} is {level}-valid: {reason}", action.span)

    def _fail(self, action: Action, code: str, message: str, **kwargs) -> None:
        runtime = self.rt(action)
        runtime.status = RuntimeStatus.FAILED
        runtime.failure_code = code
        self.bag.error(code, message, action.span, **kwargs)
        self.error_span = action.span
        self.error_time = action.start
        self.stopped_at = action.start
        raise _Abort()

    def _add_note(self, action: Action, note: str) -> None:
        self.notes.setdefault(id(action), []).append(note)

    def _log(self, time: Fraction, kind: str, action: Optional[Action] = None, **extra) -> None:
        item = {"time": format_time(time), "kind": kind}
        if action is not None:
            runtime = self.rt(action)
            item.update(
                {
                    "action": action.id,
                    "op": action.op,
                    "target": action.target,
                    "runtime_status": runtime.status,
                    "validity": runtime.validity,
                }
            )
        item.update(extra)
        self.events.append(item)

    # -- support domains -------------------------------------------------
    @staticmethod
    def _support_choices(value: SymValue) -> Optional[list[Optional[str]]]:
        """Return the finite concrete domain of a support slot.

        ``None`` means the domain cannot be enumerated (UNKNOWN).
        """

        if value.kind == ValueKind.NONE:
            return [None]
        if value.is_support:
            return [value.level]
        if value.kind == ValueKind.ANY:
            # Contact low/mid/high, or no contact.
            return ["low", "mid", "high", None]
        return None

    def _support_combinations(self) -> Optional[list[tuple[Optional[str], ...]]]:
        domains: list[list[Optional[str]]] = []
        for support in SUPPORT_PARTS:
            choices = self._support_choices(self.state.supports[support])
            if choices is None:
                return None
            domains.append(choices)
        return list(product(*domains))

    # -- preconditions ----------------------------------------------------
    def _start_action(self, action: Action) -> None:
        self.current_event_touched.add(action.id)
        if action.op == "MOVE":
            self._check_move(action)
        elif action.op == "HOLD":
            self._check_hold(action)
        elif action.op == "AIR":
            self._check_air(action)
        elif action.op == "LAND":
            self._check_land(action)
        elif action.op == "RELEASE":
            self._check_release(action)
        else:
            self._fail(action, "E_INTERNAL_OP", f"internal error: unknown operation {action.op}")

        runtime = self.rt(action)
        runtime.status = RuntimeStatus.ACTIVE
        self._log(action.start, "start", action)

        # Immediate effects.
        if action.op == "AIR":
            for support in SUPPORT_PARTS:
                self.state.supports[support] = none_value("action")
        elif action.op == "RELEASE":
            assert action.target is not None
            self.state.supports[action.target] = none_value("action")
            runtime.status = RuntimeStatus.COMPLETED
            self._log(action.start, "effect", action, effect="support released")

        if action.op in ("MOVE", "HOLD", "AIR", "LAND"):
            if action.end > action.start:
                self.scheduled_ends.setdefault(action.end, []).append(action)
        else:
            runtime.status = RuntimeStatus.COMPLETED

    def _check_move(self, action: Action) -> None:
        assert action.target is not None and action.destination is not None
        target = action.target
        current = self.state.arms.get(target) or self.state.supports.get(target)
        if current is None:
            self._fail(action, "E_UNKNOWN_TARGET", f"internal error: no state slot for {target}")

        if action.supports:
            if current.kind == ValueKind.NONE:
                self._fail(
                    action,
                    "E_MOVE_NO_SUPPORT",
                    f"cannot move {target}: it is explicitly NONE (not weight-bearing)",
                    help="land or re-establish the support before changing its level",
                )
            if current.kind == ValueKind.UNKNOWN:
                self._fail(
                    action,
                    "E_SUPPORT_UNKNOWN",
                    f"cannot move {target}: its support state is UNKNOWN",
                    help="establish support explicitly in init: or with land",
                )
            if current.kind == ValueKind.ANY:
                self._set_validity(
                    action,
                    Validity.MAY,
                    f"{target} is ANY and only some choices are weight-bearing",
                )
            elif action.from_value is not None and action.from_value.text() != current.text():
                self._fail(
                    action,
                    "E_DISCONTINUITY",
                    f"{target} is {current.text()} at {format_time(action.start)}, but the move declares from {action.from_value.text()}",
                    help="make the previous interval end at the declared value, or correct/remove the from clause",
                )
            return

        # Limb move: every concrete limb choice has a position, so a move from
        # ANY is MUST-valid unless a 'from' value restricts the choice.
        if current.kind == ValueKind.ANY:
            if action.from_value is not None:
                self._set_validity(
                    action,
                    Validity.MAY,
                    f"{target} is ANY; only the choice matching {action.from_value.text()} satisfies the from clause",
                )
                self._warn(
                    "W_FROM_ANY",
                    f"{target} is ANY; the declared from-value {action.from_value.text()} is accepted existentially",
                    action.span,
                    notes=["ANY permits the performer to choose a starting value; the end state is still constrained by the destination"],
                )
            else:
                self._add_note(action, "start value is ANY (performer choice)")
        elif current.kind == ValueKind.UNKNOWN:
            self._set_validity(
                action,
                Validity.INDETERMINATE,
                f"{target} is UNKNOWN; continuity cannot be verified",
            )
            if action.from_value is not None:
                self._warn(
                    "W_FROM_UNKNOWN",
                    f"{target} is UNKNOWN; cannot verify declared from-value {action.from_value.text()}",
                    action.span,
                    notes=["the transition is accepted, but continuity is unverified"],
                )
            else:
                self._warn(
                    "W_TRANSITION_FROM_UNKNOWN",
                    f"{target} starts from UNKNOWN; continuity into this move is unverified",
                    action.span,
                )
        elif current.kind == ValueKind.NONE:
            self._fail(action, "E_MOVE_NO_VALUE", f"{target} has no position (NONE)")
        else:
            if action.from_value is not None and action.from_value.text() != current.text():
                self._fail(
                    action,
                    "E_DISCONTINUITY",
                    f"{target} is {current.text()} at {format_time(action.start)}, but the move declares from {action.from_value.text()}",
                    help="this is the 'initial state not continuous with the previous state' error; correct the from clause or the preceding action",
                )
            if action.destination.text() == current.text():
                self._add_note(action, f"no-op: {target} already has destination {action.destination.text()}")

    def _check_hold(self, action: Action) -> None:
        assert action.target is not None
        target = action.target
        current = self.state.arms.get(target) or self.state.supports.get(target)
        if current is None:
            self._fail(action, "E_UNKNOWN_TARGET", f"internal error: no state slot for {target}")
        if current.kind == ValueKind.NONE:
            self._fail(
                action,
                "E_HOLD_NONE",
                f"cannot HOLD {target}: the slot is explicitly NONE",
                help="HOLD continues an existing value; NONE means the value is absent",
            )
        if current.kind == ValueKind.UNKNOWN:
            self._fail(
                action,
                "E_HOLD_UNKNOWN",
                f"cannot HOLD {target}: its value is UNKNOWN",
                help="assign a known value before holding it; silence or HOLD cannot manufacture knowledge",
            )
        if current.kind == ValueKind.ANY:
            self._warn(
                "W_HOLD_ANY",
                f"HOLD {target} retains ANY (a performer choice), not a concrete value",
                action.span,
            )
            if target in SUPPORT_PARTS:
                # The support ANY domain includes NONE; a concrete NONE cannot
                # be held, so only some choices satisfy HOLD.
                self._set_validity(
                    action,
                    Validity.MAY,
                    f"{target} is ANY and the ANY domain includes NONE, which cannot be held",
                )

    def _check_air(self, action: Action) -> None:
        combos = self._support_combinations()
        if combos is None:
            self._fail(
                action,
                "E_SUPPORT_UNKNOWN",
                "cannot prove that the body is supported before air: a support is UNKNOWN",
                help="UNKNOWN is not treated as NONE; establish the support state explicitly",
            )
        valid = [combo for combo in combos if any(level is not None for level in combo)]
        if not valid:
            self._fail(
                action,
                "E_ALREADY_AIRBORNE",
                "air starts while both supports are already NONE for every allowed choice",
                help="the body is already airborne; land before another air interval",
            )
        if len(valid) < len(combos):
            self._set_validity(
                action,
                Validity.MAY,
                "some support choices are already NONE, so air is executable only for the choices that are supported",
            )

    def _check_land(self, action: Action) -> None:
        combos = self._support_combinations()
        if combos is None:
            self._fail(
                action,
                "E_SUPPORT_UNKNOWN",
                "cannot prove the body is airborne before land: a support is UNKNOWN",
                help="establish NONE or air before landing",
            )
        valid = [combo for combo in combos if all(level is None for level in combo)]
        if not valid:
            self._fail(
                action,
                "E_LAND_WHILE_SUPPORTED",
                "land starts while at least one support is already weight-bearing for every allowed choice",
                help="land is only valid from an explicit airborne state",
            )
        if len(valid) < len(combos):
            self._set_validity(
                action,
                Validity.MAY,
                "some support choices are not airborne, so land is executable only for the airborne choices",
            )

    def _check_release(self, action: Action) -> None:
        assert action.target is not None
        target = action.target
        current = self.state.supports[target]
        other = next((p for p in SUPPORT_PARTS if p != target), None)

        if current.kind == ValueKind.NONE:
            self._fail(
                action,
                "E_RELEASE_NO_SUPPORT",
                f"cannot release {target}: it is already NONE",
            )
        if current.kind == ValueKind.UNKNOWN:
            self._fail(
                action,
                "E_SUPPORT_UNKNOWN",
                f"cannot release {target}: its support state is UNKNOWN",
            )

        other_value = self.state.supports[other] if other else None

        if current.kind == ValueKind.ANY:
            if other_value is None or other_value.kind == ValueKind.NONE:
                self._fail(
                    action,
                    "E_RELEASE_LAST_SUPPORT",
                    f"releasing {target} would remove the last proven support",
                    help="use 'air <duration>' for a jump, so the body-wide airborne interval is explicit",
                )
            self._set_validity(
                action,
                Validity.MAY,
                f"{target} is ANY; only the contact choices can be released",
            )
        if other_value is not None:
            if other_value.kind == ValueKind.NONE:
                self._fail(
                    action,
                    "E_RELEASE_LAST_SUPPORT",
                    f"releasing {target} would remove the last proven support",
                    help="use 'air <duration>' for a jump, so the body-wide airborne interval is explicit",
                )
            if other_value.kind == ValueKind.ANY:
                self._set_validity(
                    action,
                    Validity.MAY,
                    f"the other support is ANY; it may be NONE after the release",
                )
                self._warn(
                    "W_RELEASE_INDETERMINATE",
                    f"released {target} while {other} is {other_value.text()}; remaining support is indeterminate",
                    action.span,
                )
            elif other_value.kind == ValueKind.UNKNOWN:
                self._set_validity(
                    action,
                    Validity.INDETERMINATE,
                    f"the other support {other} is UNKNOWN; whether support remains cannot be proven",
                )
                self._warn(
                    "W_RELEASE_INDETERMINATE",
                    f"released {target} while {other} is UNKNOWN; remaining support is indeterminate",
                    action.span,
                )

    # -- time advance -----------------------------------------------------
    def _apply_ends(self, time: Fraction) -> list[Action]:
        ending = sorted(self.scheduled_ends.get(time, []), key=lambda a: a.id)
        for action in ending:
            runtime = self.rt(action)
            if runtime.status != RuntimeStatus.ACTIVE:
                continue
            self.current_event_touched.add(action.id)
            if action.op == "MOVE":
                assert action.target is not None and action.destination is not None
                if action.target in self.state.arms:
                    self.state.arms[action.target] = action.destination.with_origin("action")
                else:
                    self.state.supports[action.target] = action.destination.with_origin("action")
                runtime.status = RuntimeStatus.COMPLETED
                self._log(time, "end", action, effect=f"{action.target} = {action.destination.text()}")
            elif action.op == "LAND":
                assert action.destination is not None
                for support in action.supports:
                    self.state.supports[support] = action.destination.with_origin("action")
                runtime.status = RuntimeStatus.COMPLETED
                self._log(time, "end", action, effect="support established: " + ", ".join(action.supports))
            elif action.op == "HOLD":
                runtime.status = RuntimeStatus.COMPLETED
                self._log(time, "end", action, effect="held value unchanged")
            elif action.op == "AIR":
                runtime.status = RuntimeStatus.COMPLETED
                self._log(time, "end", action, effect="air interval ends; support still NONE")
        return ending

    def _check_support_level_invariant(self, time: Fraction, action: Optional[Action] = None) -> None:
        # A support that is mid-transition is judged by its destination: two
        # supports may temporarily disagree while both are converging on the
        # same level.  A stationary support at a different level is unsupported.
        active = self._active(time)
        effective: dict[str, str] = {}
        for support, value in self.state.supports.items():
            if value.is_support:
                effective[support] = value.level
        for move in active:
            if move.op == "MOVE" and move.target in SUPPORT_PARTS and move.destination is not None:
                effective[move.target] = move.destination.level
        levels = set(effective.values())
        if len(levels) > 1:
            span = action.span if action is not None else Span(1, 1, 1, 1)
            self.bag.error(
                "E_UNSUPPORTED_ASYMMETRIC_SUPPORT",
                f"asymmetric support levels are not supported in this slice: {self._support_levels_text()}"
                + (f"; effective targets are {effective}" if effective else ""),
                span,
                help="weight-bearing supports must share a level in this slice; this is a limitation, not a general Laban rule",
            )
            self.error_span = span
            self.error_time = time
            self.stopped_at = time
            raise _Abort()

    def _support_levels_text(self) -> str:
        return ", ".join(f"{part}={value.text()}" for part, value in self.state.supports.items())

    def _active(self, time: Fraction) -> list[Action]:
        return [
            action
            for action in self.analysis.actions
            if self.rt(action).status == RuntimeStatus.ACTIVE and action.start <= time < action.end
        ]

    def _transitions(self, active: list[Action]) -> tuple[dict, ...]:
        out: list[dict] = []
        for action in active:
            if action.op == "MOVE" and action.target and action.destination:
                current = self.state.arms.get(action.target) or self.state.supports.get(action.target)
                out.append(
                    {
                        "action": action.id,
                        "kind": "MOVE",
                        "target": action.target,
                        "from": current.text() if current else "?",
                        "to": action.destination.text(),
                        "path": action.path or "NOT_APPLICABLE",
                        "validity": self.rt(action).validity,
                    }
                )
            elif action.op == "HOLD" and action.target:
                current = self.state.arms.get(action.target) or self.state.supports.get(action.target)
                out.append(
                    {
                        "action": action.id,
                        "kind": "HOLD",
                        "target": action.target,
                        "value": current.text() if current else "?",
                        "validity": self.rt(action).validity,
                    }
                )
            elif action.op == "AIR":
                out.append(
                    {
                        "action": action.id,
                        "kind": "AIR",
                        "supports": "NONE",
                        "body": "airborne",
                        "validity": self.rt(action).validity,
                    }
                )
            elif action.op == "LAND":
                out.append(
                    {
                        "action": action.id,
                        "kind": "LAND",
                        "targets": list(action.supports),
                        "to": action.destination.text() if action.destination else "?",
                        "completes_at": format_time(action.end),
                        "validity": self.rt(action).validity,
                    }
                )
        return tuple(out)

    # -- main loop --------------------------------------------------------
    def run(self) -> Execution:
        initial = state_to_dict(self.state)
        if self.analysis.errors:
            return Execution(
                analysis=self.analysis,
                status="invalid",
                guarantee="INVALID",
                initial_state=initial,
                final_state=initial,
                final_time=Fraction(0),
                timeline=[],
                events=[],
                diagnostics=self.analysis.diagnostics,
                action_states={a.id: ActionRuntime().to_dict() for a in self.analysis.actions},
                static_blocked=True,
            )

        starts: dict[Fraction, list[Action]] = {}
        for action in self.analysis.actions:
            starts.setdefault(action.start, []).append(action)
        times = {Fraction(0), self.analysis.program_duration}
        times.update(starts)
        times.update(a.end for a in self.analysis.actions)
        ordered_times = sorted(times)

        self._log(Fraction(0), "init")
        for idx, time in enumerate(ordered_times):
            self.state.time = time
            pre_event = self.state.clone()
            self.current_event_touched = set()
            try:
                ending = self._apply_ends(time)
                for action in starts.get(time, []):
                    self._start_action(action)
                if ending:
                    self._check_support_level_invariant(time, ending[-1])
            except _Abort:
                partial = self.state.clone()
                # Effects from this event are not committed.  Mark all
                # non-failing actions touched by the event as rolled back.
                for action_id in self.current_event_touched:
                    runtime = self.runtime[action_id]
                    if runtime.status in (RuntimeStatus.ACTIVE, RuntimeStatus.COMPLETED):
                        runtime.status = RuntimeStatus.ROLLED_BACK
                self.partial_state = partial
                self.state = pre_event
                self.error_time = time
                self.stopped_at = time
                break

            if idx + 1 < len(ordered_times):
                next_time = ordered_times[idx + 1]
                if next_time > time:
                    active = self._active(time)
                    self.timeline.append(
                        Phase(
                            start=time,
                            end=next_time,
                            active_ids=tuple(a.id for a in active),
                            state=state_to_dict(self.state, active),
                            transitions=self._transitions(active),
                            notes=tuple(
                                note
                                for action in active
                                for note in self.notes.get(id(action), [])
                            ),
                        )
                    )

        final_state = state_to_dict(self.state)
        if self.partial_state is None:
            airborne = self.state.airborne()
            if airborne is True:
                self._warn(
                    "W_ENDS_AIRBORNE",
                    "program ends while the body is airborne (both supports NONE)",
                    self.analysis.actions[-1].span if self.analysis.actions else Span(1, 1, 1, 1),
                    notes=["this is a warning, not a physics error; the final airborne state is reported explicitly"],
                )
            unknown = [
                part
                for part, value in {**self.state.arms, **self.state.supports}.items()
                if value.kind == ValueKind.UNKNOWN
            ]
            if unknown:
                self._warn(
                    "W_ENDS_UNKNOWN",
                    "program ends with UNKNOWN body slots: " + ", ".join(unknown),
                    self.analysis.actions[-1].span if self.analysis.actions else Span(1, 1, 1, 1),
                )

        combined = list(self.analysis.diagnostics) + list(self.bag.items)
        combined.sort(key=lambda d: (d.span.line, d.span.column))
        has_errors = any(d.severity == "error" for d in combined)
        guarantee = self._guarantee(final_state, has_errors)
        return Execution(
            analysis=self.analysis,
            status="invalid" if has_errors else "ok",
            guarantee=guarantee,
            initial_state=initial,
            final_state=final_state,
            final_time=self.state.time,
            timeline=self.timeline,
            events=self.events,
            diagnostics=combined,
            action_states={aid: rt.to_dict() for aid, rt in self.runtime.items()},
            partial_state=state_to_dict(self.partial_state) if self.partial_state is not None else None,
            error_time=self.error_time,
            static_blocked=False,
        )

    def _guarantee(self, final_state: dict, has_errors: bool) -> str:
        if has_errors:
            return "INVALID"
        if any(rt.validity == Validity.INDETERMINATE for rt in self.runtime.values()):
            return "INDETERMINATE"
        if final_state.get("unknown"):
            return "INDETERMINATE"
        if any(rt.validity == Validity.MAY for rt in self.runtime.values()):
            return "MAY_VALID"
        if final_state.get("choices"):
            return "MAY_VALID"
        return "MUST_VALID"


def execute(analysis: Analysis) -> Execution:
    return _Machine(analysis).run()


def execution_to_dict(execution: Execution) -> dict:
    return {
        "status": execution.status,
        "guarantee": execution.guarantee,
        "static_blocked": execution.static_blocked,
        "program_duration": format_time(execution.analysis.program_duration),
        "final_time": format_time(execution.final_time),
        "error_time": format_time(execution.error_time) if execution.error_time is not None else None,
        "initial_state": execution.initial_state,
        "timeline": [phase.to_dict() for phase in execution.timeline],
        "final_state": execution.final_state,
        "partial_state": execution.partial_state,
        "action_states": execution.action_states,
        "events": execution.events,
        "diagnostics": diagnostics_to_dict(execution.diagnostics),
    }
