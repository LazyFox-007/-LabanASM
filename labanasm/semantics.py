"""Formal vocabulary of the LabanASM 0.1.1 vertical slice.

Everything in this module is *symbolic*: directions are qualitative cells of a
3x3x3 lattice, not normalized vectors and not angles.  ``P.mid`` (place at the
middle level) is the one cell without a limb orientation; for supports it is a
perfectly meaningful level.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from fractions import Fraction
from typing import Optional

# ---------------------------------------------------------------------------
# Body vocabulary
# ---------------------------------------------------------------------------

LIMB_PARTS = ("arm.L", "arm.R")
SUPPORT_PARTS = ("support.L", "support.R")
MOVABLE_PARTS = LIMB_PARTS + SUPPORT_PARTS

#: Segments that exist in a complete body model but are deliberately not
#: simulated in this slice.  Naming them lets the machine report UNSPECIFIED
#: instead of silently pretending that they follow the arm rigidly.
CHILD_SEGMENTS = {
    "arm.L": ("forearm.L", "hand.L"),
    "arm.R": ("forearm.R", "hand.R"),
}

#: Recognized Laban body parts outside the first vertical slice.  Using one is
#: an explicit E_UNSUPPORTED_BODY_PART error, never a silent no-op.
UNSUPPORTED_BODY_PARTS = {
    "head",
    "neck",
    "torso",
    "trunk",
    "chest",
    "pelvis",
    "body",
    "center",
    "center_of_gravity",
    "cog",
    "leg.L",
    "leg.R",
    "upper_leg.L",
    "upper_leg.R",
    "lower_leg.L",
    "lower_leg.R",
    "foot.L",
    "foot.R",
    "knee.L",
    "knee.R",
    "ankle.L",
    "ankle.R",
    "thigh.L",
    "thigh.R",
    "shin.L",
    "shin.R",
    "forearm.L",
    "forearm.R",
    "upper_arm.L",
    "upper_arm.R",
    "elbow.L",
    "elbow.R",
    "wrist.L",
    "wrist.R",
    "hand.L",
    "hand.R",
    "shoulder.L",
    "shoulder.R",
    "hip.L",
    "hip.R",
    "fingers.L",
    "fingers.R",
    "thumb.L",
    "thumb.R",
}

# ---------------------------------------------------------------------------
# Directions and levels
# ---------------------------------------------------------------------------

#: Horizontal cells, in clockwise order starting from forward.  The index is
#: used only to rotate the body frame onto the room frame in 45-degree steps.
HORIZ_ORDER = ("F", "FR", "R", "BR", "B", "BL", "L", "FL")
HORIZ_VECTORS = {
    "F": (0, 1),
    "FR": (1, 1),
    "R": (1, 0),
    "BR": (1, -1),
    "B": (0, -1),
    "BL": (-1, -1),
    "L": (-1, 0),
    "FL": (-1, 1),
}
LEVELS = ("low", "mid", "high")
LEVEL_Z = {"low": -1, "mid": 0, "high": 1}
SUPPORT_LEVELS = LEVELS

DIRECTIONS = ("P",) + HORIZ_ORDER
SPECIAL_VALUES = ("HOLD", "NONE", "ANY", "UNKNOWN", "UNSPECIFIED")


@dataclass(frozen=True)
class DirectionSpec:
    """A Laban-style direction cell: direction plus vertical level."""

    direction: str
    level: str

    @property
    def text(self) -> str:
        return f"{self.direction}.{self.level}"

    @property
    def is_place(self) -> bool:
        return self.direction == "P"

    @property
    def has_horizontal(self) -> bool:
        return self.direction != "P"

    def body_vector(self) -> Optional[tuple[int, int, int]]:
        if self.direction == "P":
            if self.level == "mid":
                return None  # place has no orientation
            return (0, 0, LEVEL_Z[self.level])
        hx, hy = HORIZ_VECTORS[self.direction]
        return (hx, hy, LEVEL_Z[self.level])

    def room_vector(self, facing: "FacingSpec | None") -> Optional[tuple[int, int, int]]:
        vec = self.body_vector()
        if vec is None:
            return None
        if not self.has_horizontal:
            return vec
        if facing is None or not facing.is_concrete:
            return None
        body_index = HORIZ_ORDER.index(self.direction)
        room_index = (body_index + facing.index) % 8
        hx, hy = HORIZ_VECTORS[HORIZ_ORDER[room_index]]
        return (hx, hy, vec[2])


@dataclass(frozen=True)
class FacingSpec:
    """A horizontal facing direction, or an explicit unknown."""

    direction: Optional[str] = None
    unknown: bool = False

    @property
    def is_concrete(self) -> bool:
        return self.direction is not None

    @property
    def index(self) -> Optional[int]:
        if self.direction is None:
            return None
        return HORIZ_ORDER.index(self.direction)

    @property
    def text(self) -> str:
        return self.direction if self.direction is not None else "UNKNOWN"

    def to_dict(self) -> dict:
        return {
            "kind": "FACING" if self.is_concrete else "UNKNOWN",
            "direction": self.direction,
            "room_degrees": None if self.index is None else self.index * 45,
        }


UNKNOWN_FACING = FacingSpec(unknown=True)


@dataclass(frozen=True)
class SupportLevelSpec:
    """A support at its current place, raised to a qualitative body level."""

    level: str

    @property
    def text(self) -> str:
        return f"P.{self.level}"


def parse_direction(text: str, level: str) -> DirectionSpec | None:
    if text not in DIRECTIONS or level not in LEVELS:
        return None
    return DirectionSpec(text, level)


def direction_count() -> int:
    """Return the number of distinct cells including ``P.mid``."""

    return len(DIRECTIONS) * len(LEVELS)


def vector_cells() -> dict[tuple[int, int, int], str]:
    """Map all 26 non-place orientation vectors to their canonical name."""

    out: dict[tuple[int, int, int], str] = {}
    for direction in DIRECTIONS:
        for level in LEVELS:
            spec = DirectionSpec(direction, level)
            vec = spec.body_vector()
            if vec is not None:
                if vec in out:
                    raise AssertionError(f"duplicate direction vector {vec}: {out[vec]} and {spec.text}")
                out[vec] = spec.text
    return out


# ---------------------------------------------------------------------------
# Targets and values
# ---------------------------------------------------------------------------

class TargetKind(str, Enum):
    LIMB = "limb"
    SUPPORT = "support"
    FACING = "facing"


@dataclass(frozen=True)
class Target:
    raw: str
    kind: TargetKind


class TargetError(Exception):
    def __init__(self, code: str, message: str, *, feature: str | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.feature = feature


def parse_target(raw: str) -> Target:
    if raw == "facing":
        return Target(raw, TargetKind.FACING)
    if raw in LIMB_PARTS:
        return Target(raw, TargetKind.LIMB)
    if raw in SUPPORT_PARTS:
        return Target(raw, TargetKind.SUPPORT)
    if raw in UNSUPPORTED_BODY_PARTS:
        raise TargetError(
            "E_UNSUPPORTED_BODY_PART",
            f"body part {raw!r} is outside the first vertical slice",
            feature="body-part-subdivision",
        )
    raise TargetError(
        "E_UNKNOWN_TARGET",
        f"unknown body target {raw!r}",
    )


@dataclass(frozen=True)
class ParsedValue:
    """A syntactic value before it is checked against a target domain."""

    name: str
    qualifier: Optional[str] = None

    @property
    def text(self) -> str:
        return self.name if self.qualifier is None else f"{self.name}.{self.qualifier}"


class ValueErrorLaban(Exception):
    def __init__(self, code: str, message: str, *, help: str | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.help = help


def parse_value_text(text: str) -> ParsedValue:
    if "." in text:
        name, qualifier = text.split(".", 1)
        return ParsedValue(name, qualifier)
    return ParsedValue(text)


def limb_value(value: ParsedValue) -> DirectionSpec:
    if value.name in ("NONE", "ANY", "UNKNOWN", "UNSPECIFIED", "HOLD") and value.qualifier is None:
        raise ValueErrorLaban(
            "E_VALUE_NOT_POSITIONAL",
            f"{value.text} is not a limb position; only a direction.level can occupy a limb slot",
        )
    spec = parse_direction(value.name, value.qualifier or "")
    if spec is None:
        if value.name in DIRECTIONS and value.qualifier is None:
            raise ValueErrorLaban("E_LEVEL_REQUIRED", f"direction {value.name!r} needs a level: low, mid or high")
        if value.name in SPECIAL_VALUES:
            raise ValueErrorLaban("E_SPECIAL_HAS_QUALIFIER", f"{value.text} is not a valid value form")
        raise ValueErrorLaban(
            "E_UNKNOWN_DIRECTION",
            f"unknown direction value {value.text!r}",
            help="use one of P,F,B,L,R,FL,FR,BL,BR followed by .low, .mid or .high",
        )
    if spec.is_place and spec.level == "mid":
        raise ValueErrorLaban(
            "E_AMBIGUOUS_PLACE",
            "P.mid denotes place in Labanotation, not a limb orientation; this slice cannot assign it to a limb",
            help="for a limb, use P.low/P.high for vertical, or a horizontal direction with a level",
        )
    return spec


def support_value(value: ParsedValue) -> SupportLevelSpec:
    if value.name in ("ANY", "UNKNOWN", "NONE", "HOLD") and value.qualifier is None:
        raise ValueErrorLaban(
            "E_VALUE_SPECIAL_INTERNAL",
            f"{value.text} is handled as an epistemic value, not a support level",
        )
    spec = parse_direction(value.name, value.qualifier or "")
    if spec is None:
        raise ValueErrorLaban(
            "E_UNKNOWN_SUPPORT_VALUE",
            f"unknown support value {value.text!r}",
            help="supports accept P.low, P.mid or P.high in this slice",
        )
    if not spec.is_place:
        raise ValueErrorLaban(
            "E_UNSUPPORTED_SUPPORT_TRANSLATION",
            f"support destination {value.text!r} would translate the support point",
            help="this slice only supports level changes at the same place; stepping/travel is not implemented",
        )
    return SupportLevelSpec(spec.level)


def facing_value(value: ParsedValue) -> FacingSpec:
    if value.qualifier is not None:
        raise ValueErrorLaban("E_FACING_LEVEL", "facing is a horizontal direction and does not take a level")
    if value.name in HORIZ_VECTORS:
        return FacingSpec(value.name)
    if value.name == "P":
        raise ValueErrorLaban("E_FACING_PLACE", "place is not a facing direction")
    if value.name == "UNKNOWN":
        return UNKNOWN_FACING
    raise ValueErrorLaban(
        "E_FACING_VALUE",
        f"invalid facing {value.text!r}",
        help="use F,B,L,R,FL,FR,BL,BR",
    )


# ---------------------------------------------------------------------------
# Time helpers
# ---------------------------------------------------------------------------

def format_time(value: Fraction) -> str:
    """Render a rational tick without binary floating-point artefacts."""

    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def parse_duration_text(text: str) -> Fraction:
    try:
        value = Fraction(text)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueErrorLaban("E_DURATION", f"invalid duration {text!r}") from exc
    if value <= 0:
        raise ValueErrorLaban("E_DURATION", f"duration must be positive, got {text!r}")
    return value
