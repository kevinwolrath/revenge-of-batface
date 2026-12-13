import json,unittest
from pathlib import Path
class IssueSixAcceptance(unittest.TestCase):
 def test_contract(self):self.assertEqual(set(json.loads((Path(__file__).parents[2]/'requirements/issue-6-frozen-acceptance.json').read_text())['requirements']),{f'REQ-{i:02d}' for i in range(39,46)})
if __name__=='__main__':unittest.main()
