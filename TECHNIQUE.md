# Active technique — character extraction

## Execution order

1. Decode original MKV frames with FFmpeg and record ffprobe/source SHA-256.
2. Detect shots with PySceneDetect and choose source timecodes; use explicit
   timestamps for targeted exploration.
3. Propose character regions with `deepghs/anime_person_detection`
   `person_detect_v1.1_m` and Grounding DINO Swin-T prompts.  Proposal NMS
   only removes overlapping model proposals.
4. Make prompted instance masks with
   `facebook/sam2.1_hiera_tiny` checkpoint
   `7402e0d864fa82708a20fbd15bc84245c2f26dff0eb43a4b5b93452deb34be69`.
5. Generate masked DINOv2-small embeddings (`dinov2_vits14`) and persist them
   with source timecode, mask and parent-region metadata in SQLite.
6. Run SkyTNT anime-seg `isnetis.onnx`
   `f15622d853e8260172812b657053460e20806f04b9e05147d49af7bed31a6e99` for
   a second matte.  Its ONNX `mask` output is already a probability map;
   applying sigmoid a second time is a rejected historical defect.
7. On a shortlist only, use local 4-bit NF4 `Qwen/Qwen3-VL-4B-Instruct` to
   assess visible design, angle, anatomy and isolation.  Preserve raw output.
8. Inspect each shortlisted PNG on a white alpha composite; fill only authentic
   available views with `pipeline/provisional_template_review.py`.

## Environment and commands

Use `models/visual-pipeline-py311/Scripts/python.exe`.

```powershell
models/visual-pipeline-py311/Scripts/python.exe pipeline/approved_visual_pipeline.py \
  "sources/season-01/He-Man and the Masters of the Universe S01E03 The Beginning (3).mkv" \
  --output outputs/issue-6-approved/e03-search --timestamps 940 980

models/visual-pipeline-py311/Scripts/python.exe pipeline/provisional_template_review.py \
  he-man "outputs/.../t00980.000-r01-sam2-isolated.png" \
  --provisional-slot full_body --override-reason "white-alpha inspection evidence"
```

Revoke a failed provisional result with:

```powershell
models/visual-pipeline-py311/Scripts/python.exe pipeline/provisional_template_review.py \
  character-name --remove-slot head
```

## Inputs and outputs

- Inputs are MKVs in `sources/`, supplied PNG reference crops in
  `character-canon/references/`, and pinned local checkpoints in `models/`.
- Candidate crops/masks/evidence/SQLite are ignored under
  `outputs/issue-6-approved/`.
- A provisional manifest and composite sheet live at
  `character-templates/<character>/provisional/`; it records source asset,
  SHA-256, Qwen raw response, and pending status.

## Quality control and limitations

Never accept the inspector's transparent-PNG preview alone: build a white-alpha
composite before judging retained background, holes, clipped anatomy and view.
Reject opaque backgrounds, non-subject fragments, clipped bodies claimed as
views, poor isolation, or contradictory identity.  Do not infer a missing
front/rear/side.  Qwen review is corroboration only; no calibrated identity
confidence currently exists.  Formal benchmark work needs independent labelled
positives/hard negatives and held-out shots before corpus-scale processing.
