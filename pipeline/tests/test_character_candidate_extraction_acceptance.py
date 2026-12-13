"""Frozen acceptance assertions for manual character-candidate extraction."""
import json
import tempfile
import unittest
from pathlib import Path

from pipeline import candidate_extraction

ROOT = Path(__file__).resolve().parents[2]


class CharacterCandidateExtractionAcceptance(unittest.TestCase):
    def test_contract_is_frozen_and_complete(self):
        data = json.loads((ROOT / "requirements/character-candidate-extraction-frozen-acceptance.json").read_text())
        self.assertEqual(set(data["requirements"]), {f"REQ-{n:02d}" for n in range(1, 9)})

    def test_inventory_covers_every_local_episode(self):
        episodes = candidate_extraction.discover_episodes(ROOT / "sources")
        self.assertGreaterEqual(len(episodes), 39)
        self.assertTrue(all(item["checksum"] and item["episode_id"] for item in episodes))

    def test_candidate_output_is_flat_and_provenanced(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "outputs") as temporary:
            work = Path(temporary)
            output = work / "character-candidates"
            manifest = work / "manifest.json"
            episode = candidate_extraction.discover_episodes(ROOT / "sources")[0]
            result = candidate_extraction.process_episode(episode, output, manifest, sample_seconds=600, max_frames=1)
            self.assertEqual(result["status"], "completed")
            data = json.loads(manifest.read_text())
            self.assertTrue(data["candidates"])
            for candidate in data["candidates"]:
                self.assertEqual(Path(candidate["path"]).parent, Path("outputs/character-candidates"))
                self.assertNotIn("character_id", candidate)
                self.assertTrue(candidate["source_checksum"])
                self.assertEqual(set(candidate["crop"]), {"x", "y", "width", "height"})
            self.assertFalse(any(path.is_dir() for path in output.iterdir()))

    def test_completed_episode_resumes_without_overwrite(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "outputs") as temporary:
            work = Path(temporary)
            episode = candidate_extraction.discover_episodes(ROOT / "sources")[0]
            first = candidate_extraction.process_episode(episode, work / "character-candidates", work / "manifest.json", sample_seconds=600, max_frames=1)
            second = candidate_extraction.process_episode(episode, work / "character-candidates", work / "manifest.json", sample_seconds=600, max_frames=1)
            self.assertEqual(first["status"], "completed")
            self.assertEqual(second["status"], "skipped_completed")

    def test_near_duplicate_suppression_is_real_pixel_comparison(self):
        self.assertTrue(candidate_extraction.is_near_duplicate(0, [1], threshold=5))
        # 63 differs in six bits, which is outside the frozen five-bit threshold.
        self.assertFalse(candidate_extraction.is_near_duplicate(63, [0], threshold=5))


if __name__ == "__main__":
    unittest.main()
