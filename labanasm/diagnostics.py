"""Diagnostics and source locations for LabanASM.

The compiler never throws a bare exception for user input.  Every rejected
construct becomes a Diagnostic with a stable code, a source span and, where
possible, a concrete repair hint.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Optional


@dataclass(frozen=True)
class Span:
    line: int
    column: int
    end_line: int
    end_column: int

    @classmethod
    def point(cls, line: int, column: int = 1) -> "Span":
        return cls(line, column, line, column)

    def merge(self, other: "Span") -> "Span":
        if other.line < self.line:
            return other.merge(self)
        return Span(
            self.line,
            self.column,
            other.end_line,
            other.end_column if other.end_line > self.line else max(self.end_column, other.end_column),
        )

    def format(self) -> str:
        if self.line == self.end_line and self.column == self.end_column:
            return f"{self.line}:{self.column}"
        if self.line == self.end_line:
            return f"{self.line}:{self.column}-{self.end_column}"
        return f"{self.line}:{self.column}-{self.end_line}:{self.end_column}"


@dataclass(frozen=True)
class Related:
    span: Span
    message: str


@dataclass
class Diagnostic:
    code: str
    severity: str
    message: str
    span: Span
    notes: list[str] = field(default_factory=list)
    related: list[Related] = field(default_factory=list)
    help: Optional[str] = None
    feature: Optional[str] = None

    @property
    def is_error(self) -> bool:
        return self.severity == "error"

    def render(self, source_name: str = "<source>") -> str:
        head = f"{self.severity}[{self.code}] {source_name}:{self.span.format()}: {self.message}"
        lines = [head]
        for note in self.notes:
            lines.append(f"  note: {note}")
        for rel in self.related:
            lines.append(f"  related: {source_name}:{rel.span.format()}: {rel.message}")
        if self.help:
            lines.append(f"  help: {self.help}")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        out = {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "span": {
                "line": self.span.line,
                "column": self.span.column,
                "end_line": self.span.end_line,
                "end_column": self.span.end_column,
            },
            "notes": list(self.notes),
            "related": [
                {
                    "line": r.span.line,
                    "column": r.span.column,
                    "message": r.message,
                }
                for r in self.related
            ],
        }
        if self.help:
            out["help"] = self.help
        if self.feature:
            out["feature"] = self.feature
        return out


class DiagnosticBag:
    def __init__(self) -> None:
        self.items: list[Diagnostic] = []

    def add(self, diagnostic: Diagnostic) -> None:
        self.items.append(diagnostic)

    def error(
        self,
        code: str,
        message: str,
        span: Span,
        *,
        notes: Iterable[str] = (),
        related: Iterable[Related] = (),
        help: str | None = None,
        feature: str | None = None,
    ) -> None:
        self.add(
            Diagnostic(
                code=code,
                severity="error",
                message=message,
                span=span,
                notes=list(notes),
                related=list(related),
                help=help,
                feature=feature,
            )
        )

    def warning(
        self,
        code: str,
        message: str,
        span: Span,
        *,
        notes: Iterable[str] = (),
        related: Iterable[Related] = (),
        help: str | None = None,
        feature: str | None = None,
    ) -> None:
        self.add(
            Diagnostic(
                code=code,
                severity="warning",
                message=message,
                span=span,
                notes=list(notes),
                related=list(related),
                help=help,
                feature=feature,
            )
        )

    @property
    def errors(self) -> list[Diagnostic]:
        return [d for d in self.items if d.is_error]

    @property
    def warnings(self) -> list[Diagnostic]:
        return [d for d in self.items if not d.is_error]

    @property
    def has_errors(self) -> bool:
        return any(d.is_error for d in self.items)

    def extend(self, other: "DiagnosticBag") -> None:
        self.items.extend(other.items)

    def sorted_items(self) -> list[Diagnostic]:
        # Source order is the most useful order for a compiler user.  Stable
        # sort keeps multiple diagnostics on one line in insertion order.
        return sorted(self.items, key=lambda d: (d.span.line, d.span.column))

    def render(self, source_name: str = "<source>") -> str:
        return "\n".join(d.render(source_name) for d in self.sorted_items())
