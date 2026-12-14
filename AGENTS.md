# Mandatory engineering rules for all agents

These rules apply to all repository work. Preserve existing ticket acceptance contracts, character-canon rules and current authorised hardware policy.

## Tool-first contract
- TOOL-01: Use the approved established toolchain below for each applicable capability. Custom code orchestrates tools, handles data, provenance, integration, caching and evaluation; it must not silently replace pretrained recognition, detection, segmentation or pose inference.
- TOOL-02: Before implementing a missing capability, research existing libraries/models using official documentation. Select and benchmark a suitable tool. Do not guess capabilities, invent algorithms as shortcuts, or substitute RGB statistics, crop aspect ratios, arbitrary confidence conversions, hardcoded identity names, stubs or mocks for real inference.
- TOOL-03: Record every newly selected tool in the relevant GitHub ticket before integrating it: capability gap, exact tool/model/checkpoint/version, official URL, licence, download size, expected resource usage, selection rationale and alternatives. After execution add actual invocation, inference evidence, measured quality/resource results and artifact paths. Record failures too.
- TOOL-04: Approved alternatives may be benchmarked autonomously. For an uncovered capability, select an established compatible tool and document it in the ticket; routine reversible integrations may proceed. Material architecture changes, unapproved heavyweight downloads, paid services, restrictive licences or changes to hardware limits require user approval. Continue unaffected work.
- TOOL-05: If a tool cannot perform a required capability, explicitly report the gap and seek a suitable tool; do not manufacture output or scores. Custom core algorithms require explicit architectural approval and evidence that established alternatives are unsuitable.
- TOOL-06: Pin dependencies/checkpoints and version indexes by model and preprocessing configuration. Verify actual inference, not merely imports or downloads.

## Approved initial architecture (benchmark on actual Western 2D animation)
| Capability | Primary | Approved alternatives |
|---|---|---|
| Decode | FFmpeg | VapourSynth if source inspection establishes cleanup is necessary |
| Shot detection | TransNetV2 | PySceneDetect |
| Held-frame deduplication | imagehash | |
| Character region detection | deepghs imgutils detectors | Grounding DINO Swin-T, OWLv2 |
| Instance masks and shot tracking | SAM 2.1 tiny/small initially | SAM 3 exemplar prompting subject to licence/resource approval |
| Identity and fragment retrieval | DINOv2 small/base global and patch embeddings | CCIP, SigLIP 2; benchmark complementary fusion |
| Matte refinement | SkyTNT anime-seg | ToonOut |
| Vector index | FAISS CPU | LanceDB |
| Review | FiftyOne | |
| View and anatomy | Qwen3-VL-4B quantized | Orient Anything, DWPose/RTMPose, X-Pose |
| Calibration | scikit-learn | |

Verify official model cards, versions, licences and resource requirements before installation. This table authorises evaluation, not unsupported claims of effectiveness or blanket download approval. Run one GPU model at a time, unload between stages, use the owner-authorised resource policy below. Prefer smaller checkpoints first.

## Pipeline
Inspect source encoding before optional IVTC/deinterlacing; retain original media and provenance. Detect shots, adaptively sample and deduplicate, detect instances, segment and track within shots. Index whole-instance and part/patch embeddings, parent instance and tracklet IDs, source timecodes and masks. Search across all episodes, expand partial matches through parent instances and tracklets. Use independent identity, variant, completeness, angle and mask quality gates. Use VLM/pose tools on shortlisted regions, not entire corpus. Preserve original pixels; no generative fill or fabricated views. Output best available authentic view sheets, not claimed orthographic model sheets. Unknown scores cannot pass mandatory gates; calibrated confidence requires labelled evidence. Keep pending candidates separate from approved canon.

## Test and delivery contract
Freeze runnable acceptance assertions before implementation. Never weaken them to pass. Use real footage, independent labelled positives/hard negatives and held-out evaluation. Benchmark two episodes first, including humanoid, look-alike and quadruped cases; preserve existing Issue #5 precision/recall targets and all prior requirements. Measure fragment retrieval, view accuracy, matte usability and resources. Do not scale to all episodes until representative recognition works. Inspect actual images, iterate autonomously, and report actual evidence mapped to requirements in tickets. No completion based on structural tests, empty outputs or populated slots alone. Preserve source media, manual references and existing functionality. No animation until suitable approved assets exist.

## Owner-authorised resource policy (supersedes previous custom guard requirements)
The project owner explicitly authorises removal of repository-imposed resource admission, throttling and termination guards, including the 2 GiB free VRAM, 80°C GPU and 30 GiB disk reserve thresholds. Remove enforcement in pipeline/resource_guard.py, pipeline/guarded_runner.py and all callers/configuration as applicable. Retain optional telemetry, ordinary error handling for actual OOM/disk exhaustion, checkpoint/resume and native OS, GPU driver and firmware protections. Do not modify native protections. Earlier ticket requirements to preserve the custom guard are superseded only for this resource policy; all visual quality and other acceptance requirements remain binding. Update guard-specific tests to reflect this explicitly authorised policy change, not to conceal defects. No further approval is needed for this removal.
