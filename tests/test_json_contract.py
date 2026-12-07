from __future__ import annotations

import json
import unittest
from pathlib import Path

from labanasm.compiler import compile_text
from labanasm.machine import execution_to_dict

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "docs" / "schema"


class JsonContractTests(unittest.TestCase):
    def test_schemas_parse_and_match_top_level_shape(self):
        motion_schema = json.loads((SCHEMA / "motionir.schema.json").read_text(encoding="utf-8"))
        execution_schema = json.loads((SCHEMA / "execution.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(motion_schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(execution_schema["$schema"], "https://json-schema.org/draft/2020-12/schema")

        comp = compile_text(
            """init:
    set support.L, P.mid
    set support.R, P.mid
    set arm.L, P.low
    set arm.R, P.low
    set facing, F
@0:
    move arm.L, F.mid, 1
""",
            "<schema-test>",
        )
        payload = execution_to_dict(comp.execution)
        for key in motion_schema["required"]:
            self.assertIn(key, comp.motion_ir)
        for key in execution_schema["required"]:
            self.assertIn(key, payload)
        self.assertNotIn("status", comp.motion_ir["actions"][0])
        self.assertIsNone(comp.motion_ir["actions"][0]["destination"]["vector_room"])


if __name__ == "__main__":
    unittest.main()
