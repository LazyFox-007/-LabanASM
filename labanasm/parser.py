"""Recursive-descent parser for the LabanASM 0.1.1 surface language."""

from __future__ import annotations

import re
from fractions import Fraction
from typing import Optional

from . import ast
from .diagnostics import DiagnosticBag, Span
from .semantics import parse_value_text
from .syntax import SourceLine, Token, split_lines, tokenize_line

_HEADER_INIT = re.compile(r"^init\s*:\s*$")
_HEADER_TIME = re.compile(r"^@\s*(\d+(?:\.\d+)?)\s*:\s*$")

#: Recognized Laban concepts that this slice cannot execute.  They are parsed as
#: UnsupportedStmt and turned into an explicit error by the checker.  An unknown
#: head is a syntax error rather than an unsupported semantic feature.
UNSUPPORTED_HEADS: dict[str, str] = {
    "turn": "body rotation / facing change",
    "turns": "body rotation / facing change",
    "rotate": "body rotation",
    "rotation": "rotation",
    "twist": "torso/limb twist",
    "tilt": "tilt / inclination",
    "incline": "tilt / inclination",
    "flex": "flexion / extension",
    "flexion": "flexion / extension",
    "extend": "flexion / extension",
    "extension": "flexion / extension",
    "contract": "contraction / bending",
    "bend": "contraction / bending",
    "travel": "travel / locomotion",
    "step": "support transfer / stepping",
    "path": "path shape",
    "circle": "circular path",
    "arc": "curved path",
    "contact": "contact",
    "touch": "touch",
    "slide": "sliding contact",
    "relation": "body-to-body relationship",
    "relate": "body-to-body relationship",
    "relationship": "body-to-body relationship",
    "quality": "dynamics / quality",
    "dynamics": "dynamics / quality",
    "effort": "Effort dynamics",
    "swing": "swing / dynamics",
    "fall": "fall / loss of balance",
    "rise": "rise",
    "repeat": "repetition / canon",
    "canon": "canon",
    "include": "inclusion",
    "inclusion": "inclusion",
    "cancel": "cancellation",
    "front": "front sign / reference frame",
    "cross": "cross of axes",
    "address": "addressing",
    "lift": "lifting / carrying",
    "carry": "carrying",
    "support": "support statement outside the slice",
    "group": "group movement",
}


class _Cursor:
    def __init__(self, tokens: list[Token], line: SourceLine, bag: DiagnosticBag):
        self.tokens = tokens
        self.line = line
        self.bag = bag
        self.i = 0

    def peek(self, offset: int = 0) -> Token:
        idx = min(self.i + offset, len(self.tokens) - 1)
        return self.tokens[idx]

    def advance(self) -> Token:
        tok = self.peek()
        if tok.kind != "EOF":
            self.i += 1
        return tok

    def match(self, kind: str) -> Optional[Token]:
        if self.peek().kind == kind:
            return self.advance()
        return None

    def expect(self, kind: str, message: str) -> Optional[Token]:
        tok = self.peek()
        if tok.kind == kind:
            return self.advance()
        self.bag.error(
            "E_SYNTAX",
            message,
            tok.span,
            notes=[f"found {tok.kind} {tok.text!r}" if tok.kind != "EOF" else "found end of line"],
        )
        return None

    def expect_ident(self, message: str) -> Optional[Token]:
        return self.expect("IDENT", message)

    def finish(self) -> None:
        tok = self.peek()
        if tok.kind == "EOF":
            return
        if tok.kind == "IDENT" and tok.text in {
            "via",
            "path",
            "with",
            "dynamics",
            "effort",
            "quality",
            "relation",
            "contact",
        }:
            feature = {
                "via": "path shape",
                "path": "path shape",
                "with": "dynamics / quality",
                "dynamics": "dynamics / quality",
                "effort": "Effort dynamics",
                "quality": "dynamics / quality",
                "relation": "body-to-body relationship",
                "contact": "contact",
            }[tok.text]
            self.bag.error(
                "E_UNSUPPORTED_SEMANTICS",
                f"LabanASM 0.1.1 does not implement a {tok.text!r} modifier ({feature})",
                tok.span,
                feature=feature,
                notes=["the base statement was parsed, but the extra semantics cannot be executed in this slice"],
                help="remove the modifier or keep it outside the executable score",
            )
            # Consume the rest of the line so one unsupported modifier does not
            # cascade into a second trailing-input diagnostic.
            self.i = len(self.tokens) - 1
            return
        self.bag.error(
            "E_TRAILING_INPUT",
            f"unexpected trailing input {tok.text!r}",
            tok.span,
        )


def parse_text(text: str, source_name: str = "<memory>") -> tuple[ast.Program, DiagnosticBag]:
    bag = DiagnosticBag()
    lines = split_lines(text, bag)
    program = _Parser(lines, source_name, text, bag).parse()
    return program, bag


def parse_file(path: str) -> tuple[ast.Program, DiagnosticBag]:
    with open(path, "r", encoding="utf-8-sig") as handle:
        text = handle.read()
    return parse_text(text, source_name=path)


class _Parser:
    def __init__(self, lines: list[SourceLine], source_name: str, source_text: str, bag: DiagnosticBag):
        self.lines = lines
        self.source_name = source_name
        self.source_text = source_text
        self.bag = bag
        self.i = 0
        self.init: Optional[ast.InitBlock] = None
        self.blocks: list[ast.TimeBlock] = []
        self.seen_timed = False
        self.previous_time: Optional[Fraction] = None
        self.seen_init = False
        self.any_statement = False

    # -- block level -----------------------------------------------------
    def parse(self) -> ast.Program:
        while True:
            self._skip_blank()
            if self.i >= len(self.lines):
                break
            line = self.lines[self.i]
            if line.indent != 0:
                self.bag.error(
                    "E_INDENT",
                    "top-level block header must start at column 1",
                    line.span,
                    help="headers are 'init:' or '@<time>:'; their statements are indented below them",
                )
            header = self._parse_header(line)
            if header is None:
                # Consume the line to guarantee progress; the diagnostic is
                # already recorded by _parse_header.
                self.i += 1
                continue
            kind, time_value, header_span = header
            self.i += 1
            body = self._collect_body(line.indent)
            if not body:
                self.bag.error(
                    "E_EMPTY_BLOCK",
                    f"block {line.content!r} has no indented statements",
                    header_span,
                    help="add at least one statement indented under the header",
                )
            statements = [self._parse_statement(body_line) for body_line in body]
            statements = [stmt for stmt in statements if stmt is not None]
            if statements:
                self.any_statement = True
            end_span = statements[-1].span if statements else header_span
            block_span = header_span.merge(end_span)

            if kind == "init":
                if self.seen_init:
                    self.bag.error("E_DUPLICATE_INIT", "the program may contain only one init block", header_span)
                elif self.seen_timed:
                    self.bag.error(
                        "E_INIT_NOT_FIRST",
                        "init: must appear before the first timed block",
                        header_span,
                        help="move init: to the top of the program",
                    )
                else:
                    self.init = ast.InitBlock(statements, block_span)
                self.seen_init = True
            else:
                assert time_value is not None
                if self.previous_time is not None:
                    if time_value == self.previous_time:
                        self.bag.error(
                            "E_DUPLICATE_TIME",
                            f"time label @{time_value} appears more than once",
                            header_span,
                            help="put all simultaneous statements under a single time label",
                        )
                    elif time_value < self.previous_time:
                        self.bag.error(
                            "E_TIME_ORDER",
                            f"time label @{time_value} moves backwards after @{self.previous_time}",
                            header_span,
                            help="time labels must be strictly increasing",
                        )
                self.previous_time = time_value
                self.seen_timed = True
                self.blocks.append(ast.TimeBlock(time_value, statements, block_span))

        if not self.seen_init and not self.blocks:
            self.bag.error(
                "E_PROGRAM_EMPTY",
                "program contains no init: block and no @<time>: block",
                Span(1, 1, 1, 1),
            )
        program = ast.Program(
            source_name=self.source_name,
            init=self.init,
            blocks=self.blocks,
            source_text=self.source_text,
            span=Span(1, 1, max(1, len(self.lines)), 1),
        )
        return program

    def _skip_blank(self) -> None:
        while self.i < len(self.lines) and self.lines[self.i].is_blank:
            self.i += 1

    def _parse_header(self, line: SourceLine) -> Optional[tuple[str, Optional[Fraction], Span]]:
        content = line.content.strip()
        if _HEADER_INIT.match(content):
            return "init", None, line.span
        m = _HEADER_TIME.match(content)
        if m:
            try:
                value = Fraction(m.group(1))
            except ValueError:
                self.bag.error("E_TIME_LABEL", f"invalid time label {m.group(1)!r}", line.span)
                return None
            return "time", value, line.span
        if content.startswith("@"):
            self.bag.error(
                "E_TIME_LABEL",
                f"malformed time header {content!r}",
                line.span,
                help="use '@<non-negative number>:' with no trailing text",
            )
        elif content.startswith("init"):
            self.bag.error("E_SYNTAX", f"malformed init header {content!r}", line.span, help="write exactly 'init:'")
        else:
            self.bag.error(
                "E_HEADER_EXPECTED",
                f"expected a block header, found {content!r}",
                line.span,
                help="top-level lines must be 'init:' or '@<time>:'",
            )
        return None

    def _collect_body(self, header_indent: int) -> list[SourceLine]:
        body: list[SourceLine] = []
        while self.i < len(self.lines):
            line = self.lines[self.i]
            if line.is_blank:
                self.i += 1
                continue
            if line.indent <= header_indent:
                break
            body.append(line)
            self.i += 1
        return body

    # -- statement level --------------------------------------------------
    def _parse_statement(self, line: SourceLine) -> Optional[ast.Statement]:
        tokens = tokenize_line(line, self.bag)
        cur = _Cursor(tokens, line, self.bag)
        head_tok = cur.peek()
        if head_tok.kind != "IDENT":
            self.bag.error(
                "E_SYNTAX",
                "statement must begin with a command name",
                head_tok.span,
                help="supported commands: set, move, hold, air, land, release",
            )
            return None
        head = head_tok.text
        if head == "set":
            return self._parse_set(cur, line)
        if head == "move":
            return self._parse_move(cur, line)
        if head == "hold":
            return self._parse_hold(cur, line)
        if head == "air":
            return self._parse_air(cur, line)
        if head == "land":
            return self._parse_land(cur, line)
        if head == "release":
            return self._parse_release(cur, line)
        if head in UNSUPPORTED_HEADS:
            return ast.UnsupportedStmt(
                head=head,
                raw=line.content.strip(),
                feature=UNSUPPORTED_HEADS[head],
                span=line.span,
            )
        self.bag.error(
            "E_SYNTAX_UNKNOWN_STATEMENT",
            f"unknown statement {head!r}",
            head_tok.span,
            help="supported commands: set, move, hold, air, land, release",
        )
        return None

    def _target(self, cur: _Cursor) -> Optional[ast.TargetSyntax]:
        first = cur.expect_ident("expected a body target such as arm.L or support.L")
        if first is None:
            return None
        raw = first.text
        end = first.span
        if cur.match("DOT"):
            second = cur.expect_ident("expected a side after '.'")
            if second is None:
                return None
            raw += "." + second.text
            end = second.span
        return ast.TargetSyntax(raw, first.span.merge(end))

    def _value(self, cur: _Cursor) -> Optional[ast.ValueSyntax]:
        first = cur.expect_ident("expected a value such as F.mid, P.low, ANY or UNKNOWN")
        if first is None:
            return None
        name = first.text
        end = first.span
        qualifier = None
        if cur.match("DOT"):
            second = cur.expect_ident("expected a level after '.'")
            if second is None:
                return None
            qualifier = second.text
            end = second.span
        return ast.ValueSyntax(name, qualifier, first.span.merge(end))

    def _duration(self, cur: _Cursor) -> tuple[Optional[Fraction], Optional[Span]]:
        tok = cur.expect("NUMBER", "expected a positive duration in ticks")
        if tok is None:
            return None, None
        try:
            value = Fraction(tok.text)
        except ValueError:
            self.bag.error("E_DURATION", f"invalid duration {tok.text!r}", tok.span)
            return None, tok.span
        if value <= 0:
            self.bag.error("E_DURATION", f"duration must be positive, got {tok.text!r}", tok.span)
            return None, tok.span
        return value, tok.span

    def _parse_set(self, cur: _Cursor, line: SourceLine) -> Optional[ast.SetStmt]:
        cur.advance()
        target = self._target(cur)
        cur.expect("COMMA", "expected ',' after target")
        value = self._value(cur)
        cur.finish()
        if target is None or value is None:
            return None
        return ast.SetStmt(target, value, line.span)

    def _parse_move(self, cur: _Cursor, line: SourceLine) -> Optional[ast.MoveStmt]:
        cur.advance()
        target = self._target(cur)
        cur.expect("COMMA", "expected ',' after target")
        destination = self._value(cur)
        cur.expect("COMMA", "expected ',' before duration")
        duration, duration_span = self._duration(cur)
        from_value = None
        if cur.peek().kind == "IDENT" and cur.peek().text == "from":
            cur.advance()
            from_value = self._value(cur)
        cur.finish()
        if target is None or destination is None or duration is None or duration_span is None:
            return None
        return ast.MoveStmt(target, destination, duration, duration_span, from_value, line.span)

    def _parse_hold(self, cur: _Cursor, line: SourceLine) -> Optional[ast.HoldStmt]:
        cur.advance()
        target = self._target(cur)
        cur.expect("COMMA", "expected ',' before duration")
        duration, duration_span = self._duration(cur)
        cur.finish()
        if target is None or duration is None or duration_span is None:
            return None
        return ast.HoldStmt(target, duration, duration_span, line.span)

    def _parse_air(self, cur: _Cursor, line: SourceLine) -> Optional[ast.AirStmt]:
        cur.advance()
        duration, duration_span = self._duration(cur)
        cur.finish()
        if duration is None or duration_span is None:
            return None
        return ast.AirStmt(duration, duration_span, line.span)

    def _parse_land(self, cur: _Cursor, line: SourceLine) -> Optional[ast.LandStmt]:
        cur.advance()
        supports: Optional[tuple[str, ...]] = None
        destination: Optional[ast.ValueSyntax] = None

        if cur.peek().kind == "IDENT" and cur.peek().text == "both" and cur.peek(1).kind == "COMMA":
            cur.advance()
            supports = ("support.L", "support.R")
            cur.expect("COMMA", "expected ',' after 'both'")
            destination = self._value(cur)
        elif cur.peek().kind == "IDENT" and cur.peek().text == "support" and cur.peek(1).kind == "DOT":
            target = self._target(cur)
            if target is not None:
                supports = (target.raw,)
            cur.expect("COMMA", "expected ',' after support target")
            destination = self._value(cur)
        else:
            destination = self._value(cur)

        cur.expect("COMMA", "expected ',' before landing duration")
        duration, duration_span = self._duration(cur)
        cur.finish()
        if destination is None or duration is None or duration_span is None:
            return None
        return ast.LandStmt(supports, destination, duration, duration_span, line.span)

    def _parse_release(self, cur: _Cursor, line: SourceLine) -> Optional[ast.ReleaseStmt]:
        cur.advance()
        target = self._target(cur)
        cur.finish()
        if target is None:
            return None
        return ast.ReleaseStmt(target, line.span)
