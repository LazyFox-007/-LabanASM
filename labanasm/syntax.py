"""Line structure and lexical tokens for LabanASM.

LabanASM is deliberately a line-oriented language.  Indentation identifies the
body of an ``init:`` or ``@<time>:`` block; it has no other structural meaning.
This keeps the surface syntax close to the vertical, time-ordered layout of a
Labanotation staff while remaining trivial to parse deterministically.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .diagnostics import DiagnosticBag, Span


@dataclass(frozen=True)
class SourceLine:
    number: int
    raw: str
    indent: int
    content: str
    span: Span

    @property
    def is_blank(self) -> bool:
        return self.content.strip() == ""


@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    span: Span


_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")


def read_source(path: str | Path, bag: DiagnosticBag | None = None) -> tuple[str, list[SourceLine]]:
    """Read a UTF-8 source file and split it into located lines.

    Blank and comment-only lines are retained so that block collection can use
    their physical positions; callers skip them where appropriate.
    """

    text = Path(path).read_text(encoding="utf-8-sig")
    return text, split_lines(text, bag)


def split_lines(text: str, bag: DiagnosticBag | None = None) -> list[SourceLine]:
    lines: list[SourceLine] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        indent = 0
        tab = False
        while indent < len(raw) and raw[indent] in " \t":
            if raw[indent] == "\t":
                tab = True
            indent += 1
        if tab and bag is not None:
            bag.error(
                "E_LEX_TAB",
                "tab character in leading indentation",
                Span(number, 1, number, indent + 1),
                help="use spaces for indentation; LabanASM measures block membership by indentation",
            )
        body = raw[indent:]
        # There are no string literals in this slice, so '#' always starts a comment.
        hash_at = body.find("#")
        if hash_at >= 0:
            body = body[:hash_at]
        content = body.rstrip()
        span = Span(number, indent + 1, number, indent + len(content) + 1)
        lines.append(SourceLine(number, raw, indent, content, span))
    return lines


def tokenize_line(line: SourceLine, bag: DiagnosticBag) -> list[Token]:
    """Tokenize one non-header statement line.

    Token spans are absolute (1-based) columns in the original file.
    """

    tokens: list[Token] = []
    text = line.content
    i = 0
    while i < len(text):
        ch = text[i]
        if ch.isspace():
            i += 1
            continue
        col = line.indent + i + 1
        m = _IDENT_RE.match(text, i)
        if m:
            tokens.append(Token("IDENT", m.group(0), Span(line.number, col, line.number, col + len(m.group(0)))))
            i = m.end()
            continue
        m = _NUMBER_RE.match(text, i)
        if m:
            tokens.append(Token("NUMBER", m.group(0), Span(line.number, col, line.number, col + len(m.group(0)))))
            i = m.end()
            continue
        kinds = {",": "COMMA", ":": "COLON", "@": "AT", ".": "DOT", "=": "EQUAL"}
        if ch in kinds:
            tokens.append(Token(kinds[ch], ch, Span(line.number, col, line.number, col + 1)))
            i += 1
            continue
        bag.error(
            "E_LEX_CHAR",
            f"unexpected character {ch!r}",
            Span(line.number, col, line.number, col + 1),
            help="this vertical slice recognizes identifiers, numbers, ',', '.', ':' and '@'",
        )
        i += 1
    tokens.append(Token("EOF", "", Span(line.number, line.indent + len(text) + 1, line.number, line.indent + len(text) + 1)))
    return tokens
