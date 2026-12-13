# Pipeline

Reserved for future indexing, extraction, curation and assembly code.
## Anonymous character-candidate extraction

`candidate_extraction.py` samples the locally available original series and
writes anonymous, source-pixel crops directly to `outputs/character-candidates/`.
It performs no identity recognition, reconstruction, enhancement, or restyling.
The companion manifest preserves episode, timestamp, crop coordinates and source
checksum so a human can sort candidates later.

Run the complete resumable job below normal priority and with live laptop safety
cut-offs:

```powershell
python pipeline/resource_guard.py check
python pipeline/guarded_runner.py --log outputs/character-candidate-telemetry.jsonl -- python pipeline/candidate_extraction.py --sample-seconds 20
```

It records every episode as `completed`, `skipped_completed`, or `failed` in
`outputs/character-candidates-manifest.json`. A rerun skips completed episodes
with the same source checksum and refuses to overwrite an existing candidate.
