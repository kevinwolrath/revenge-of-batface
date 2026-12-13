"""Frozen real-footage acceptance assertions for Issue #3."""
import json
import unittest
from pathlib import Path
from pipeline import template_recovery

ROOT = Path(__file__).resolve().parents[2]

class IssueThreeAcceptance(unittest.TestCase):
    def test_contract_has_all_requirements(self):
        value=json.loads((ROOT/'requirements/issue-3-frozen-acceptance.json').read_text())
        self.assertEqual(set(value['requirements']), {f'REQ-{i:02d}' for i in range(1,17)})
    def test_discovers_actual_nonempty_manual_directories(self):
        found=template_recovery.discover_references(ROOT/'character-canon/references')
        self.assertIn('he-man', found); self.assertNotIn('battle-cat', found)
    def test_real_manual_seed_resolves_to_source_provenance(self):
        found=template_recovery.discover_references(ROOT/'character-canon/references')
        resolved=template_recovery.resolve_reference(found['he-man'][0], template_recovery.load_candidates())
        self.assertIsNotNone(resolved['source_path']); self.assertIsNotNone(resolved['timestamp_seconds'])
    def test_oracle_is_not_hordak(self):
        self.assertTrue(template_recovery.identity_allowed('hordak','hordak'))
        self.assertFalse(template_recovery.identity_allowed('hordak','oracle-of-zalesia'))
    def test_pending_records_are_not_approved(self):
        self.assertFalse(template_recovery.approved_for_canon({'approval_status':'pending'}))
        self.assertFalse(template_recovery.approved_for_canon({'approval_status':'rejected'}))
    def test_missing_views_are_explicit(self):
        self.assertEqual(set(template_recovery.VIEWS), {'front','left','right','back','front-left-three-quarter','front-right-three-quarter','rear-left-three-quarter','rear-right-three-quarter','head'})

if __name__ == '__main__': unittest.main()
