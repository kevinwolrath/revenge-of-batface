# Issue #1 source-first POC

The pipeline has intentionally started with genuine episode frames, not a
cross-incarnation Hordak substitute or an AI reconstruction.  Generated files
remain ignored under `extracted/` and `outputs/`; manifests and code are the
versioned evidence.

## Reproduce

```powershell
python pipeline/asset_pipeline.py inventory --output outputs/issue-1/source-inventory.json
python pipeline/asset_pipeline.py extract --manifest manifests/assets.json
python pipeline/asset_pipeline.py validate --manifest manifests/assets.json --coverage manifests/character-coverage.json
python pipeline/asset_pipeline.py sheet --manifest manifests/assets.json --coverage manifests/character-coverage.json --character he-man --output outputs/issue-1/reference-sheets/he-man.svg
python pipeline/asset_pipeline.py sheet --manifest manifests/assets.json --coverage manifests/character-coverage.json --character hordak --output outputs/issue-1/reference-sheets/hordak.svg
python pipeline/asset_pipeline.py catalogue --manifest manifests/assets.json --coverage manifests/character-coverage.json --output outputs/issue-1/catalogue.svg
python -m unittest pipeline.tests.test_issue_1_acceptance
```

## Reviewed initial evidence

| Character | Source | Frame | Status |
| --- | --- | --- | --- |
| He-Man | S01E01 *The Beginning (1)* | 00:00:20 | extracted full-body title-sequence pose |
| Hordak | *The Power of Grayskull* (Episode 33) | 00:10:00 | extracted front/gesture flashback pose |
| Hordak | *The Power of Grayskull* (Episode 33) | 00:13:00 | extracted rear cloak pose |

The filename's S02 ordering does not replace the episode-title provenance:
the Hordak audit follows *The Power of Grayskull* / Episode 33 as the source
of truth, then must cross-check Episode 39 *Awaken the Serpent*.

## Requirement evidence and known gaps

REQ-01, 02, 03, 04, 05, 07 and 08 now have executable starter evidence in
the frozen Issue #1 tests. The animation gate correctly remains **blocked**:
neither character has eight completed full-body views. This is an intentional
safety result, not a pass. REQ-06 cannot be honestly claimed until the source
audit and a real local animation run complete.

No local model weights are installed. Hardware is an RTX 4070 Laptop GPU with
8,188 MiB VRAM. The next model evaluation should run short, resumable,
reference-conditioned tests sequentially; do not download or call paid APIs
without approval.
