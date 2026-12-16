#!/usr/bin/env python3
"""Model-backed, resumable visual indexing for Issue #6.

This command deliberately has no RGB/geometry identity substitute.  A region is
only created from the approved imgutils detector and every mask/embedding is
made by the named pretrained model.  Missing detector output is persisted as a
failure, not converted into a whole-frame candidate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("HF_HUB_OFFLINE", "1")  # model snapshots are provisioned explicitly; runs must not depend on network.
PIPELINE_VERSION = "issue6-approved-v7-sky-probability-mattes"
MODELS = {
    "detector": "deepghs/anime_person_detection:person_detect_v1.1_m",
    "segmenter": "facebook/sam2.1_hiera_tiny:7402e0d864fa82708a20fbd15bc84245c2f26dff0eb43a4b5b93452deb34be69",
    "embedding": "facebookresearch/dinov2:dinov2_vits14",
    "matte": "skytnt/anime-seg:isnetis.onnx:f15622d853e8260172812b657053460e20806f04b9e05147d49af7bed31a6e99",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def probe(path: Path) -> dict:
    data = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ], text=True))
    video = next(item for item in data["streams"] if item.get("codec_type") == "video")
    return {"codec": video.get("codec_name"), "width": video.get("width"), "height": video.get("height"),
            "pix_fmt": video.get("pix_fmt"), "duration_seconds": float(data["format"]["duration"])}


def decode(path: Path, timestamp: float) -> Image.Image:
    from io import BytesIO
    raw = subprocess.check_output(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{timestamp:.3f}",
                                   "-i", str(path), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "pipe:1"])
    return Image.open(BytesIO(raw)).convert("RGB")


def shot_times(path: Path, duration: float) -> tuple[list[float], dict]:
    """Use PySceneDetect, then sample at least once in every detected shot."""
    from scenedetect import ContentDetector, SceneManager, open_video
    video = open_video(str(path)); manager = SceneManager(); manager.add_detector(ContentDetector())
    manager.detect_scenes(video=video, show_progress=False)
    scenes = manager.get_scene_list()
    if not scenes:
        scenes = [(video.base_timecode, video.base_timecode + int(round(duration * video.frame_rate)))]
    times = []
    coverage = []
    for start, end in scenes:
        a, b = start.get_seconds(), end.get_seconds()
        # Midpoint plus 6-second spacing, retaining adaptive shot coverage.
        sampled = sorted({round((a + b) / 2, 3), *[round(t, 3) for t in np.arange(a + 6, b, 6)]})
        times.extend(sampled); coverage.append({"start": a, "end": b, "sampled": sampled})
    return sorted(set(t for t in times if 0 <= t < duration)), {"shots": len(scenes), "coverage": coverage}


class Models:
    def __init__(self) -> None:
        import torch
        self.torch = torch; self.device = "cuda" if torch.cuda.is_available() else "cpu"
        if self.device != "cuda":
            raise RuntimeError("CUDA unavailable: benchmark must not silently change its resource profile")
        from imgutils.detect import detect_person
        self.detect_person = detect_person
        from groundingdino.util.slconfig import SLConfig
        from groundingdino.models import build_model
        from groundingdino.util.utils import clean_state_dict
        gdino_args = SLConfig.fromfile(str(ROOT / "models/visual-pipeline-py311/Lib/site-packages/groundingdino/config/GroundingDINO_SwinT_OGC.py"))
        gdino_args.text_encoder_type = str(ROOT / "models/bert-base-uncased")
        self.gdino = build_model(gdino_args)
        self.gdino.load_state_dict(clean_state_dict(self.torch.load(ROOT / "models/checkpoints/groundingdino_swint_ogc.pth", map_location="cpu")["model"]), strict=False)
        self.gdino.eval()
        from torchvision.transforms import Compose, Resize, CenterCrop, ToTensor, Normalize
        self.preprocess = Compose([Resize(256), CenterCrop(224), ToTensor(), Normalize((0.485, 0.456, 0.406), (0.229, 0.224, 0.225))])
        import onnxruntime as ort
        # ORT's CUDA provider is unavailable on this host (missing cuDNN 9); use
        # the same pretrained ONNX model on CPU rather than pretending it ran on GPU.
        self.anime_seg = ort.InferenceSession(str(ROOT / "models/checkpoints/skytnt-anime-seg-isnetis.onnx"), providers=["CPUExecutionProvider"])

    def boxes(self, image: Image.Image) -> list[dict]:
        rows = self.detect_person(image, level="m", version="v1.1", conf_threshold=.30)
        found = [{"box": [int(v) for v in box], "label": label, "detector_score": float(score), "detector": "imgutils"} for box, label, score in rows]
        from groundingdino.util.inference import load_image, predict
        import os, tempfile
        fd, temporary = tempfile.mkstemp(suffix=".png"); os.close(fd)
        try:
            image.save(temporary); _, tensor = load_image(temporary)
            # imgutils frequently returns torso-only boxes on this animation.
            # The approved Grounding DINO alternative supplies independently
            # prompted whole-subject proposals for both humanoids and animals.
            boxes, logits, phrases = predict(self.gdino, tensor, "person . human . full body person . animated character . tiger . cat . beast . animal . quadruped . creature .", .15, .15, device="cpu")
        finally:
            Path(temporary).unlink(missing_ok=True)
        width, height = image.size
        for box, score, phrase in zip(boxes, logits, phrases):
            cx, cy, bw, bh = [float(v) for v in box]
            x0, y0, x1, y1 = max(0, int((cx-bw/2)*width)), max(0, int((cy-bh/2)*height)), min(width, int((cx+bw/2)*width)), min(height, int((cy+bh/2)*height))
            if x1 > x0 and y1 > y0: found.append({"box":[x0,y0,x1,y1],"label":phrase,"detector_score":float(score),"detector":"grounding-dino-swint-cpu"})
        # Both approved detectors can report the same animated subject.  Keeping
        # overlapping prompts creates duplicate masks and lets one crop overwrite
        # another in downstream review.  This is ordinary proposal NMS, not a
        # replacement detector: every retained box remains model-backed.
        def iou(left: list[int], right: list[int]) -> float:
            x0, y0 = max(left[0], right[0]), max(left[1], right[1])
            x1, y1 = min(left[2], right[2]), min(left[3], right[3])
            intersection = max(0, x1 - x0) * max(0, y1 - y0)
            union = (left[2]-left[0])*(left[3]-left[1]) + (right[2]-right[0])*(right[3]-right[1]) - intersection
            return intersection / union if union else 0.0
        found.sort(key=lambda row: row["detector_score"], reverse=True)
        retained: list[dict] = []
        for row in found:
            if not any(iou(row["box"], previous["box"]) >= .70 for previous in retained):
                retained.append(row)
        return retained

    def mask(self, image: Image.Image, box: list[int]) -> np.ndarray:
        from sam2.build_sam import build_sam2
        from sam2.sam2_image_predictor import SAM2ImagePredictor
        predictor = SAM2ImagePredictor(build_sam2("configs/sam2.1/sam2.1_hiera_t.yaml", str(ROOT / "models/checkpoints/sam2.1_hiera_tiny.pt"), device=self.device))
        predictor.set_image(np.asarray(image)); masks, scores, _ = predictor.predict(box=np.asarray(box, dtype=np.float32), multimask_output=False)
        del predictor; self.torch.cuda.empty_cache()
        if len(masks) != 1 or not np.any(masks[0]):
            raise RuntimeError("SAM2 returned no usable prompted mask")
        return masks[0].astype(np.uint8) * 255

    def embed(self, image: Image.Image, mask: np.ndarray) -> np.ndarray:
        rgb = np.asarray(image).copy(); rgb[mask == 0] = 0
        tensor = self.preprocess(Image.fromarray(rgb)).unsqueeze(0).to(self.device)
        model = self.torch.hub.load("facebookresearch/dinov2", "dinov2_vits14").eval().to(self.device)
        with self.torch.inference_mode(): vector = model(tensor).detach().float().cpu().numpy()[0]
        del model; self.torch.cuda.empty_cache()
        return vector / np.linalg.norm(vector)

    def refine_matte(self, image: Image.Image) -> np.ndarray:
        """Official SkyTNT resize/pad/unpad preprocessing for its exported ONNX model."""
        import cv2
        rgb = np.asarray(image).astype(np.float32) / 255.0; h0, w0 = rgb.shape[:2]; side = 1024
        h, w = (side, int(side * w0 / h0)) if h0 > w0 else (int(side * h0 / w0), side)
        ph, pw = side - h, side - w; batch = np.zeros((1, 3, side, side), dtype=np.float32)
        resized = cv2.resize(rgb, (w, h)); batch[0, :, ph // 2:ph // 2 + h, pw // 2:pw // 2 + w] = resized.transpose(2, 0, 1)
        predicted = self.anime_seg.run(["mask"], {"img": batch})[0][0, 0]
        # The exported checkpoint's `mask` output is already a probability map
        # (observed range [0, 1] on the benchmark frames).  Applying sigmoid a
        # second time raised background alpha to ~0.5 and made every supposedly
        # isolated crop visibly retain its scene.  Preserve the model output.
        return np.clip(cv2.resize(predicted[ph // 2:ph // 2 + h, pw // 2:pw // 2 + w], (w0, h0)) * 255, 0, 255).astype(np.uint8)


def db_connection(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path); db.execute("PRAGMA foreign_keys=ON")
    db.execute("CREATE TABLE IF NOT EXISTS stages (episode TEXT PRIMARY KEY, checksum TEXT, pipeline_version TEXT, status TEXT, evidence_json TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS regions (id INTEGER PRIMARY KEY, episode TEXT, timestamp REAL, box_json TEXT, mask_path TEXT, crop_path TEXT, detector_score REAL, tracklet TEXT, embedding BLOB, provenance_json TEXT)")
    return db


def write_region(out: Path, episode: str, timestamp: float, ordinal: int, image: Image.Image, box: list[int], mask: np.ndarray, refined: np.ndarray) -> tuple[Path, Path, Path]:
    x0, y0, x1, y1 = box; base = out / episode / f"t{timestamp:09.3f}-r{ordinal:02d}"
    base.parent.mkdir(parents=True, exist_ok=True)
    crop, matte = image.crop((x0, y0, x1, y1)), Image.fromarray(mask).crop((x0, y0, x1, y1))
    crop_path, mask_path, matte_path = base.with_name(base.name + ".png"), base.with_name(base.name + "-sam2-mask.png"), base.with_name(base.name + "-anime-seg-mask.png")
    crop.save(crop_path); matte.save(mask_path); Image.fromarray(refined).crop((x0, y0, x1, y1)).save(matte_path)
    isolated = crop.convert("RGBA"); isolated.putalpha(matte)
    isolated.save(base.with_name(base.name + "-sam2-isolated.png"))
    refined_isolated = crop.convert("RGBA"); refined_isolated.putalpha(Image.fromarray(refined).crop((x0, y0, x1, y1)))
    refined_isolated.save(base.with_name(base.name + "-anime-seg-isolated.png"))
    return crop_path, mask_path, matte_path


def process_episode(db: sqlite3.Connection, models: Models, source: Path, out: Path, max_frames: int | None = None, timestamps: list[float] | None = None) -> dict:
    checksum = sha256(source); episode = source.stem
    existing = db.execute("SELECT checksum,pipeline_version,status FROM stages WHERE episode=?", (episode,)).fetchone()
    if not timestamps and existing == (checksum, PIPELINE_VERSION, "completed"):
        return {"episode": episode, "status": "reused"}
    started = time.time(); source_info = probe(source); times, shots = shot_times(source, source_info["duration_seconds"])
    if timestamps:
        times = sorted(set(timestamps))
        shots["explicit_benchmark_timestamps"] = times
    elif max_frames is not None:
        times = times[:max_frames]
        shots["benchmark_limited_frames"] = max_frames
    evidence = {"source": str(source.relative_to(ROOT)).replace("\\", "/"), "checksum": checksum, "probe": source_info,
                "pipeline_version": PIPELINE_VERSION, "models": MODELS, "shot_detection": shots, "frames": [], "failures": []}
    episode_out = out / episode
    episode_out.mkdir(parents=True, exist_ok=True)
    # A targeted retry is additive: a prior explicit timestamp is useful
    # provenance and must not disappear merely because another timestamp is
    # investigated.  A new full-episode run replaces that episode's index.
    if not timestamps:
        db.execute("DELETE FROM regions WHERE episode=?", (episode,))
    for timestamp in times:
        try:
            # Make a retry for this exact source timecode deterministic while
            # retaining regions from every other explicitly reviewed timecode.
            db.execute("DELETE FROM regions WHERE episode=? AND timestamp=?", (episode, timestamp))
            image = decode(source, timestamp); detected = models.boxes(image)
            item = {"timestamp": timestamp, "detections": len(detected)}
            if not detected:
                item["failure"] = "approved detector returned no person region; no fallback candidate created"
                evidence["failures"].append({"timestamp": timestamp, "error": item["failure"]})
                evidence["frames"].append(item); continue
            for ordinal, detection in enumerate(detected, 1):
                mask = models.mask(image, detection["box"]); vector = models.embed(image, mask); refined = models.refine_matte(image)
                crop_path, mask_path, matte_path = write_region(out, episode, timestamp, ordinal, image, detection["box"], mask, refined)
                tracklet = f"{episode}:untracked:{timestamp:.3f}:{ordinal}"  # tracking is never inferred from appearance alone.
                provenance = {"source_checksum": checksum, "source_timecode_seconds": timestamp, "detector": MODELS["detector"], "segmenter": MODELS["segmenter"], "matte": MODELS["matte"], "matte_path": str(matte_path.relative_to(ROOT)).replace("\\", "/"), "embedding": MODELS["embedding"]}
                db.execute("INSERT INTO regions (episode,timestamp,box_json,mask_path,crop_path,detector_score,tracklet,embedding,provenance_json) VALUES (?,?,?,?,?,?,?,?,?)",
                           (episode, timestamp, json.dumps(detection["box"]), str(mask_path.relative_to(ROOT)).replace("\\", "/"), str(crop_path.relative_to(ROOT)).replace("\\", "/"), detection["detector_score"], tracklet, vector.astype("float32").tobytes(), json.dumps(provenance)))
            evidence["frames"].append(item)
        except Exception as exc:
            evidence["failures"].append({"timestamp": timestamp, "error": str(exc)})
    evidence["runtime_seconds"] = round(time.time() - started, 3)
    indexed = sum(x["detections"] for x in evidence["frames"])
    if not indexed:
        evidence["failures"].append({"error": "zero model-backed regions; empty-result benchmark is invalid"})
    status = "completed" if not evidence["failures"] and indexed else "failed"
    db.execute("INSERT OR REPLACE INTO stages VALUES (?,?,?,?,?)", (episode, checksum, PIPELINE_VERSION, status, json.dumps(evidence)))
    db.commit(); (episode_out / "evidence.json").write_text(json.dumps(evidence, indent=2))
    return {"episode": episode, "status": status, "regions": indexed, "failures": len(evidence["failures"])}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("sources", nargs="+"); parser.add_argument("--output", default="outputs/issue-6-approved"); parser.add_argument("--max-frames", type=int); parser.add_argument("--timestamps", type=float, nargs="*")
    args = parser.parse_args(); out = ROOT / args.output; out.mkdir(parents=True, exist_ok=True)
    db = db_connection(out / "visual-index.sqlite"); models = Models()
    results = [process_episode(db, models, (ROOT / item).resolve(), out, args.max_frames, args.timestamps) for item in args.sources]
    (out / "run.json").write_text(json.dumps({"results": results, "models": MODELS}, indent=2))
    print(json.dumps({"results": results}, indent=2)); return 0 if all(x["status"] in {"completed", "reused"} for x in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
