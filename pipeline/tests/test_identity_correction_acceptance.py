"""Frozen character-identity safety assertions for Issue #1. Do not weaken."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from pipeline import asset_pipeline

ROOT = Path(__file__).resolve().parents[2]


class IdentityCorrectionAcceptance(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((ROOT / "manifests/assets.json").read_text())
        self.coverage = json.loads((ROOT / "manifests/character-coverage.json").read_text())
        self.masters = json.loads((ROOT / "manifests/master-character-references.json").read_text())

    def test_contract_is_frozen_and_complete(self):
        contract = json.loads((ROOT / "requirements/identity-correction-frozen-acceptance.json").read_text())
        self.assertEqual(set(contract["requirements"]), {f"REQ-ID-{n:02d}" for n in range(1, 7)})

    def test_unverified_assets_cannot_enter_approved_animation_library(self):
        approved = asset_pipeline.approved_animation_assets(self.manifest, self.masters)
        self.assertTrue(all(asset["identity_status"] in {"verified", "user_approved"} for asset in approved))
        self.assertTrue(all(asset["master_reference_id"] for asset in approved))

    def test_rejected_assets_do_not_contribute_to_coverage(self):
        report = asset_pipeline.coverage_statistics(self.manifest, self.coverage, self.masters)
        self.assertEqual(report["hordak"]["approved_assets"], 0)
        self.assertEqual(report["hordak"]["rejected_assets"], 0)
        self.assertEqual(report["oracle-of-zalesia"]["rejected_assets"], 6)

    def test_oracle_footage_is_absent_from_hordak_catalogue(self):
        hordak_assets = [asset for asset in self.manifest["assets"] if asset["character_id"] == "hordak"]
        self.assertEqual(hordak_assets, [])
        self.assertTrue(all("oracle" not in asset["id"].lower() or asset["character_id"] != "hordak" for asset in self.manifest["assets"]))

    def test_ambiguous_identity_is_unverified(self):
        asset = next(asset for asset in self.manifest["assets"] if asset["character_id"] == "he-man")
        ambiguous = copy.deepcopy(asset)
        ambiguous["identity_status"] = "candidate"
        ambiguous["identity_evidence"] = [{"kind": "timestamp_only", "detail": "00:00:20"}]
        errors, _ = asset_pipeline.validate({"assets": [ambiguous]}, self.coverage, self.masters)
        self.assertIn(f"{ambiguous['id']}: candidate identity requires visual comparison evidence", errors)

    def test_invalidating_master_invalidates_dependents(self):
        masters = copy.deepcopy(self.masters)
        masters["masters"][0]["status"] = "rejected"
        errors, _ = asset_pipeline.validate(self.manifest, self.coverage, masters)
        dependent = next(asset for asset in self.manifest["assets"] if asset["master_reference_id"] == masters["masters"][0]["id"])
        self.assertIn(f"{dependent['id']}: master reference is not active", errors)


if __name__ == "__main__":
    unittest.main()
