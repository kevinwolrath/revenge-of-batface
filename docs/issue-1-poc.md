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

Additional reviewed pulls are held in the local generated-asset directory and
recorded in `manifests/assets.json`: He-Man title frames at `00:00:21` and
`00:00:22`; Hordak hand/head/three-quarter/profile frames at `00:09:31`,
`00:09:33`, `00:09:39`, and `00:10:06`. These are original episode frames,
not reconstructions.

## Source discovery status

The deterministic inventory found 43 local source files: the 39 locally held
episode MKVs and the Episode 40 *Captured* CBR, plus repository source
metadata. Original production screenplays, model sheets/production artwork,
DVD bonus material, and transcripts (including SubsLikeScript copies) are not
present locally. They remain missing-source entries; no fan art, transcript,
or AI output has been promoted to an authoritative visual reference.

## Motion-study review

`outputs/issue-1/motion-studies/hordak-gesture-source-study.mp4` is a real
two-second, 48-frame, 24 fps, 1280×720 source-motion study extracted from
Episode 33 at `00:09:31`. Frame review confirms the Hordak design and
open-hand gesture remain stable. It **fails** the POC creative gate because
it retains the original web/cavern background and contains neither a neutral
backdrop nor He-Man interaction. It is retained as a reference-motion asset,
not claimed as the requested animation sample or 30-second sequence.

The filename's S02 ordering does not replace the episode-title provenance:
the Hordak audit follows *The Power of Grayskull* / Episode 33 as the source
of truth, then must cross-check Episode 39 *Awaken the Serpent*.

## Requirement evidence and known gaps

REQ-01, 02, 03, 04, 05, 07 and 08 now have executable starter evidence in
the frozen Issue #1 tests. The animation gate correctly remains **blocked**:
neither character has eight completed full-body views. This is an intentional
safety result, not a pass. REQ-06 cannot be honestly claimed until the source
audit and a real local animation run complete.

The local, ignored Wan2.1 VACE-1.3B runtime/checkpoint is installed for a
small reference-conditioned benchmark. Hardware is an RTX 4070 Laptop GPU
with 8,188 MiB VRAM. Tests must stay short, resumable and sequential; do not
download larger models or call paid APIs without approval.

## Local resource protection

Before every local generation run, execute `python pipeline/resource_guard.py
check`. It records RAM telemetry but does not gate a launch on RAM. It refuses
a launch below 2,048 MiB free VRAM, 30 GiB free disk, or at/above 80°C GPU temperature.
It targets GPU utilisation below 75%, CPU temperature below 85°C where
telemetry is available, and applies adaptive pauses for brief load spikes.
Keep one GPU job at a
time, cap CPU helper work at the reported `max_worker_cores`, and use
`pipeline/guarded_runner.py` for long jobs. It starts a Windows job below
normal priority, limits OMP/MKL workers to 50% of logical cores, writes local
JSONL telemetry and terminates the child if any limit is breached. The initial
VACE 1.3B run was stopped when live monitoring detected only 156 MiB free
VRAM; it did not create an output file.
