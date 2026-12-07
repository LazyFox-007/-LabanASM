"""Type, time and state-shape checking; AST -> MotionIR lowering.

This module performs all checks that do not require simulating the program:
target/value domains, temporal ordering, interval conflicts and the explicit
facing precondition.  Preconditions that depend on the evolving symbolic state
are checked by :mod:`labanasm.machine`.
"""

from __future__ import annotations

import hashlib
from dataclasses import replace
from fractions import Fraction
from typing import Optional

from . import ast
from .diagnostics import DiagnosticBag, Related, Span
from .ir import (
    Action,
    Analysis,
    InitAssignment,
    Precondition,
    SymValue,
    any_value,
    none_value,
    support_value,
    unknown_value,
    limb_value,
)
from .parser import parse_text
from .semantics import (
    CHILD_SEGMENTS,
    LIMB_PARTS,
    MOVABLE_PARTS,
    SUPPORT_PARTS,
    FacingSpec,
    TargetError,
    TargetKind,
    UNKNOWN_FACING,
    ValueErrorLaban,
    facing_value,
    format_time,
    limb_value as parse_limb_spec,
    parse_target,
    support_value as parse_support_spec,
)

_SPECIALS = {"HOLD", "NONE", "ANY", "UNKNOWN", "UNSPECIFIED"}


class _Lowerer:
    def __init__(self, program: ast.Program, source_text: str, parse_bag: DiagnosticBag):
        self.program = program
        self.source_text = source_text
        self.bag = parse_bag
        self.actions: list[Action] = []
        self.action_counter = 0
        self.facing = UNKNOWN_FACING
        self.initial_values: dict[str, SymValue] = {
            **{part: unknown_value("default-init") for part in LIMB_PARTS},
            **{part: unknown_value("default-init") for part in SUPPORT_PARTS},
        }
        self.init_assignments: list[InitAssignment] = []
        self.explicit_initial_targets: set[str] = set()

    # -- diagnostics helpers ---------------------------------------------
    def error(self, code: str, message: str, span: Span, **kwargs) -> None:
        self.bag.error(code, message, span, **kwargs)

    def warning(self, code: str, message: str, span: Span, **kwargs) -> None:
        self.bag.warning(code, message, span, **kwargs)

    # -- entry ------------------------------------------------------------
    def run(self) -> Analysis:
        self._build_init()
        self._build_actions()
        self._check_part_overlaps()
        self._check_support_conflicts()
        self._check_facing_requirements()
        self._warn_initial_unknowns()

        duration = max((a.end for a in self.actions), default=Fraction(0))
        return Analysis(
            source_name=self.program.source_name,
            source_sha256=hashlib.sha256(self.source_text.encode("utf-8")).hexdigest(),
            source_line_count=len(self.source_text.splitlines()),
            initial_facing=self.facing,
            initial_values=self.initial_values,
            init_assignments=self.init_assignments,
            actions=self.actions,
            diagnostics=self.bag.sorted_items(),
            program_duration=duration,
            explicit_initial_targets=self.explicit_initial_targets,
        )

    # -- init -------------------------------------------------------------
    def _build_init(self) -> None:
        if not self.program.init:
            return

        raw_assignments: list[tuple[ast.SetStmt, TargetKind, str, object]] = []
        seen: dict[str, ast.SetStmt] = {}
        facing_record: Optional[tuple[ast.SetStmt, FacingSpec]] = None

        for stmt in self.program.init.statements:
            if isinstance(stmt, ast.UnsupportedStmt):
                self._unsupported(stmt)
                continue
            if not isinstance(stmt, ast.SetStmt):
                self.error(
                    "E_ACTION_IN_INIT",
                    "init: may only contain set assignments; timed actions belong under @<time>:",
                    stmt.span,
                    help="use 'set <target>, <value>' in init:, and 'move/hold/air/land/release' in a timed block",
                )
                continue
            try:
                target = parse_target(stmt.target.raw)
            except TargetError as exc:
                self.error(exc.code, exc.message, stmt.target.span, feature=exc.feature)
                continue
            if target.kind == TargetKind.FACING:
                if facing_record is not None:
                    self.error(
                        "E_DUPLICATE_FACING",
                        "facing is assigned more than once in init:",
                        stmt.target.span,
                        related=[Related(facing_record[0].span, "first facing assignment is here")],
                    )
                    continue
                try:
                    spec = facing_value(stmt.value.parsed())
                except ValueErrorLaban as exc:
                    self.error(exc.code, exc.message, stmt.value.span, help=exc.help)
                    continue
                facing_record = (stmt, spec)
                continue

            if target.raw in seen:
                self.error(
                    "E_DUPLICATE_INIT_ASSIGNMENT",
                    f"{target.raw} is assigned more than once in init:",
                    stmt.value.span,
                    related=[Related(seen[target.raw].span, "first assignment is here")],
                    help="an initial state is a single value per slot; use a timed move for a transition",
                )
                continue
            seen[target.raw] = stmt
            raw_assignments.append((stmt, target.kind, target.raw, stmt.value.parsed()))

        if facing_record is not None:
            self.facing = facing_record[1]

        for stmt, kind, target_raw, parsed in raw_assignments:
            value = self._init_value(stmt, kind, target_raw, parsed)
            if value is None:
                continue
            self.initial_values[target_raw] = value
            self.explicit_initial_targets.add(target_raw)
            self.init_assignments.append(
                InitAssignment(
                    target=target_raw,
                    target_kind=kind.value,
                    value=value,
                    span=stmt.span,
                )
            )

        # A support level is a body-level claim; two weight-bearing supports at
        # different levels would make the centre-of-gravity state contradictory
        # in this slice.  Asymmetric support is listed as unsupported, not
        # guessed.
        left = self.initial_values.get("support.L")
        right = self.initial_values.get("support.R")
        if (
            left is not None
            and right is not None
            and left.is_support
            and right.is_support
            and left.level != right.level
        ):
            self.error(
                "E_UNSUPPORTED_ASYMMETRIC_SUPPORT",
                f"initial supports disagree on body level: support.L={left.text()}, support.R={right.text()}",
                self.program.init.span if self.program.init else Span(1, 1, 1, 1),
                help="this slice requires weight-bearing supports to share a level; asymmetric support is a current limitation, not a general Laban rule",
            )

        # A concrete horizontal initial limb pose needs a front.  P.low/P.high
        # are vertical and do not require one.
        if not self.facing.is_concrete:
            for target, value in self.initial_values.items():
                if value.is_limb and value.direction and value.direction != "P":
                    self.error(
                        "E_FACING_UNKNOWN",
                        f"initial {target}={value.text()} is horizontal but no facing is established",
                        self._init_span_for(target),
                        help="add 'set facing, F' (or another horizontal facing) to init:",
                    )

    def _init_value(self, stmt: ast.SetStmt, kind: TargetKind, target_raw: str, parsed) -> Optional[SymValue]:
        name = parsed.name
        if name in _SPECIALS and parsed.qualifier is None:
            if name == "ANY":
                return any_value()
            if name == "UNKNOWN":
                return unknown_value()
            if name == "NONE":
                if kind == TargetKind.SUPPORT:
                    return none_value()
                self.error(
                    "E_VALUE_NONE_NOT_ALLOWED",
                    "NONE means explicit absence and is only defined for support slots",
                    stmt.value.span,
                    help="a limb always has some position; use a direction.level, ANY or UNKNOWN",
                )
                return None
            if name == "HOLD":
                self.error(
                    "E_HOLD_IN_INIT",
                    "HOLD continues a previous value; there is no previous value in init:",
                    stmt.value.span,
                    help="assign a concrete value, ANY or UNKNOWN in init:",
                )
                return None
            if name == "UNSPECIFIED":
                self.error(
                    "E_VALUE_UNSPECIFIED_IS_DERIVED",
                    "UNSPECIFIED is a constraint status, not an assignable position value",
                    stmt.value.span,
                    notes=["path, dynamics and child-segment coordination are UNSPECIFIED when the score does not constrain them"],
                )
                return None

        try:
            if kind == TargetKind.LIMB:
                spec = parse_limb_spec(parsed)
                return limb_value(spec)
            if kind == TargetKind.SUPPORT:
                spec = parse_support_spec(parsed)
                return support_value(spec)
        except ValueErrorLaban as exc:
            self.error(exc.code, exc.message, stmt.value.span, help=exc.help)
            return None
        self.error("E_TARGET_KIND", f"unsupported target kind for {target_raw}", stmt.target.span)
        return None

    def _init_span_for(self, target: str) -> Span:
        for assignment in self.init_assignments:
            if assignment.target == target:
                return assignment.span
        return self.program.init.span if self.program.init else Span(1, 1, 1, 1)

    # -- timed actions ----------------------------------------------------
    def _build_actions(self) -> None:
        for block in self.program.blocks:
            for stmt in block.statements:
                if isinstance(stmt, ast.UnsupportedStmt):
                    self._unsupported(stmt)
                    continue
                if isinstance(stmt, ast.SetStmt):
                    if stmt.target.raw == "facing":
                        self.error(
                            "E_UNSUPPORTED_FACING_CHANGE",
                            "changing facing is a turn and is not implemented in this slice",
                            stmt.span,
                            feature="body rotation / facing change",
                            help="facing may only be established in init:",
                        )
                    else:
                        self.error(
                            "E_SET_OUTSIDE_INIT",
                            "set is only allowed in init:; use move/hold/air/land/release at a time label",
                            stmt.span,
                            help="instantaneous redefinition would violate state continuity",
                        )
                    continue
                action = self._lower_action(block, stmt)
                if action is not None:
                    self.action_counter += 1
                    action = replace(action, id=f"a{self.action_counter:02d}")
                    self.actions.append(action)

    def _lower_action(self, block: ast.TimeBlock, stmt: ast.Statement) -> Optional[Action]:
        start = block.time
        if isinstance(stmt, ast.MoveStmt):
            target = self._target(stmt.target)
            if target is None:
                return None
            if target.kind == TargetKind.FACING:
                self.error(
                    "E_ACTION_TARGET_FACING",
                    "facing is not a movable body part; turning is not implemented",
                    stmt.target.span,
                    feature="body rotation / facing change",
                )
                return None
            destination = self._destination(target.kind, stmt.destination)
            from_value = self._from_value(target.kind, stmt.from_value) if stmt.from_value else None
            if destination is None:
                return None
            end = start + stmt.duration
            pre: list[Precondition] = []
            if target.kind == TargetKind.LIMB:
                pre.append(Precondition("VALUE_PRESENT", f"{target.raw} has a known or freely chosen value"))
            else:
                pre.append(Precondition("SUPPORT_CONTACT", f"{target.raw} is weight-bearing"))
            if from_value is not None:
                pre.append(Precondition("FROM_MATCH", f"current {target.raw} equals declared from-value"))
            return Action(
                id="pending",
                op="MOVE",
                target=target.raw,
                supports=(target.raw,) if target.kind == TargetKind.SUPPORT else (),
                start=start,
                end=end,
                duration=stmt.duration,
                span=stmt.span,
                raw=self._line_text(stmt.span),
                destination=destination,
                from_value=from_value,
                preconditions=tuple(pre),
                path="UNSPECIFIED" if target.kind == TargetKind.LIMB else None,
                dynamics="UNSPECIFIED",
                child_segments=CHILD_SEGMENTS.get(target.raw, ()),
            )

        if isinstance(stmt, ast.HoldStmt):
            target = self._target(stmt.target)
            if target is None:
                return None
            if target.kind == TargetKind.FACING:
                self.error(
                    "E_ACTION_TARGET_FACING",
                    "facing is not a body part and cannot be held with hold",
                    stmt.target.span,
                    feature="body rotation / facing change",
                )
                return None
            if target.kind == TargetKind.SUPPORT:
                pre = [Precondition("HOLD_VALUE_KNOWN", f"{target.raw} has a known support value")]
            else:
                pre = [Precondition("HOLD_VALUE_KNOWN", f"{target.raw} has a known limb value")]
            return Action(
                id="pending",
                op="HOLD",
                target=target.raw,
                supports=(target.raw,) if target.kind == TargetKind.SUPPORT else (),
                start=start,
                end=start + stmt.duration,
                duration=stmt.duration,
                span=stmt.span,
                raw=self._line_text(stmt.span),
                preconditions=tuple(pre),
                path=None,
                dynamics="UNSPECIFIED",
                child_segments=CHILD_SEGMENTS.get(target.raw, ()),
            )

        if isinstance(stmt, ast.AirStmt):
            return Action(
                id="pending",
                op="AIR",
                target=None,
                supports=SUPPORT_PARTS,
                start=start,
                end=start + stmt.duration,
                duration=stmt.duration,
                span=stmt.span,
                raw=self._line_text(stmt.span),
                preconditions=(
                    Precondition("AT_LEAST_ONE_SUPPORT", "at least one support is weight-bearing"),
                    Precondition("SUPPORTS_KNOWN", "support state is not ANY or UNKNOWN"),
                ),
                path="UNSPECIFIED",
                dynamics="UNSPECIFIED",
            )

        if isinstance(stmt, ast.LandStmt):
            supports = stmt.supports or SUPPORT_PARTS
            valid_supports: list[str] = []
            for raw in supports:
                if raw not in SUPPORT_PARTS:
                    try:
                        parsed_target = parse_target(raw)
                        if parsed_target.kind != TargetKind.SUPPORT:
                            self.error(
                                "E_LAND_SUPPORT",
                                f"land target {raw!r} is not a support",
                                stmt.span,
                                help="use 'land P.low, 1' for both supports or 'land support.L, P.low, 1'",
                            )
                    except TargetError as exc:
                        self.error(exc.code, exc.message, stmt.span, feature=exc.feature)
                    continue
                valid_supports.append(raw)
            try:
                spec = parse_support_spec(stmt.destination.parsed())
            except ValueErrorLaban as exc:
                self.error(exc.code, exc.message, stmt.destination.span, help=exc.help)
                return None
            if not valid_supports:
                return None
            return Action(
                id="pending",
                op="LAND",
                target=None,
                supports=tuple(valid_supports),
                start=start,
                end=start + stmt.duration,
                duration=stmt.duration,
                span=stmt.span,
                raw=self._line_text(stmt.span),
                destination=support_value(spec),
                preconditions=(Precondition("AIRBORNE", "the body is currently airborne"),),
                path="UNSPECIFIED",
                dynamics="UNSPECIFIED",
            )

        if isinstance(stmt, ast.ReleaseStmt):
            target = self._target(stmt.target)
            if target is None:
                return None
            if target.kind != TargetKind.SUPPORT:
                self.error(
                    "E_RELEASE_REQUIRES_SUPPORT",
                    f"release is defined for supports in this slice, not {target.raw}",
                    stmt.target.span,
                    help="use 'air <duration>' to release both supports, or 'release support.L'",
                )
                return None
            return Action(
                id="pending",
                op="RELEASE",
                target=target.raw,
                supports=(target.raw,),
                start=start,
                end=start,
                duration=Fraction(0),
                span=stmt.span,
                raw=self._line_text(stmt.span),
                preconditions=(Precondition("SUPPORT_CONTACT", f"{target.raw} is weight-bearing"),),
                path=None,
                dynamics="UNSPECIFIED",
            )
        return None

    def _target(self, target_syntax: ast.TargetSyntax):
        try:
            return parse_target(target_syntax.raw)
        except TargetError as exc:
            self.error(exc.code, exc.message, target_syntax.span, feature=exc.feature)
            return None

    def _destination(self, kind: TargetKind, value_syntax: ast.ValueSyntax) -> Optional[SymValue]:
        parsed = value_syntax.parsed()
        if parsed.name in _SPECIALS and parsed.qualifier is None:
            if parsed.name in ("ANY", "UNKNOWN"):
                self.error(
                    "E_DESTINATION_EPISTEMIC",
                    f"{parsed.name} cannot be the destination of a move; a movement indication must state a destination",
                    value_syntax.span,
                    help="use a direction.level; epistemic values describe states, not movement destinations",
                )
            elif parsed.name == "HOLD":
                self.error(
                    "E_USE_HOLD_STATEMENT",
                    "use 'hold <target>, <duration>' to retain a value; HOLD is not a destination",
                    value_syntax.span,
                )
            elif parsed.name == "NONE":
                self.error(
                    "E_DESTINATION_NONE",
                    "NONE is not a movement destination",
                    value_syntax.span,
                )
            else:
                self.error(
                    "E_VALUE_UNSPECIFIED_IS_DERIVED",
                    "UNSPECIFIED is a constraint status, not a destination",
                    value_syntax.span,
                )
            return None
        try:
            if kind == TargetKind.LIMB:
                return limb_value(parse_limb_spec(parsed))
            return support_value(parse_support_spec(parsed))
        except ValueErrorLaban as exc:
            self.error(exc.code, exc.message, value_syntax.span, help=exc.help)
            return None

    def _from_value(self, kind: TargetKind, value_syntax: ast.ValueSyntax) -> Optional[SymValue]:
        parsed = value_syntax.parsed()
        if parsed.name in _SPECIALS and parsed.qualifier is None:
            code = "E_FROM_EPISTEMIC" if parsed.name in ("ANY", "UNKNOWN") else "E_FROM_NOT_POSITIONAL"
            self.error(
                code,
                f"{parsed.name} cannot be used as a declared previous value",
                value_syntax.span,
                help="from must name the concrete position/level you expect the slot to have at the start of the move",
            )
            return None
        try:
            if kind == TargetKind.LIMB:
                return limb_value(parse_limb_spec(parsed))
            return support_value(parse_support_spec(parsed))
        except ValueErrorLaban as exc:
            self.error(exc.code, exc.message, value_syntax.span, help=exc.help)
            return None

    # -- static conflict checks ------------------------------------------
    def _check_part_overlaps(self) -> None:
        by_target: dict[str, list[Action]] = {}
        for action in self.actions:
            if action.target is None or action.op not in ("MOVE", "HOLD"):
                continue
            previous = by_target.setdefault(action.target, [])
            conflict = next((p for p in previous if _overlap(p.start, p.end, action.start, action.end)), None)
            if conflict:
                self.error(
                    "E_PART_OVERLAP",
                    f"{action.target} has overlapping actions: [{format_time(conflict.start)}, {format_time(conflict.end)}) and [{format_time(action.start)}, {format_time(action.end)})",
                    action.span,
                    related=[Related(conflict.span, f"previous action {conflict.id} starts here")],
                    help="a body part can only execute one transition at a time; use a later time label or shorten the first action",
                )
            previous.append(action)

    def _check_support_conflicts(self) -> None:
        # Air/land occupy the whole body's support state, so they conflict with
        # any support action or support release that overlaps their interval.
        body_actions = [a for a in self.actions if a.op in ("AIR", "LAND")]
        support_actions = [a for a in self.actions if a.op in ("MOVE", "HOLD", "RELEASE") and a.target in SUPPORT_PARTS]

        for i, action in enumerate(body_actions):
            for other in body_actions[i + 1 :]:
                if _overlap(action.start, action.end, other.start, other.end):
                    self.error(
                        "E_SUPPORT_CONFLICT",
                        f"{action.op.lower()} and {other.op.lower()} overlap in time",
                        other.span,
                        related=[Related(action.span, "first support-state action is here")],
                        help="air and land are body-wide support transitions; do not overlap them",
                    )
            for support in support_actions:
                if support.op == "RELEASE":
                    overlap = action.start <= support.start < action.end
                else:
                    overlap = _overlap(action.start, action.end, support.start, support.end)
                if overlap:
                    self.error(
                        "E_SUPPORT_CONFLICT",
                        f"{action.op.lower()} conflicts with {support.op.lower()} {support.target} on the same supports",
                        support.span,
                        related=[Related(action.span, "body-wide support action is here")],
                        help="release/support operations may only occur outside the airborne/landing interval",
                    )

        # Per-support overlaps and release instants.
        for part in SUPPORT_PARTS:
            relevant = [a for a in support_actions if a.target == part]
            for i, action in enumerate(relevant):
                for other in relevant[i + 1 :]:
                    if action.op == "RELEASE" or other.op == "RELEASE":
                        if action.op == other.op == "RELEASE":
                            overlap = action.start == other.start
                        elif action.op == "RELEASE":
                            overlap = other.start <= action.start < other.end
                        else:
                            overlap = action.start <= other.start < action.end
                    else:
                        overlap = _overlap(action.start, action.end, other.start, other.end)
                    if overlap:
                        self.error(
                            "E_PART_OVERLAP",
                            f"{part} has overlapping support actions",
                            other.span,
                            related=[Related(action.span, "first support action is here")],
                        )

    def _check_facing_requirements(self) -> None:
        if self.facing.is_concrete:
            return
        for action in self.actions:
            if action.op != "MOVE":
                continue
            for value in (action.destination, action.from_value):
                if value and value.is_limb and value.direction and value.direction != "P":
                    self.error(
                        "E_FACING_UNKNOWN",
                        f"move {action.target} uses horizontal direction {value.text()} but no facing is established",
                        action.span,
                        help="establish 'set facing, F' in init:; this slice does not assume a default front",
                    )
                    break

    def _warn_initial_unknowns(self) -> None:
        missing = [p for p in MOVABLE_PARTS if p not in self.explicit_initial_targets]
        if missing:
            self.warning(
                "W_INITIAL_UNKNOWN",
                "initial state is UNKNOWN for: " + ", ".join(missing),
                Span(1, 1, 1, 1),
                notes=["no neutral standing pose, zero angle or default direction is assumed"],
            )

    def _unsupported(self, stmt: ast.UnsupportedStmt) -> None:
        self.error(
            "E_UNSUPPORTED_SEMANTICS",
            f"LabanASM 0.1.1 does not implement {stmt.feature} (statement {stmt.head!r})",
            stmt.span,
            feature=stmt.feature,
            notes=["this construct is recognized as Laban semantics but has no executable rule in the current slice"],
            help="remove the construct or keep it outside the executable score; it is never silently ignored",
        )

    def _line_text(self, span: Span) -> str:
        lines = self.source_text.splitlines()
        if 1 <= span.line <= len(lines):
            return lines[span.line - 1].strip()
        return ""


def _overlap(a_start: Fraction, a_end: Fraction, b_start: Fraction, b_end: Fraction) -> bool:
    return max(a_start, b_start) < min(a_end, b_end)


def compile_source(text: str, source_name: str = "<memory>") -> Analysis:
    program, parse_bag = parse_text(text, source_name)
    lowerer = _Lowerer(program, text, parse_bag)
    return lowerer.run()
