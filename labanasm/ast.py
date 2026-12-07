"""Surface AST for LabanASM."""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Optional

from .diagnostics import Span
from .semantics import ParsedValue


@dataclass(frozen=True)
class TargetSyntax:
    raw: str
    span: Span


@dataclass(frozen=True)
class ValueSyntax:
    name: str
    qualifier: Optional[str]
    span: Span

    @property
    def text(self) -> str:
        return self.name if self.qualifier is None else f"{self.name}.{self.qualifier}"

    def parsed(self) -> ParsedValue:
        return ParsedValue(self.name, self.qualifier)


@dataclass
class SetStmt:
    target: TargetSyntax
    value: ValueSyntax
    span: Span


@dataclass
class MoveStmt:
    target: TargetSyntax
    destination: ValueSyntax
    duration: Fraction
    duration_span: Span
    from_value: Optional[ValueSyntax]
    span: Span


@dataclass
class HoldStmt:
    target: TargetSyntax
    duration: Fraction
    duration_span: Span
    span: Span


@dataclass
class AirStmt:
    duration: Fraction
    duration_span: Span
    span: Span


@dataclass
class LandStmt:
    supports: Optional[tuple[str, ...]]  # None means the two-support sugar form
    destination: ValueSyntax
    duration: Fraction
    duration_span: Span
    span: Span


@dataclass
class ReleaseStmt:
    target: TargetSyntax
    span: Span


@dataclass
class UnsupportedStmt:
    head: str
    raw: str
    feature: str
    span: Span


Statement = SetStmt | MoveStmt | HoldStmt | AirStmt | LandStmt | ReleaseStmt | UnsupportedStmt


@dataclass
class InitBlock:
    statements: list[Statement]
    span: Span


@dataclass
class TimeBlock:
    time: Fraction
    statements: list[Statement]
    span: Span


@dataclass
class Program:
    source_name: str
    init: Optional[InitBlock]
    blocks: list[TimeBlock]
    source_text: str = ""
    span: Span = field(default_factory=lambda: Span(1, 1, 1, 1))

    def all_statements(self):
        if self.init:
            yield from self.init.statements
        for block in self.blocks:
            yield from block.statements
