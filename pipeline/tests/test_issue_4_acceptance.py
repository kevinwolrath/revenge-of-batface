import json, unittest
from pathlib import Path
from pipeline import visual_index
ROOT=Path(__file__).resolve().parents[2]
class IssueFourAcceptance(unittest.TestCase):
 def test_contract(self): self.assertEqual(set(json.loads((ROOT/'requirements/issue-4-frozen-acceptance.json').read_text())['requirements']),{f'REQ-{i:02d}' for i in range(17,29)})
 def test_quality_gates_independent(self):
  self.assertFalse(visual_index.qualifies({'identity':99,'completeness':89,'angle':99,'isolation':99,'overall':99},'full'))
  self.assertFalse(visual_index.qualifies({'identity':99,'completeness':99,'angle':99,'isolation':99,'overall':84},'full'))
 def test_head_gate(self): self.assertFalse(visual_index.qualifies({'identity':99,'completeness':99,'angle':99,'isolation':99,'overall':99,'head_visible':False},'head'))
 def test_no_fake_confidence(self): self.assertEqual(visual_index.confidence_label(), 'estimated visual similarity; not calibrated probability')
 def test_two_season_inventory(self): self.assertGreaterEqual(len(visual_index.episodes()),39)
if __name__=='__main__': unittest.main()
