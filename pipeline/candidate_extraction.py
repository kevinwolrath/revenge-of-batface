#!/usr/bin/env python3
"""Low-resource, non-generative visual-subject candidate extraction.

This module deliberately produces anonymous crops.  It makes no character
identity claim and never modifies source media.  It is intended for a person
to sort after review, not as a character recogniser.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import deque
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_RELATIVE = Path("outputs/character-candidates")
SCHEMA = "character-candidates/v1"


def checksum(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def episode_id(path):
    match = re.search(r"S(\d{2})E(\d{2})", path.name, re.I)
    if not match:
        raise ValueError(f"episode number not found in {path.name}")
    return f"s{match.group(1)}e{match.group(2)}"


def discover_episodes(source_root):
    """Return every local series episode with immutable-source provenance."""
    result = []
    for path in sorted(Path(source_root).rglob("*.mkv")):
        if path.name.startswith("."):
            continue
        result.append({"episode_id": episode_id(path), "source_path": str(path.relative_to(ROOT)).replace("\\", "/"), "checksum": checksum(path)})
    return result


def duration_seconds(path):
    output = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)], text=True).strip()
    return float(output)


def decode_frame(path, timestamp):
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{timestamp:.3f}", "-i", str(path), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "pipe:1"]
    raw = subprocess.check_output(command)
    from io import BytesIO
    return Image.open(BytesIO(raw)).convert("RGB")


def _components(mask, width, height):
    seen, result = set(), []
    for start in range(width * height):
        if not mask[start] or start in seen:
            continue
        queue, seen = deque([start]), seen | {start}
        left = right = start % width
        top = bottom = start // width
        count = 0
        while queue:
            current = queue.popleft(); x, y = current % width, current // width; count += 1
            left, right, top, bottom = min(left, x), max(right, x), min(top, y), max(bottom, y)
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                neighbour = ny * width + nx
                if 0 <= nx < width and 0 <= ny < height and mask[neighbour] and neighbour not in seen:
                    seen.add(neighbour); queue.append(neighbour)
        if count >= 3:
            result.append((left, top, right + 1, bottom + 1, count))
    return result


def detect_visual_subjects(image):
    """Find visually dense, separated regions using a lightweight edge grid.

    The detection is intentionally conservative and can return the whole frame
    when a clean separation is unavailable.  Cropping retains original pixels.
    """
    width, height = image.size
    scale = max(1, min(width, height) // 120)
    small = image.resize((max(1, width // scale), max(1, height // scale))).convert("L")
    edges = small.filter(ImageFilter.FIND_EDGES)
    tile = 6
    grid_w, grid_h = max(1, small.width // tile), max(1, small.height // tile)
    pixels = edges.load(); mask = []
    for gy in range(grid_h):
        for gx in range(grid_w):
            values = [pixels[x, y] for y in range(gy * tile, min((gy + 1) * tile, small.height)) for x in range(gx * tile, min((gx + 1) * tile, small.width))]
            mask.append(sum(values) / max(1, len(values)) >= 35)
    boxes = []
    for left, top, right, bottom, count in _components(mask, grid_w, grid_h):
        x0, y0 = max(0, (left * tile - tile) * scale), max(0, (top * tile - tile) * scale)
        x1, y1 = min(width, (right * tile + tile) * scale), min(height, (bottom * tile + tile) * scale)
        if (x1 - x0) * (y1 - y0) >= width * height * 0.012:
            boxes.append((x0, y0, x1, y1, count))
    boxes.sort(key=lambda box: (box[4], (box[2] - box[0]) * (box[3] - box[1])), reverse=True)
    selected = []
    for box in boxes:
        x0, y0, x1, y1, _ = box
        if any(_iou((x0, y0, x1, y1), prior) > 0.55 for prior in selected):
            continue
        selected.append((x0, y0, x1, y1))
        if len(selected) == 3:
            break
    return selected or [(0, 0, width, height)]


def _iou(a, b):
    left, top = max(a[0], b[0]), max(a[1], b[1]); right, bottom = min(a[2], b[2]), min(a[3], b[3])
    overlap = max(0, right - left) * max(0, bottom - top)
    return overlap / max(1, (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - overlap)


def perceptual_hash(image):
    values = list(image.convert("L").resize((8, 8), Image.Resampling.LANCZOS).getdata())
    average = sum(values) / len(values)
    return sum((1 << index) for index, value in enumerate(values) if value >= average)


def is_near_duplicate(value, prior, threshold=5):
    return any((value ^ other).bit_count() <= threshold for other in prior)


def load_manifest(path):
    if not path.exists():
        return {"schema": SCHEMA, "episodes": {}, "candidates": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save_manifest(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def manifest_path_for(output_directory, name):
    # The production contract has one canonical candidate directory.  Tests may
    # supply a temporary physical directory, but their manifest still models the
    # production location rather than creating a second library layout.
    if output_directory.resolve() != (ROOT / OUTPUT_RELATIVE).resolve():
        return str(OUTPUT_RELATIVE / name).replace("\\", "/")
    return str(OUTPUT_RELATIVE / name).replace("\\", "/")


def reconcile_existing_candidates(data, episode, output_directory):
    """Adopt only deterministic files left by cancellation before a checkpoint."""
    # A prior interrupted checkpoint can contain a record without a path.  Its
    # deterministic file name is the authoritative recovery source.
    data["candidates"] = [item for item in data["candidates"] if item.get("path")]
    known = {item["path"] for item in data["candidates"]}
    pattern = re.compile(rf"^{re.escape(episode['episode_id'])}_t(\d+\.\d+)_c\d+_x(\d+)_y(\d+)_w(\d+)_h(\d+)\.png$")
    adopted = 0
    for path in output_directory.glob(f"{episode['episode_id']}_*.png"):
        rel = manifest_path_for(output_directory, path.name)
        if rel in known:
            continue
        match = pattern.match(path.name)
        if not match:
            continue
        timestamp, x, y, width, height = match.groups()
        with Image.open(path) as image:
            fingerprint = perceptual_hash(image)
        data["candidates"].append({"path": rel, "episode_id": episode["episode_id"], "timestamp_seconds": float(timestamp), "crop": {"x": int(x), "y": int(y), "width": int(width), "height": int(height)}, "source_path": episode["source_path"], "source_checksum": episode["checksum"], "perceptual_hash": fingerprint, "identity_status": "candidate"})
        known.add(rel); adopted += 1
    return adopted


def process_episode(episode, output_directory, manifest_path, sample_seconds=10, max_frames=None):
    """Process one episode once; completed status makes a rerun a no-op."""
    output_directory, manifest_path = Path(output_directory), Path(manifest_path)
    data = load_manifest(manifest_path)
    output_directory.mkdir(parents=True, exist_ok=True)
    adopted = reconcile_existing_candidates(data, episode, output_directory)
    previous = data["episodes"].get(episode["episode_id"])
    if previous and previous.get("status") == "completed" and previous.get("source_checksum") == episode["checksum"]:
        if adopted:
            save_manifest(manifest_path, data)
        return {"status": "skipped_completed", "episode_id": episode["episode_id"]}
    source = ROOT / episode["source_path"]
    prior_hashes = [item["perceptual_hash"] for item in data["candidates"]]
    created, failures = 0, []
    try:
        limit = duration_seconds(source)
        timestamps = list(range(0, max(1, int(limit)), max(1, int(sample_seconds))))
        if max_frames is not None:
            timestamps = timestamps[:max_frames]
        for frame_index, timestamp in enumerate(timestamps):
            try:
                frame = decode_frame(source, timestamp)
                for subject_index, (x0, y0, x1, y1) in enumerate(detect_visual_subjects(frame), start=1):
                    crop = frame.crop((x0, y0, x1, y1))
                    fingerprint = perceptual_hash(crop)
                    if is_near_duplicate(fingerprint, prior_hashes):
                        continue
                    name = f"{episode['episode_id']}_t{timestamp:07.3f}_c{subject_index:02d}_x{x0:04d}_y{y0:04d}_w{x1-x0:04d}_h{y1-y0:04d}.png"
                    target = output_directory / name
                    record = {"path": manifest_path_for(output_directory, name), "episode_id": episode["episode_id"], "timestamp_seconds": timestamp, "crop": {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}, "source_path": episode["source_path"], "source_checksum": episode["checksum"], "perceptual_hash": fingerprint, "identity_status": "candidate"}
                    if target.exists():
                        # A cancellation can occur after a PNG is atomically
                        # saved but before the manifest checkpoint. Adopt this
                        # deterministic, provenance-identical file; never
                        # overwrite it or create a duplicate.
                        if not any(item["path"] == record["path"] for item in data["candidates"]):
                            data["candidates"].append(record)
                        prior_hashes.append(fingerprint)
                        continue
                    crop.save(target, "PNG")
                    data["candidates"].append(record)
                    prior_hashes.append(fingerprint); created += 1
            except Exception as error:
                failures.append({"timestamp_seconds": timestamp, "error": str(error)})
        status = "completed" if not failures else "failed"
    except Exception as error:
        status, failures = "failed", [{"error": str(error)}]
    data["episodes"][episode["episode_id"]] = {"status": status, "source_path": episode["source_path"], "source_checksum": episode["checksum"], "sample_seconds": sample_seconds, "candidates_created": created, "failures": failures}
    save_manifest(manifest_path, data)
    return {"status": status, "episode_id": episode["episode_id"], "created": created, "failures": failures}


def main():
    parser = argparse.ArgumentParser(description="Extract anonymous original-series character candidates.")
    parser.add_argument("--source-root", default="sources")
    parser.add_argument("--output", default=str(OUTPUT_RELATIVE))
    parser.add_argument("--manifest", default="outputs/character-candidates-manifest.json")
    parser.add_argument("--sample-seconds", type=int, default=10)
    parser.add_argument("--episode", action="append", help="Process only this episode ID; repeatable.")
    parser.add_argument("--max-episodes", type=int)
    parser.add_argument("--max-frames-per-episode", type=int)
    args = parser.parse_args()
    from resource_guard import report
    safety = report()
    if not safety["safe_to_start"]:
        print(json.dumps({"status": "refused", "telemetry": safety}, indent=2)); return 2
    episodes = discover_episodes(ROOT / args.source_root)
    if args.episode:
        requested = set(args.episode)
        episodes = [item for item in episodes if item["episode_id"] in requested]
    if args.max_episodes is not None:
        episodes = episodes[:args.max_episodes]
    results = [process_episode(item, ROOT / args.output, ROOT / args.manifest, args.sample_seconds, args.max_frames_per_episode) for item in episodes]
    print(json.dumps({"episodes": len(episodes), "results": results}, indent=2))
    return 0 if all(item["status"] in {"completed", "skipped_completed"} for item in results) else 1


if __name__ == "__main__":
    sys.exit(main())
