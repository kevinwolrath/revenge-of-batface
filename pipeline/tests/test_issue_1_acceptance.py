"""Frozen Issue #1 acceptance assertions. Do not weaken these tests."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLI = [sys.executable, str(ROOT / "pipeline" / "asset_pipeline.py")]


def run(*args):
    return subprocess.run(CLI + list(args), cwd=ROOT, capture_output=True, text=True)


class IssueOneAcceptance(unittest.TestCase):
    def test_frozen_contract_has_all_requirements(self):
        contract = json.loads((ROOT / "requirements/issue-1-frozen-acceptance.json").read_text())
        self.assertEqual(set(contract["requirements"]), {f"REQ-{n:02d}" for n in range(1, 9)})

    def test_source_inventory_is_reproducible_and_has_checksums(self):
        first = run("inventory", "--output", "outputs/issue-1/source-inventory.json")
        second = run("inventory", "--output", "outputs/issue-1/source-inventory-repeat.json")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        left = json.loads((ROOT / "outputs/issue-1/source-inventory.json").read_text())
        right = json.loads((ROOT / "outputs/issue-1/source-inventory-repeat.json").read_text())
        self.assertEqual(left["sources"], right["sources"])
        self.assertTrue(any(x["kind"] == "episode" for x in left["sources"]))
        self.assertTrue(all(x["sha256"] for x in left["sources"]))

    def test_manifest_and_coverage_validate(self):
        result = run("validate", "--manifest", "manifests/assets.json", "--coverage", "manifests/character-coverage.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report["valid"])
        self.assertIn("he-man", report["characters"])
        self.assertIn("hordak", report["characters"])

    def test_catalogue_needs_no_animation_model(self):
        result = run("catalogue", "--manifest", "manifests/assets.json", "--coverage", "manifests/character-coverage.json", "--output", "outputs/issue-1/catalogue.svg")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((ROOT / "outputs/issue-1/catalogue.svg").exists())

    def test_animation_gate_does_not_pass_missing_views(self):
        result = run("animation-gate", "--manifest", "manifests/assets.json", "--coverage", "manifests/character-coverage.json")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("blocked", result.stdout.lower())

if __name__ == "__main__":
    unittest.main()
