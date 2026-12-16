"""Frozen repository-handover assertions; do not weaken to pass."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[2]


class RepositoryHandoverAcceptance(unittest.TestCase):
    def test_frozen_contract(self):
        data = json.loads((ROOT / "requirements/repository-handover-frozen-acceptance.json").read_text())
        self.assertEqual(set(data["requirements"]), {f"REQ-{number:02d}" for number in range(1, 11)})

    def test_standard_handover_files_exist(self):
        for relative in ("AGENTS.md", "CURRENT_STATE.md", "TECHNIQUE.md", "NEXT_TASK.md", "checkpoints/CURRENT.json", "archive/README.md"):
            self.assertTrue((ROOT / relative).is_file(), relative)

    def test_checkpoint_references_existing_workflow_files(self):
        data = json.loads((ROOT / "checkpoints/CURRENT.json").read_text())
        for relative in data["workflow_files"]:
            self.assertTrue((ROOT / relative).exists(), relative)

    def test_archive_and_active_inputs_are_preserved(self):
        for relative in ("archive/techniques", "archive/experiments", "archive/documentation", "archive/tickets", "sources", "character-canon/references"):
            self.assertTrue((ROOT / relative).is_dir(), relative)

    def test_checkpoint_distinguishes_result_states(self):
        data = json.loads((ROOT / "checkpoints/CURRENT.json").read_text())
        self.assertEqual(set(data["result_categories"]), {"approved", "provisional", "rejected", "experimental"})
        self.assertIn("CURRENT_STATE.md", (ROOT / "AGENTS.md").read_text())


if __name__ == "__main__":
    unittest.main()
