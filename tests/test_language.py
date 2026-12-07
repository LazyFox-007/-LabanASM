from __future__ import annotations

import json
import unittest

from labanasm.semantics import (
    DirectionSpec,
    FacingSpec,
    direction_count,
    vector_cells,
)

from tests.support import BASE_INIT, action, compile_laban, errors, program


class DirectionModelTests(unittest.TestCase):
    def test_27_cells_and_26_orientations(self):
        self.assertEqual(direction_count(), 27)
        cells = vector_cells()
        self.assertEqual(len(cells), 26)
        self.assertEqual(len(set(cells)), 26)
        self.assertEqual(DirectionSpec("P", "mid").body_vector(), None)
        self.assertEqual(DirectionSpec("P", "low").body_vector(), (0, 0, -1))
        self.assertEqual(DirectionSpec("P", "high").body_vector(), (0, 0, 1))
        self.assertEqual(DirectionSpec("F", "mid").body_vector(), (0, 1, 0))
        self.assertEqual(DirectionSpec("FL", "low").body_vector(), (-1, 1, -1))

    def test_facing_rotates_body_frame(self):
        self.assertEqual(DirectionSpec("F", "mid").room_vector(FacingSpec("F")), (0, 1, 0))
        self.assertEqual(DirectionSpec("F", "mid").room_vector(FacingSpec("R")), (1, 0, 0))
        self.assertEqual(DirectionSpec("R", "mid").room_vector(FacingSpec("R")), (0, -1, 0))
        self.assertEqual(DirectionSpec("F", "mid").room_vector(FacingSpec("L")), (-1, 0, 0))
        self.assertIsNone(DirectionSpec("F", "mid").room_vector(FacingSpec(unknown=True)))


class SurfaceLanguageTests(unittest.TestCase):
    def test_comment_blank_lines_and_indentation(self):
        text = """

# leading comment
init:
    # a comment inside the block
    set support.L, P.mid
    set support.R, P.mid
    set arm.L, P.low
    set arm.R, P.low
    set facing, F

@0:
    move arm.L, F.mid, 1   # inline comment

"""
        comp = compile_laban(text)
        self.assertEqual(comp.status, "ok")
        self.assertEqual(len(comp.analysis.actions), 1)

    def test_decimal_duration_is_exact(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1.5"))
        self.assertEqual(comp.status, "ok")
        self.assertEqual(str(comp.execution.final_time), "3/2")
        self.assertEqual(action(comp, "a01").end.numerator, 3)
        self.assertEqual(action(comp, "a01").end.denominator, 2)

    def test_parse_error_has_source_span(self):
        comp = compile_laban(program("@0:\n    move arm.L F.mid 1"))
        self.assertIn("E_SYNTAX", errors(comp))
        diagnostic = next(d for d in comp.execution.diagnostics if d.severity == "error")
        self.assertGreaterEqual(diagnostic.span.line, 8)

    def test_unknown_statement_is_syntax_not_silent(self):
        comp = compile_laban(program("@0:\n    wiggle arm.L, F.mid, 1"))
        self.assertIn("E_SYNTAX_UNKNOWN_STATEMENT", errors(comp))

    def test_motion_ir_is_deterministic(self):
        text = program("@0:\n    move arm.L, F.mid, 2\n    move arm.R, B.mid, 2")
        a = compile_laban(text)
        b = compile_laban(text)
        self.assertEqual(
            json.dumps(a.motion_ir, sort_keys=True),
            json.dumps(b.motion_ir, sort_keys=True),
        )

    def test_motion_ir_has_explicit_constraints(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 2"))
        move = next(a for a in comp.motion_ir["actions"] if a["op"] == "MOVE")
        self.assertEqual(move["constraints"]["path"], "UNSPECIFIED")
        self.assertEqual(move["constraints"]["dynamics"], "UNSPECIFIED")
        self.assertEqual(move["constraints"]["child_segments"], ["forearm.L", "hand.L"])
        self.assertNotIn("waypoints", move)
        self.assertNotIn("trajectory", move)

    def test_init_facing_is_in_ir(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1"))
        self.assertEqual(comp.motion_ir["init"]["facing"]["direction"], "F")
        self.assertEqual(comp.motion_ir["init"]["facing"]["kind"], "FACING")

    def test_base_init_has_no_errors(self):
        comp = compile_laban(BASE_INIT + "\n@0:\n    hold arm.L, 1\n")
        self.assertEqual(comp.status, "ok")
        self.assertEqual(errors(comp), [])

    def test_ir_is_immutable_and_body_relative(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1"))
        move = comp.motion_ir["actions"][0]
        self.assertNotIn("status", move)
        self.assertNotIn("failure_code", move)
        self.assertIsNone(move["destination"]["vector_room"])
        self.assertEqual(comp.execution.final_state["arms"]["arm.L"]["vector_room"], [0, 1, 0])
        self.assertEqual(comp.motion_ir["status"], "valid")

    def test_runtime_error_does_not_change_motion_ir_status(self):
        comp = compile_laban(program("@0:\n    move support.L, P.low, 2"))
        self.assertEqual(comp.status, "invalid")
        self.assertEqual(comp.motion_ir["status"], "valid")
        self.assertNotIn("status", comp.motion_ir["actions"][0])

    def test_all_eight_facings_rotate_the_room_vector(self):
        expected = {
            "F": [0, 1, 0],
            "FR": [1, 1, 0],
            "R": [1, 0, 0],
            "BR": [1, -1, 0],
            "B": [0, -1, 0],
            "BL": [-1, -1, 0],
            "L": [-1, 0, 0],
            "FL": [-1, 1, 0],
        }
        for facing, room in expected.items():
            init = BASE_INIT.replace("set facing, F", f"set facing, {facing}")
            comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1", init=init))
            self.assertEqual(comp.status, "ok", facing)
            self.assertEqual(comp.execution.final_state["arms"]["arm.L"]["vector_room"], room, facing)


class EndBeforeStartTests(unittest.TestCase):
    def test_end_effect_precedes_start_at_same_tick(self):
        comp = compile_laban(
            program("@0:\n    move arm.L, F.mid, 1\n@1:\n    move arm.L, B.mid, 1 from F.mid")
        )
        self.assertEqual(comp.status, "ok")
        self.assertEqual(comp.execution.final_time, 2)
        self.assertEqual(comp.execution.final_state["arms"]["arm.L"]["spec"], "B.mid")
        events = comp.execution.events
        end_index = next(i for i, e in enumerate(events) if e["kind"] == "end" and e.get("action") == "a01")
        start_index = next(i for i, e in enumerate(events) if e["kind"] == "start" and e.get("action") == "a02")
        self.assertLess(end_index, start_index)


if __name__ == "__main__":
    unittest.main()
