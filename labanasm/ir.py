"""MotionIR: the checked, executable intermediate representation.

The IR is intentionally explicit about what is known, chosen, absent and
unconstrained.  It is the boundary between compiler front end and the symbolic
abstract machine; no later stage is allowed to invent a value that is absent
here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from fractions import Fraction
from typing import Optional

from .diagnostics import Diagnostic, Span
from .semantics import (
    CHILD_SEGMENTS,
    DirectionSpec,
    FacingSpec,
    SupportLevelSpec,
    format_time,
)


class ValueKind(str, Enum):
    LIMB_POSITION = "LIMB_POSITION"
    SUPPORT_LEVEL = "SUPPORT_LEVEL"
    ANY = "ANY"
    UNKNOWN = "UNKNOWN"
    NONE = "NONE"


@dataclass(frozen=True)
class SymValue:
    """A symbolic state value.

    ``ANY`` is a value: the performer may choose.  ``UNKNOWN`` is a value: the
    information is absent.  ``NONE`` is an explicit empty support slot.  They
    are deliberately not collapsed into a null.
    """

    kind: ValueKind
    spec: Optional[str] = None
    direction: Optional[str] = None
    level: Optional[str] = None
    vector_body: Optional[tuple[int, int, int]] = None
    vector_room: Optional[tuple[int, int, int]] = None
    origin: str = "explicit"

    @property
    def is_concrete(self) -> bool:
        return self.kind in (ValueKind.LIMB_POSITION, ValueKind.SUPPORT_LEVEL)

    @property
    def is_limb(self) -> bool:
        return self.kind == ValueKind.LIMB_POSITION

    @property
    def is_support(self) -> bool:
        return self.kind == ValueKind.SUPPORT_LEVEL

    def text(self) -> str:
        if self.kind == ValueKind.ANY:
            return "ANY"
        if self.kind == ValueKind.UNKNOWN:
            return "UNKNOWN"
        if self.kind == ValueKind.NONE:
            return "NONE"
        return self.spec or "?"

    def with_origin(self, origin: str) -> "SymValue":
        return SymValue(
            kind=self.kind,
            spec=self.spec,
            direction=self.direction,
            level=self.level,
            vector_body=self.vector_body,
            vector_room=self.vector_room,
            origin=origin,
        )

    def to_dict(self, resolve_facing: Optional[FacingSpec] = None) -> dict:
        base = {"kind": self.kind.value, "text": self.text(), "origin": self.origin}
        if self.kind == ValueKind.LIMB_POSITION:
            room = self.vector_room
            if resolve_facing is not None and self.direction is not None and self.level is not None:
                room = DirectionSpec(self.direction, self.level).room_vector(resolve_facing)
            base.update(
                {
                    "spec": self.spec,
                    "direction": self.direction,
                    "level": self.level,
                    "frame": "body",
                    "vector_body": list(self.vector_body) if self.vector_body else None,
                    # MotionIR is body-relative.  A room vector is resolved by
                    # the execution stage from the frame in effect at that time.
                    "vector_room": list(room) if room else None,
                }
            )
        elif self.kind == ValueKind.SUPPORT_LEVEL:
            base.update({"spec": self.spec, "place": "P", "level": self.level})
        return base


def limb_value(spec: DirectionSpec, origin: str = "explicit") -> SymValue:
    return SymValue(
        kind=ValueKind.LIMB_POSITION,
        spec=spec.text,
        direction=spec.direction,
        level=spec.level,
        vector_body=spec.body_vector(),
        vector_room=None,
        origin=origin,
    )


def support_value(spec: SupportLevelSpec, origin: str = "explicit") -> SymValue:
    return SymValue(
        kind=ValueKind.SUPPORT_LEVEL,
        spec=spec.text,
        level=spec.level,
        origin=origin,
    )


def any_value(origin: str = "explicit") -> SymValue:
    return SymValue(ValueKind.ANY, origin=origin)


def unknown_value(origin: str = "explicit") -> SymValue:
    return SymValue(ValueKind.UNKNOWN, origin=origin)


def none_value(origin: str = "explicit") -> SymValue:
    return SymValue(ValueKind.NONE, origin=origin)


@dataclass(frozen=True)
class Precondition:
    kind: str
    detail: str

    def to_dict(self) -> dict:
        return {"kind": self.kind, "detail": self.detail}


@dataclass
class InitAssignment:
    target: str
    target_kind: str
    value: SymValue
    span: Span

    def to_dict(self) -> dict:
        return {
            "target": self.target,
            "target_kind": self.target_kind,
            "value": self.value.to_dict(),
            "source": _span_dict(self.span),
        }


@dataclass
class FacingInit:
    value: FacingSpec
    span: Span

    def to_dict(self) -> dict:
        return {"value": self.value.to_dict(), "source": _span_dict(self.span)}


@dataclass(frozen=True)
class Action:
    id: str
    op: str  # MOVE | HOLD | AIR | LAND | RELEASE
    target: Optional[str]
    supports: tuple[str, ...]
    start: Fraction
    end: Fraction
    duration: Fraction
    span: Span
    raw: str
    destination: Optional[SymValue] = None
    from_value: Optional[SymValue] = None
    preconditions: tuple[Precondition, ...] = ()
    path: Optional[str] = None
    dynamics: str = "UNSPECIFIED"
    child_segments: tuple[str, ...] = ()

    @property
    def instant(self) -> bool:
        return self.op == "RELEASE"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "op": self.op,
            "target": self.target,
            "supports": list(self.supports),
            "start": format_time(self.start),
            "end": format_time(self.end),
            "duration": format_time(self.duration),
            "destination": self.destination.to_dict() if self.destination else None,
            "from": self.from_value.to_dict() if self.from_value else None,
            "preconditions": [p.to_dict() for p in self.preconditions],
            "constraints": {
                "path": self.path,
                "dynamics": self.dynamics,
                "child_segments": list(self.child_segments),
            },
            "source": _span_dict(self.span),
            "raw": self.raw,
        }


@dataclass
class Analysis:
    source_name: str
    source_sha256: str
    source_line_count: int
    initial_facing: FacingSpec
    initial_values: dict[str, SymValue]
    init_assignments: list[InitAssignment]
    actions: list[Action]
    diagnostics: list[Diagnostic]
    program_duration: Fraction
    explicit_initial_targets: set[str] = field(default_factory=set)

    @property
    def errors(self) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "error"]

    @property
    def warnings(self) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity != "error"]

    @property
    def valid(self) -> bool:
        return not self.errors


def _span_dict(span: Span) -> dict:
    return {
        "line": span.line,
        "column": span.column,
        "end_line": span.end_line,
        "end_column": span.end_column,
    }


def diagnostics_to_dict(diagnostics: list[Diagnostic]) -> list[dict]:
    return [d.to_dict() for d in diagnostics]


def build_ir(analysis: Analysis) -> dict:
    init_facing = analysis.initial_facing
    initial = {}
    for target, value in analysis.initial_values.items():
        initial[target] = value.to_dict()
    return {
        "format": "labanasm.motionir/0.1",
        "version": "0.1.1",
        "semantic_profile": {
            "id": "LAB-GUEST-2005+ICKL",
            "name": "Labanotation (LAB tradition), formalized subset",
            "baseline": "Ann Hutchinson Guest, Labanotation, 4th ed. (Routledge, 2005), as harmonized by ICKL; KIN usages are not mixed in.",
            "formalization": "LabanASM 0.1.1 semantic-hardening slice; see docs/00_SEMANTIC_BASELINE.md",
        },
        "source": {
            "name": analysis.source_name,
            "sha256": analysis.source_sha256,
            "line_count": analysis.source_line_count,
        },
        "units": {
            "time": "abstract ticks, exact rational values",
            "space": "qualitative 3x3x3 direction lattice (26 orientations + place)",
            "levels": ["low", "mid", "high"],
        },
        "status": "valid" if analysis.valid else "invalid",
        "program_duration": format_time(analysis.program_duration),
        "init": {
            "facing": init_facing.to_dict(),
            "values": initial,
            "assignments": [a.to_dict() for a in analysis.init_assignments],
        },
        "actions": [a.to_dict() for a in analysis.actions],
        "coverage": {
            "implemented": [
                "initial state",
                "arm.L / arm.R",
                "support.L / support.R",
                "8 horizontal directions + place",
                "low / mid / high levels",
                "explicit durations and half-open intervals",
                "parallel and sequential time",
                "state continuity",
                "support release, airborne interval, landing",
                "HOLD / NONE / ANY / UNKNOWN / UNSPECIFIED distinction",
                "structured MotionIR",
                "human-readable symbolic timeline",
            ],
            "unsupported_but_named": [
                "turns / body rotation",
                "forearm, hand, torso, head, legs and feet",
                "support translation / stepping / travel",
                "flexion, extension, contraction",
                "path shape, touch, slide",
                "body-to-body relationships",
                "dynamics / Effort",
                "repetition / canon",
                "inclusion / cancellation",
                "graphical Labanotation import or export",
                "physical simulation",
            ],
        },
        "diagnostics": diagnostics_to_dict(analysis.diagnostics),
    }
