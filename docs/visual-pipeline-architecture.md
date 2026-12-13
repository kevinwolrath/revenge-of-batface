# Character visual pipeline — approved execution plan

Mandatory alongside root AGENTS.md and existing Issues #3–5. Established tools only for core vision capabilities. Tool choices below are initial benchmark selections, not claims of accuracy.

## Stage contracts
1. FFmpeg: inspect encoding, decode original frames with reproducible episode/timecode. VapourSynth only if inspection warrants IVTC/deinterlacing. Preserve original pixels and source checksums.
2. TransNetV2 (PySceneDetect alternative): shot boundaries; imagehash: held-frame deduplication. Adaptive sampling within shots, never fixed 30-second-only sampling. Record coverage.
3. deepghs imgutils person/head/face detectors plus Grounding DINO Swin-T for creatures and missed regions; OWLv2 alternative. Output instance boxes and detector evidence.
4. SAM 2.1 tiny/small: instance masks and within-shot tracking. Persist tracklet IDs, frame IDs, boxes, masks. SkyTNT anime-seg or ToonOut for shortlisted matte refinement; preserve outer linework and original pixels. SAM 3 optional only after resource/licence approval.
5. DINOv2 small/base: global and patch embeddings of masked instances and head/upper/lower regions. Benchmark CCIP and SigLIP 2 independently and fused. Partial queries retrieve parent instance and tracklet; recover best visible full body from tracklet. No whole-scene colour matching.
6. FAISS CPU with SQLite metadata (LanceDB alternative): persist versioned region vectors, tracklets, model/checkpoint, source checksum, preprocessing, provenance. Invalidate obsolete colour index; resume per episode/stage and reuse unchanged data. FiftyOne for review.
7. Qwen3-VL-4B quantized on shortlisted crops: independent identity corroboration, variant, left/right/front/rear/three-quarter/unclear, visible anatomy, obstruction. Benchmark Orient Anything and DWPose/RTMPose or X-Pose as complementary tools. Unknown or conflicting results remain review-only.
8. scikit-learn: calibrated classifier using labelled positives and hard negatives, similarity margins against other characters and track consistency. Separate training/calibration/test sets by shot. Uncalibrated scores explicitly labelled, never fabricated probabilities. Retain independent gates from #4 and quality targets from #5.
9. Export best available authentic views, transparent PNG plus original frame/mask, contact sheets, provenance and confidence. No invented views or anatomy, no automatic canon promotion.

## Execution sequence
- Read AGENTS.md, Issues #3–5, inspect existing source inventory and manual seeds. Preserve prior outputs as diagnostic baseline, not approved assets.
- Verify exact official model IDs, checkpoint sizes, licences, dependencies and local GPU compatibility. Record each tool selection in execution ticket before integration and actual inference evidence afterward. No heavyweight downloads or paid services without approval; continue unaffected work.
- Freeze real-footage evaluation fixtures and runnable assertions before implementation. Two representative episodes, He-Man, Skeletor, Cringer and a look-alike/variant negative such as Battle Cat. Use at least 20 positives and 20 hard negatives per representative character where available; disjoint seed/calibration/test shots. Record labels and provenance.
- Benchmark detection, masks, global and fragment retrieval on small subsets first. Compare actual models and select by measured quality. Run one GPU model at a time; unload between stages; preserve currently authorised hardware guard.
- Produce real contact sheets of isolated instances early. Evaluate precision >=85%, recall >=70% per representative character, top-20 precision, fragment top-10 hit rate, view accuracy, matte usability, runtime and peak resources. Additional diagnostic targets: fragment top-10 >=70%, front/side/rear accuracy >=85%, usable mattes >=80%. Report sample counts and failures. No empty-result loophole. Do not weaken prior assertions.
- If retrieval fails, investigate seed quality, detector recall, patch matching, tracklet association and prototype/linear classifiers on frozen embeddings. Benchmark approved alternatives; document new tool selection per AGENTS.md. No homemade recognition fallback.
- Scale to all 39 available episodes only after representative quality gates pass. Checkpoint/resume, report episode/shot coverage, generate per-character best-view sheets and missing-view reports. No animation until approved assets exist.

## Evidence
Ticket must contain exact model/version/checkpoint, official URL, licence, download size, rationale, invocation, actual inference output paths, metrics and resource measurements per stage. Include failures and corrective actions, diffs and test logs mapped to requirements. Do not claim success from imports, structural tests, populated sheets or empty results. Continue autonomously on reversible work; approval only for material deviations or restricted actions.
