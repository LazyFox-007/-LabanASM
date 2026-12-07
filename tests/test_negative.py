from __future__ import annotations

import unittest

from tests.support import BASE_INIT, compile_laban, errors, final, has_error, program


class NegativeChecks(unittest.TestCase):
    def test_discontinuous_from_value(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 2 from B.high"))
        self.assertTrue(has_error(comp, "E_DISCONTINUITY"))
        diagnostic = next(d for d in comp.execution.diagnostics if d.code == "E_DISCONTINUITY")
        self.assertEqual(diagnostic.span.line, 9)
        self.assertIn("P.low", diagnostic.message)
        self.assertIn("B.high", diagnostic.message)

    def test_same_part_overlap(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 2\n@1:\n    move arm.L, B.mid, 1"))
        self.assertTrue(has_error(comp, "E_PART_OVERLAP"))
        self.assertTrue(comp.execution.static_blocked)

    def test_support_action_inside_air_interval_is_static_conflict(self):
        comp = compile_laban(program("@0:\n    air 2\n@1:\n    move support.L, P.low, 1"))
        self.assertTrue(has_error(comp, "E_SUPPORT_CONFLICT"))

    def test_move_support_after_air_without_land(self):
        comp = compile_laban(program("@0:\n    air 2\n@2:\n    move support.L, P.low, 1"))
        self.assertTrue(has_error(comp, "E_MOVE_NO_SUPPORT"))

    def test_air_with_unknown_support_is_not_treated_as_none(self):
        comp = compile_laban("@0:\n    air 1\n")
        self.assertTrue(has_error(comp, "E_SUPPORT_UNKNOWN"))
        self.assertFalse(has_error(comp, "E_ALREADY_AIRBORNE"))

    def test_air_with_any_support_is_may_valid(self):
        text = """init:
    set support.L, ANY
    set support.R, NONE
    set arm.L, P.low
    set arm.R, P.low
    set facing, F
@0:
    air 1
"""
        comp = compile_laban(text)
        self.assertEqual(comp.status, "ok")
        self.assertEqual(comp.execution.guarantee, "MAY_VALID")
        self.assertEqual(comp.execution.action_states["a01"]["validity"], "MAY")
        self.assertEqual(comp.execution.final_state["body"]["airborne"], True)

    def test_land_while_supported(self):
        comp = compile_laban(program("@0:\n    land P.low, 1"))
        self.assertTrue(has_error(comp, "E_LAND_WHILE_SUPPORTED"))

    def test_release_last_support(self):
        comp = compile_laban(program("@0:\n    release support.L\n    release support.R"))
        self.assertTrue(has_error(comp, "E_RELEASE_LAST_SUPPORT"))
        # 0.1.1 transaction: the successful first release is not committed
        # when the second release makes the event invalid.
        self.assertEqual(final(comp, "support.L")["spec"], "P.mid")
        self.assertEqual(final(comp, "support.R")["spec"], "P.mid")
        self.assertEqual(comp.execution.partial_state["supports"]["support.L"]["kind"], "NONE")
        self.assertEqual(comp.execution.action_states["a01"]["status"], "rolled_back")
        self.assertEqual(comp.execution.action_states["a02"]["status"], "failed")

    def test_hold_none_support(self):
        text = """init:
    set support.L, NONE
    set support.R, P.mid
@0:
    hold support.L, 1
"""
        comp = compile_laban(text)
        self.assertTrue(has_error(comp, "E_HOLD_NONE"))

    def test_hold_unknown_value(self):
        comp = compile_laban("@0:\n    hold arm.L, 1\n")
        self.assertTrue(has_error(comp, "E_HOLD_UNKNOWN"))

    def test_set_is_not_allowed_after_init(self):
        comp = compile_laban(program("@0:\n    set arm.L, F.mid"))
        self.assertTrue(has_error(comp, "E_SET_OUTSIDE_INIT"))

    def test_action_is_not_allowed_in_init(self):
        text = """init:
    move arm.L, F.mid, 1
"""
        comp = compile_laban(text)
        self.assertTrue(has_error(comp, "E_ACTION_IN_INIT"))

    def test_forearm_is_recognized_but_unsupported(self):
        comp = compile_laban(program("@0:\n    move forearm.L, F.mid, 1"))
        self.assertTrue(has_error(comp, "E_UNSUPPORTED_BODY_PART"))
        diagnostic = next(d for d in comp.execution.diagnostics if d.code == "E_UNSUPPORTED_BODY_PART")
        self.assertEqual(diagnostic.feature, "body-part-subdivision")

    def test_turn_is_recognized_but_unsupported(self):
        comp = compile_laban(program("@0:\n    turn F, 1"))
        self.assertTrue(has_error(comp, "E_UNSUPPORTED_SEMANTICS"))
        diagnostic = next(d for d in comp.execution.diagnostics if d.code == "E_UNSUPPORTED_SEMANTICS")
        self.assertEqual(diagnostic.feature, "body rotation / facing change")

    def test_support_translation_is_unsupported(self):
        comp = compile_laban(program("@0:\n    move support.L, F.low, 1"))
        self.assertTrue(has_error(comp, "E_UNSUPPORTED_SUPPORT_TRANSLATION"))

    def test_place_mid_has_no_limb_orientation(self):
        comp = compile_laban(program("@0:\n    move arm.L, P.mid, 1"))
        self.assertTrue(has_error(comp, "E_AMBIGUOUS_PLACE"))

    def test_none_cannot_be_a_limb_position(self):
        text = "init:\n    set arm.L, NONE\n"
        comp = compile_laban(text)
        self.assertTrue(has_error(comp, "E_VALUE_NONE_NOT_ALLOWED"))

    def test_unspecified_is_not_an_explicit_position(self):
        text = "init:\n    set arm.L, UNSPECIFIED\n"
        comp = compile_laban(text)
        self.assertTrue(has_error(comp, "E_VALUE_UNSPECIFIED_IS_DERIVED"))

    def test_any_cannot_be_a_move_destination(self):
        comp = compile_laban(program("@0:\n    move arm.L, ANY, 1"))
        self.assertTrue(has_error(comp, "E_DESTINATION_EPISTEMIC"))

    def test_horizontal_direction_requires_facing(self):
        init = """init:
    set support.L, P.mid
    set support.R, P.mid
    set arm.L, P.low
    set arm.R, P.low
"""
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1", init=init))
        self.assertTrue(has_error(comp, "E_FACING_UNKNOWN"))

    def test_facing_change_is_unsupported(self):
        comp = compile_laban(program("@0:\n    set facing, L"))
        self.assertTrue(has_error(comp, "E_UNSUPPORTED_FACING_CHANGE"))

    def test_time_order(self):
        comp = compile_laban(program("@2:\n    move arm.L, F.mid, 1\n@1:\n    move arm.R, B.mid, 1"))
        self.assertTrue(has_error(comp, "E_TIME_ORDER"))

    def test_duplicate_time_label(self):
        comp = compile_laban(program("@1:\n    move arm.L, F.mid, 1\n@1:\n    move arm.R, B.mid, 1"))
        self.assertTrue(has_error(comp, "E_DUPLICATE_TIME"))

    def test_zero_duration(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 0"))
        self.assertTrue(has_error(comp, "E_DURATION"))

    def test_missing_comma_is_syntax_error(self):
        comp = compile_laban(program("@0:\n    move arm.L F.mid 1"))
        self.assertIn("E_SYNTAX", errors(comp))

    def test_initial_support_level_conflict(self):
        text = """init:
    set support.L, P.low
    set support.R, P.mid
"""
        comp = compile_laban(text)
        self.assertTrue(has_error(comp, "E_UNSUPPORTED_ASYMMETRIC_SUPPORT"))

    def test_dynamic_support_level_conflict(self):
        comp = compile_laban(program("@0:\n    move support.L, P.low, 2"))
        self.assertTrue(has_error(comp, "E_UNSUPPORTED_ASYMMETRIC_SUPPORT"))
        self.assertEqual(comp.execution.final_time, 2)
        # 0.1.1: a failing event is rolled back.  The final state is the last
        # valid state, not the partially applied failing effects.
        self.assertEqual(final(comp, "support.L")["spec"], "P.mid")
        self.assertEqual(comp.execution.partial_state["supports"]["support.L"]["spec"], "P.low")
        self.assertEqual(comp.execution.action_states["a01"]["status"], "rolled_back")

    def test_air_while_already_airborne(self):
        text = """init:
    set support.L, NONE
    set support.R, NONE
    set arm.L, P.low
    set arm.R, P.low
    set facing, F
@0:
    air 1
"""
        comp = compile_laban(text)
        self.assertTrue(has_error(comp, "E_ALREADY_AIRBORNE"))

    def test_land_from_unknown_is_not_assumed_airborne(self):
        comp = compile_laban("@0:\n    land P.low, 1\n")
        self.assertTrue(has_error(comp, "E_SUPPORT_UNKNOWN"))

    def test_duplicate_facing(self):
        text = BASE_INIT + "    set facing, L\n@0:\n    hold arm.L, 1\n"
        comp = compile_laban(text)
        self.assertTrue(has_error(comp, "E_DUPLICATE_FACING"))

    def test_unknown_direction_value(self):
        comp = compile_laban(program("@0:\n    move arm.L, Q.mid, 1"))
        self.assertTrue(has_error(comp, "E_UNKNOWN_DIRECTION"))

    def test_level_is_required(self):
        comp = compile_laban(program("@0:\n    move arm.L, F, 1"))
        self.assertTrue(has_error(comp, "E_LEVEL_REQUIRED"))

    def test_unsupported_path_modifier_is_explicit(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1 via arc"))
        self.assertTrue(has_error(comp, "E_UNSUPPORTED_SEMANTICS"))
        diagnostic = next(d for d in comp.execution.diagnostics if d.code == "E_UNSUPPORTED_SEMANTICS")
        self.assertEqual(diagnostic.feature, "path shape")

    def test_unsupported_dynamics_modifier_is_explicit(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1 with strong"))
        self.assertTrue(has_error(comp, "E_UNSUPPORTED_SEMANTICS"))
        diagnostic = next(d for d in comp.execution.diagnostics if d.code == "E_UNSUPPORTED_SEMANTICS")
        self.assertEqual(diagnostic.feature, "dynamics / quality")

    def test_none_is_not_a_move_destination(self):
        comp = compile_laban(program("@0:\n    move arm.L, NONE, 1"))
        self.assertTrue(has_error(comp, "E_DESTINATION_NONE"))

    def test_hold_is_not_a_move_destination(self):
        comp = compile_laban(program("@0:\n    move arm.L, HOLD, 1"))
        self.assertTrue(has_error(comp, "E_USE_HOLD_STATEMENT"))

    def test_from_cannot_be_epistemic(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1 from ANY"))
        self.assertTrue(has_error(comp, "E_FROM_EPISTEMIC"))

    def test_facing_is_not_a_move_target(self):
        comp = compile_laban(program("@0:\n    move facing, L, 1"))
        self.assertTrue(has_error(comp, "E_ACTION_TARGET_FACING"))

    def test_hold_in_init(self):
        text = """init:
    set arm.L, HOLD
"""
        comp = compile_laban(text)
        self.assertTrue(has_error(comp, "E_HOLD_IN_INIT"))

    def test_duplicate_init_assignment(self):
        text = BASE_INIT + "    set arm.L, F.mid\n@0:\n    hold arm.L, 1\n"
        comp = compile_laban(text)
        self.assertTrue(has_error(comp, "E_DUPLICATE_INIT_ASSIGNMENT"))

    def test_initial_horizontal_pose_needs_facing(self):
        text = """init:
    set support.L, P.mid
    set support.R, P.mid
    set arm.L, F.mid
    set arm.R, P.low
@0:
    hold arm.L, 1
"""
        comp = compile_laban(text)
        self.assertTrue(has_error(comp, "E_FACING_UNKNOWN"))

    def test_release_absent_support(self):
        comp = compile_laban(program("@0:\n    release support.L\n@1:\n    release support.L"))
        self.assertTrue(has_error(comp, "E_RELEASE_NO_SUPPORT"))


if __name__ == "__main__":
    unittest.main()
