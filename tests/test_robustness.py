from __future__ import annotations

import random
import string
import unittest

from labanasm.compiler import compile_text


class ParserRobustnessTests(unittest.TestCase):
    def test_random_ascii_smoke_never_raises_uncaught(self):
        # This is a smoke test for parser/checker crashes, not a completeness
        # proof and not a grammar conformance test.
        rng = random.Random(20260712)
        alphabet = string.ascii_letters + string.digits + " @:,.=#_-/\n\t"
        for index in range(500):
            length = rng.randint(0, 160)
            text = "".join(rng.choice(alphabet) for _ in range(length))
            try:
                compile_text(text, f"<fuzz:{index}>")
            except Exception as exc:  # pragma: no cover - failure path
                self.fail(f"uncaught {type(exc).__name__} for fuzz case {index}: {text!r}: {exc}")


if __name__ == "__main__":
    unittest.main()
