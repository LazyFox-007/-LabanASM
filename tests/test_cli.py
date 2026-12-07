from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "vertical_slice.laba"


class CliTests(unittest.TestCase):
    def run_cli(self, *args: str):
        return subprocess.run(
            [sys.executable, "-m", "labanasm", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=30,
        )

    def test_check_ok(self):
        result = self.run_cli("check", str(EXAMPLE))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("OK (MUST_VALID):", result.stdout)
        self.assertIn("6 actions", result.stdout)

    def test_run_human_report(self):
        result = self.run_cli("run", str(EXAMPLE))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Semantic state timeline", result.stdout)
        self.assertIn("Final state @4", result.stdout)
        self.assertIn("airborne=True", result.stdout)
        self.assertIn("UNSPECIFIED", result.stdout)

    def test_run_json(self):
        result = self.run_cli("run", str(EXAMPLE), "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["motion_ir"]["status"], "valid")
        self.assertEqual(payload["execution"]["status"], "ok")
        self.assertEqual(len(payload["execution"]["timeline"]), 3)

    def test_ir_command(self):
        result = self.run_cli("ir", str(EXAMPLE))
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["format"], "labanasm.motionir/0.1")
        self.assertEqual(len(payload["actions"]), 6)

    def test_invalid_returns_nonzero(self):
        result = self.run_cli("check", str(ROOT / "examples" / "invalid_overlap.laba"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("E_PART_OVERLAP", result.stderr)


if __name__ == "__main__":
    unittest.main()
