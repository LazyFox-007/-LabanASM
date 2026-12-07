from __future__ import annotations

import unittest

from tests.support import (
    BASE_INIT,
    final,
    initial,
    phase_at,
    program,
    compile_laban,
    errors,
)


class PositiveExecutionTests(unittest.TestCase):
    def test_single_arm_transition(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 2"))
        self.assertEqual(comp.status, "ok")
        self.assertEqual(errors(comp), [])
        self.assertEqual(final(comp, "arm.L")["spec"], "F.mid")
        self.assertEqual(final(comp, "arm.R")["spec"], "P.low")
        self.assertEqual(final(comp, "arm.L")["vector_body"], [0, 1, 0])
        phase = phase_at(comp, 0)
        self.assertEqual(phase.active_ids, ("a01",))
        self.assertEqual(phase.state["body"]["level"], "mid")
        self.assertEqual(phase.transitions[0]["from"], "P.low")
        self.assertEqual(phase.transitions[0]["to"], "F.mid")
        self.assertEqual(phase.transitions[0]["path"], "UNSPECIFIED")

    def test_multiple_parts_parallel(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 2\n    move arm.R, B.mid, 2"))
        self.assertEqual(comp.status, "ok")
        self.assertEqual(final(comp, "arm.L")["spec"], "F.mid")
        self.assertEqual(final(comp, "arm.R")["spec"], "B.mid")
        self.assertEqual(phase_at(comp, 0).active_ids, ("a01", "a02"))
        self.assertEqual(comp.execution.final_time, 2)

    def test_squat_and_arms_parallel_then_air_then_land(self):
        text = program(
            """@0:
    move support.L, P.low, 2
    move support.R, P.low, 2
    move arm.L, F.mid, 2
    move arm.R, F.mid, 2

@2:
    air 1

@3:
    land P.low, 1
"""
        )
        comp = compile_laban(text)
        self.assertEqual(comp.status, "ok")
        self.assertEqual(comp.execution.final_time, 4)
        self.assertEqual(final(comp, "support.L")["spec"], "P.low")
        self.assertEqual(final(comp, "support.R")["spec"], "P.low")
        self.assertEqual(final(comp, "arm.L")["spec"], "F.mid")
        self.assertEqual(final(comp, "arm.R")["spec"], "F.mid")
        self.assertFalse(final(comp, "support.L")["origin"] == "default-init")
        self.assertFalse(comp.execution.final_state["body"]["airborne"])
        self.assertEqual(comp.execution.final_state["body"]["level"], "low")
        self.assertEqual(comp.execution.final_state["support_set"], ["support.L", "support.R"])
        self.assertEqual(
            comp.execution.final_state["body"]["center_of_gravity"]["height"], "UNSPECIFIED"
        )
        self.assertEqual(
            comp.execution.final_state["body"]["center_of_gravity"]["basis"], "NOT_DERIVED"
        )
        self.assertEqual(comp.execution.final_state["contacts"]["status"], "UNSPECIFIED")
        self.assertEqual(comp.execution.final_state["relations"]["status"], "UNSPECIFIED")
        self.assertEqual(comp.execution.final_state["dynamics"]["status"], "UNSPECIFIED")

        squat = phase_at(comp, 0)
        self.assertEqual(squat.state["body"]["level"], "TRANSITION")
        self.assertEqual(squat.active_ids, ("a01", "a02", "a03", "a04"))

        airborne = phase_at(comp, 2)
        self.assertTrue(airborne.state["body"]["airborne"])
        self.assertEqual(airborne.state["supports"]["support.L"]["kind"], "NONE")
        self.assertEqual(airborne.state["supports"]["support.R"]["kind"], "NONE")
        self.assertEqual(airborne.active_ids, ("a05",))

        landing = phase_at(comp, 3)
        self.assertEqual(landing.active_ids, ("a06",))
        self.assertEqual(landing.transitions[0]["kind"], "LAND")
        self.assertEqual(landing.transitions[0]["to"], "P.low")

    def test_air_and_recover_support(self):
        comp = compile_laban(program("@0:\n    air 1\n@1:\n    land P.low, 1"))
        self.assertEqual(comp.status, "ok")
        self.assertTrue(phase_at(comp, 0).state["body"]["airborne"])
        self.assertEqual(phase_at(comp, 1).active_ids, ("a02",))
        self.assertFalse(comp.execution.final_state["body"]["airborne"])
        self.assertEqual(final(comp, "support.L")["spec"], "P.low")
        self.assertEqual(final(comp, "support.L")["origin"], "action")

    def test_release_one_support(self):
        comp = compile_laban(program("@0:\n    release support.R"))
        self.assertEqual(comp.status, "ok")
        self.assertEqual(final(comp, "support.R")["kind"], "NONE")
        self.assertEqual(final(comp, "support.L")["kind"], "SUPPORT_LEVEL")
        self.assertFalse(comp.execution.final_state["body"]["airborne"])

    def test_release_one_foot_then_air_then_land(self):
        text = program(
            """@0:
    release support.R
@1:
    air 1
@2:
    land P.mid, 1
"""
        )
        comp = compile_laban(text)
        self.assertEqual(comp.status, "ok")
        self.assertTrue(phase_at(comp, 1).state["body"]["airborne"])
        self.assertFalse(comp.execution.final_state["body"]["airborne"])
        self.assertEqual(final(comp, "support.R")["spec"], "P.mid")

    def test_land_on_one_support(self):
        text = program("@0:\n    air 1\n@1:\n    land support.L, P.mid, 1")
        comp = compile_laban(text)
        self.assertEqual(comp.status, "ok")
        self.assertEqual(final(comp, "support.L")["spec"], "P.mid")
        self.assertEqual(final(comp, "support.R")["kind"], "NONE")
        self.assertFalse(comp.execution.final_state["body"]["airborne"])

    def test_facing_left_rotates_room_vector(self):
        init = BASE_INIT.replace("set facing, F", "set facing, L")
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1", init=init))
        self.assertEqual(comp.status, "ok")
        self.assertEqual(final(comp, "arm.L")["vector_body"], [0, 1, 0])
        self.assertEqual(final(comp, "arm.L")["vector_room"], [-1, 0, 0])

    def test_overlap_on_different_parts_is_allowed(self):
        text = program("@0:\n    move arm.L, F.mid, 3\n@1:\n    move arm.R, B.mid, 2")
        comp = compile_laban(text)
        self.assertEqual(comp.status, "ok")
        self.assertEqual(comp.execution.final_time, 3)
        self.assertEqual(final(comp, "arm.L")["spec"], "F.mid")
        self.assertEqual(final(comp, "arm.R")["spec"], "B.mid")
        self.assertEqual(len(comp.execution.timeline), 2)

    def test_hold_retains_previous_value(self):
        comp = compile_laban(program("@0:\n    hold arm.L, 2"))
        self.assertEqual(comp.status, "ok")
        self.assertEqual(final(comp, "arm.L")["spec"], "P.low")
        hold = comp.analysis.actions[0]
        self.assertEqual(hold.op, "HOLD")
        self.assertIsNone(hold.destination)
        self.assertEqual(hold.path, None)

    def test_any_start_is_permitted_but_not_concrete(self):
        init = BASE_INIT.replace("set arm.L, P.low", "set arm.L, ANY")
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1", init=init))
        self.assertEqual(comp.status, "ok")
        self.assertEqual(initial(comp, "arm.L")["kind"], "ANY")
        self.assertEqual(final(comp, "arm.L")["spec"], "F.mid")
        self.assertIn("start value is ANY (performer choice)", " ".join(
            note for phase in comp.execution.timeline for note in phase.notes
        ))

    def test_unknown_slot_is_reported_and_not_defaulted(self):
        init = """init:
    set support.L, P.mid
    set support.R, P.mid
    set arm.L, P.low
    set facing, F
"""
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1", init=init))
        self.assertEqual(comp.status, "ok")
        self.assertEqual(initial(comp, "arm.R")["kind"], "UNKNOWN")
        self.assertEqual(final(comp, "arm.R")["kind"], "UNKNOWN")
        self.assertIn("W_INITIAL_UNKNOWN", [d.code for d in comp.execution.diagnostics])
        self.assertIn("W_ENDS_UNKNOWN", [d.code for d in comp.execution.diagnostics])

    def test_path_and_child_segments_are_not_inferred(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 2"))
        move = comp.motion_ir["actions"][0]
        self.assertEqual(move["constraints"]["path"], "UNSPECIFIED")
        self.assertEqual(move["constraints"]["child_segments"], ["forearm.L", "hand.L"])
        unspecified = comp.execution.final_state["unspecified"]
        self.assertEqual(unspecified["child_segments"]["forearm.L"], "UNSPECIFIED")
        self.assertEqual(unspecified["child_segments"]["hand.L"], "UNSPECIFIED")
        self.assertNotIn("waypoints", move)
        self.assertNotIn("joint_angles", move)
        self.assertNotIn("trajectory", move)

    def test_staggered_support_level_transitions_converge(self):
        text = program(
            """@0:
    move support.L, P.low, 2
@1:
    move support.R, P.low, 2
"""
        )
        comp = compile_laban(text)
        self.assertEqual(comp.status, "ok")
        at_two = phase_at(comp, 2)
        self.assertEqual(at_two.state["body"]["level"], "TRANSITION")
        self.assertEqual(final(comp, "support.L")["spec"], "P.low")
        self.assertEqual(final(comp, "support.R")["spec"], "P.low")
        self.assertEqual(comp.execution.final_state["body"]["level"], "low")

    def test_decimal_duration_and_phase_boundary(self):
        comp = compile_laban(program("@0:\n    move arm.L, F.mid, 1.5"))
        self.assertEqual(comp.status, "ok")
        self.assertEqual(str(comp.execution.final_time), "3/2")
        self.assertIsNone(phase_at(comp, "3/2"))
        self.assertEqual(final(comp, "arm.L")["spec"], "F.mid")


if __name__ == "__main__":
    unittest.main()
