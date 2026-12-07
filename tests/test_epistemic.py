from __future__ import annotations

import unittest

from tests.support import BASE_INIT, compile_laban, errors, final, initial, program


class EpistemicSemanticsTests(unittest.TestCase):
    def test_hold_and_none_have_different_effects(self):
        hold = compile_laban(program("@0:\n    hold support.L, 1"))
        release = compile_laban(program("@0:\n    release support.L"))
        self.assertEqual(hold.status, "ok")
        self.assertEqual(release.status, "ok")
        self.assertEqual(final(hold, "support.L")["kind"], "SUPPORT_LEVEL")
        self.assertEqual(final(hold, "support.L")["spec"], "P.mid")
        self.assertEqual(final(release, "support.L")["kind"], "NONE")
        self.assertNotEqual(initial(hold, "support.L")["kind"], final(release, "support.L")["kind"])

    def test_hold_none_is_a_distinct_error(self):
        text = """init:
    set support.L, NONE
    set support.R, P.mid
@0:
    hold support.L, 1
"""
        comp = compile_laban(text)
        self.assertIn("E_HOLD_NONE", errors(comp))
        self.assertNotIn("E_HOLD_UNKNOWN", errors(comp))

    def test_any_and_unknown_are_not_the_same_value(self):
        any_text = """init:
    set support.L, ANY
    set support.R, NONE
    set arm.L, P.low
    set arm.R, P.low
    set facing, F
@0:
    air 1
"""
        unknown_text = """init:
    set arm.L, P.low
    set arm.R, P.low
    set facing, F
@0:
    air 1
"""
        any_comp = compile_laban(any_text)
        unknown_comp = compile_laban(unknown_text)
        self.assertEqual(any_comp.status, "ok")
        self.assertEqual(any_comp.execution.guarantee, "MAY_VALID")
        self.assertIn("E_SUPPORT_UNKNOWN", errors(unknown_comp))
        self.assertNotEqual(initial(any_comp, "support.L")["kind"], initial(unknown_comp, "support.L")["kind"])

    def test_any_allows_a_move_from_an_unconstrained_start(self):
        init = BASE_INIT.replace("set arm.L, P.low", "set arm.L, ANY")
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1", init=init))
        self.assertEqual(comp.status, "ok")
        self.assertEqual(initial(comp, "arm.L")["kind"], "ANY")
        self.assertEqual(final(comp, "arm.L")["spec"], "F.mid")

    def test_unknown_transition_is_allowed_but_flagged(self):
        init = """init:
    set support.L, P.mid
    set support.R, P.mid
    set arm.L, P.low
    set facing, F
"""
        comp = compile_laban(program("@0:\n    move arm.R, F.mid, 1", init=init))
        self.assertEqual(comp.status, "ok")
        self.assertIn("W_TRANSITION_FROM_UNKNOWN", [d.code for d in comp.execution.diagnostics])
        self.assertEqual(final(comp, "arm.R")["spec"], "F.mid")

    def test_hold_any_is_retained_but_hold_unknown_fails(self):
        init = BASE_INIT.replace("set arm.L, P.low", "set arm.L, ANY")
        any_comp = compile_laban(program("@0:\n    hold arm.L, 1", init=init))
        unknown_comp = compile_laban("@0:\n    hold arm.L, 1\n")
        self.assertEqual(any_comp.status, "ok")
        self.assertIn("W_HOLD_ANY", [d.code for d in any_comp.execution.diagnostics])
        self.assertEqual(final(any_comp, "arm.L")["kind"], "ANY")
        self.assertIn("E_HOLD_UNKNOWN", errors(unknown_comp))

    def test_unspecified_is_derived_not_assigned(self):
        explicit = compile_laban("init:\n    set arm.L, UNSPECIFIED\n")
        derived = compile_laban(program("@0:\n    move arm.L, F.mid, 1"))
        self.assertIn("E_VALUE_UNSPECIFIED_IS_DERIVED", errors(explicit))
        move = derived.motion_ir["actions"][0]
        self.assertEqual(move["constraints"]["path"], "UNSPECIFIED")
        self.assertNotEqual(move["constraints"]["path"], "UNKNOWN")
        self.assertNotEqual(move["constraints"]["path"], "ANY")
        self.assertNotEqual(move["constraints"]["path"], "NONE")

    def test_none_is_explicit_absence_of_support(self):
        text = """init:
    set support.L, P.mid
    set support.R, NONE
    set arm.L, P.low
    set arm.R, P.low
    set facing, F
"""
        comp = compile_laban(text)
        self.assertEqual(comp.status, "ok")
        self.assertEqual(final(comp, "support.R")["kind"], "NONE")
        self.assertFalse(comp.execution.final_state["body"]["airborne"])

    def test_support_any_hold_is_may_valid(self):
        # This is the exact P0 case from the review: the support ANY domain
        # includes NONE, so HOLD is executable only for some choices.  It must
        # not be reported as an unqualified OK.
        text = """init:
    set support.L, ANY
    set support.R, P.mid
    set arm.L, P.low
    set arm.R, P.low
    set facing, F
@0:
    hold support.L, 1
"""
        comp = compile_laban(text)
        self.assertEqual(comp.status, "ok")
        self.assertEqual(comp.execution.guarantee, "MAY_VALID")
        self.assertEqual(comp.execution.action_states["a01"]["validity"], "MAY")
        self.assertIn("W_MAY_VALID", [d.code for d in comp.execution.diagnostics])
        self.assertIn("W_HOLD_ANY", [d.code for d in comp.execution.diagnostics])

    def test_any_limb_move_is_must_without_from_and_may_with_from(self):
        init = BASE_INIT.replace("set arm.L, P.low", "set arm.L, ANY")
        plain = compile_laban(program("@0:\n    move arm.L, F.mid, 1", init=init))
        constrained = compile_laban(program("@0:\n    move arm.L, F.mid, 1 from P.low", init=init))
        self.assertEqual(plain.execution.guarantee, "MUST_VALID")
        self.assertEqual(plain.execution.action_states["a01"]["validity"], "MUST")
        self.assertEqual(constrained.execution.guarantee, "MAY_VALID")
        self.assertEqual(constrained.execution.action_states["a01"]["validity"], "MAY")

    def test_unknown_is_reported_not_filled(self):
        init = """init:
    set support.L, P.mid
    set support.R, P.mid
    set arm.L, P.low
    set facing, F
"""
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1", init=init))
        self.assertEqual(comp.status, "ok")
        self.assertEqual(final(comp, "arm.R")["kind"], "UNKNOWN")
        self.assertIn("arm.R", comp.execution.final_state["unknown"])


if __name__ == "__main__":
    unittest.main()
