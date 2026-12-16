# Current state — He-Man character library

## Objective and phase

Build a source-provenanced, reusable character-reference library from the two
local He-Man seasons.  The project is in **provisional extraction and QA**;
it is not approved for animation or corpus-scale indexing.

## Confirmed working result

The active pipeline runs FFmpeg/PySceneDetect, imgutils plus Grounding DINO,
SAM 2.1 tiny, DINOv2-small and SkyTNT anime-seg on real footage.  Qwen3-VL
reviews only shortlisted candidates.  The local provisional library is
source-derived, transparent-PNG output under `character-templates/` (ignored
from Git), with a current inventory and white-alpha QA contact sheet under
`outputs/issue-6-approved/`.

20 of 48 reference directories currently have at least one provisional
character result; 23 pending assets remain after the latest visual QA.  All
remain pending human/canon review.  The confirmed quality examples include
Battle Cat full body, He-Man full body, Skeletor front-three-quarter/full body,
King Grayskull full body, Two-Bad full body, and head references where their
alpha mattes are usable.

## Completed functionality

- `pipeline/approved_visual_pipeline.py` records source checksum, timecode,
  model IDs, detector boxes, SAM2/SkyTNT masks and DINOv2 vectors in SQLite.
- `pipeline/provisional_template_review.py` creates pending manifests,
  transparent PNG derivatives, view sheets and Qwen3-VL evidence.  It now also
  supports `--remove-slot` for a visual-QA revocation without altering source
  footage or supplied references.
- `outputs/issue-6-approved/provisional-library-white-contact.png` is the
  consolidated alpha-composited inspection artifact.  It is ignored output,
  not an approval record.

## Known defects and limitations

- Formal Issue #6 acceptance is not satisfied: labelled held-out fixtures,
  calibration and two-episode quality metrics are still absent.  REQ-42 and
  REQ-44 therefore prevent production-scale indexing.
- The shared regression suite currently has one pre-existing failure:
  `test_completed_episode_resumes_without_overwrite` raises `MemoryError`
  while hashing an episode in `pipeline/candidate_extraction.py`; the other 28
  tests passed in the latest run.
- Qwen3-VL identity conclusions are uncalibrated and may be `unclear`; they
  never establish canon identity.  Reference crops labelled `cringer` at
  S01E02@160 visually show armored Battle Cat, so no Cringer asset is claimed.
- White-alpha inspection invalidated several older candidate heads with opaque
  backgrounds, incomplete anatomy or unusable extraction; their slots were
  revoked rather than retained as assets.

## Assets, hardware and checkpoint

- Sources: `sources/season-01/`, `sources/season-02/` (immutable, ignored).
- Provisional outputs: `outputs/issue-6-approved/` and
  `character-templates/*/provisional/` (ignored).
- Reference inputs: `character-canon/references/`.
- Python environment: `models/visual-pipeline-py311`; CUDA is required by the
  primary pipeline.  Grounding DINO has no C++ acceleration on this host;
  SkyTNT ONNX uses CPU because its CUDA provider lacks cuDNN 9.
- Exact current checkpoint: `checkpoints/CURRENT.json`.

## Status meaning

`approved` is reserved for human/canon-approved assets.  `model_pending_review`
and `machine_generated_pending_review` are provisional only.  A missing slot is
an honest unavailable view, not an invitation to generate one.
