"""Safety contract for local media jobs; independent from frozen Issue #1 tests."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ResourceGuardTests(unittest.TestCase):
    def test_report_has_required_limits_and_machine_metrics(self):
        result = subprocess.run(
            [sys.executable, "pipeline/resource_guard.py", "report"],
            cwd=ROOT, capture_output=True, text=True,
        )
        self.assertIn(result.returncode, (0, 2), result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["limits"]["min_free_vram_mib"], 2048)
        self.assertEqual(report["limits"]["min_free_disk_gib"], 30)
        self.assertEqual(report["limits"]["min_free_ram_fraction"], 0.10)
        self.assertEqual(report["limits"]["min_free_ram_gib"], 2)
        self.assertEqual(report["limits"]["max_gpu_temperature_c"], 80)
        self.assertEqual(report["limits"]["target_max_gpu_utilisation_percent"], 75)
        self.assertEqual(report["limits"]["max_cpu_temperature_c"], 85)
        self.assertGreater(report["machine"]["logical_cores"], 0)
        self.assertGreater(report["machine"]["disk_free_gib"], 0)

    def test_guarded_runner_exposes_a_runnable_cli(self):
        result = subprocess.run(
            [sys.executable, "pipeline/guarded_runner.py", "--help"],
            cwd=ROOT, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("below-normal", result.stdout)


if __name__ == "__main__":
    unittest.main()
