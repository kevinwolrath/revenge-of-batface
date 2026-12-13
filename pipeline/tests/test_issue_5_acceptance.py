import json,unittest
from pathlib import Path
class IssueFiveAcceptance(unittest.TestCase):
 def test_contract(self):self.assertEqual(set(json.loads((Path(__file__).parents[2]/'requirements/issue-5-frozen-acceptance.json').read_text())['requirements']),{f'REQ-{i:02d}' for i in range(29,39)})
if __name__=='__main__':unittest.main()
