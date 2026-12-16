"""Model-reviewed, source-provenanced provisional character template builder.

This deliberately emits *pending-review* assets.  Qwen is used only on a
shortlisted source crop and supplied reference images; no model answer is
represented as human identity or canon confirmation.
"""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SLOTS = ("front", "rear", "left", "right", "front_3q", "rear_3q", "head", "full_body")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_vlm():
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
    path = ROOT / "models/Qwen3-VL-4B-Instruct"
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
    processor = AutoProcessor.from_pretrained(path)
    model = AutoModelForImageTextToText.from_pretrained(path, quantization_config=quant, device_map="auto", use_kernels=False).eval()
    return model, processor


def parse_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        return {"parse_error": text}
    try:
        return json.loads(match.group())
    except json.JSONDecodeError:
        return {"parse_error": text}


def assess(model, processor, character: str, candidate: Path, refs: list[Path], allow_unverified_identity: bool = False) -> dict:
    # Limit supplied evidence to four images so the VLM review is a narrowly
    # scoped secondary gate, rather than corpus-wide identity inference.
    candidate_rgba = Image.open(candidate).convert("RGBA")
    candidate_view = Image.new("RGBA", candidate_rgba.size, "white")
    candidate_view.alpha_composite(candidate_rgba)
    images = [candidate_view.convert("RGB")] + [Image.open(x).convert("RGB") for x in refs[:4]]
    context = ("the remaining images are supplied references labelled '" + character + "'. Compare only visible design features. " if refs else
               "there are no labelled reference images. Do not identify the character; set same_design to unclear. ")
    prompt = (
        "You are reviewing Western 2D animation reference material. Image 1 is a source-footage candidate; " + context +
        "Return JSON only with keys same_design (yes/no/unclear), view (front/rear/left/right/front_3q/rear_3q/unclear), "
        "head_visible (true/false), full_body_visible (true/false), anatomy_complete (true/false), "
        "isolation_usable (true/false), and rationale (short string). Do not infer unseen details or claim human verification."
    )
    content = [{"type": "image", "image": image} for image in images] + [{"type": "text", "text": prompt}]
    messages = [{"role": "user", "content": content}]
    rendered = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = processor(text=[rendered], images=images, return_tensors="pt", padding=True).to(model.device)
    import torch
    with torch.inference_mode():
        generated = model.generate(**inputs, max_new_tokens=180, do_sample=False)
    answer = processor.batch_decode(generated[:, inputs.input_ids.shape[1]:], skip_special_tokens=True)[0]
    review = parse_json(answer)
    review["raw_response"] = answer
    review["review_model"] = "Qwen/Qwen3-VL-4B-Instruct (local 4-bit NF4)"
    return review


def isolation_bounds(candidate: Path) -> dict:
    """Reject a claimed complete body when its SAM alpha reaches crop edges."""
    image = Image.open(candidate).convert("RGBA")
    alpha = image.getchannel("A")
    box = alpha.getbbox()
    if not box:
        return {"has_subject": False, "touches_edge": True}
    left, top, right, bottom = box
    width, height = image.size
    return {"has_subject": True, "touches_edge": left == 0 or top == 0 or right == width or bottom == height, "bbox": [left, top, right, bottom], "size": [width, height]}


def slot_for(review: dict, bounds: dict) -> str | None:
    if review.get("same_design") != "yes" or not review.get("isolation_usable"):
        return None
    # A partial source crop remains useful only as a facial detail.  It cannot
    # masquerade as a body/view reference when the isolated subject is clipped.
    if review.get("head_visible") and (not review.get("full_body_visible") or bounds["touches_edge"]):
        return "head"
    view = review.get("view")
    if view in SLOTS and review.get("full_body_visible") and review.get("anatomy_complete") and not bounds["touches_edge"]:
        return view
    if review.get("full_body_visible") and review.get("anatomy_complete") and not bounds["touches_edge"]:
        return "full_body"
    return None


def write_sheet(out: Path, character: str, manifest: dict) -> None:
    sheet = Image.new("RGBA", (1600, 1080), "white")
    draw = ImageDraw.Draw(sheet)
    draw.text((20, 15), f"{character} — provisional, model-reviewed source candidates", fill="black")
    for index, slot in enumerate(SLOTS):
        x, y = 20 + (index % 4) * 395, 55 + (index // 4) * 270
        draw.rectangle((x, y, x + 370, y + 235), outline="gray", width=2)
        entry = manifest["slots"].get(slot)
        if not isinstance(entry, dict):
            draw.text((x + 10, y + 10), f"{slot}: unavailable", fill="gray")
            continue
        image = Image.open(ROOT / entry["asset"]).convert("RGBA")
        image.thumbnail((340, 185))
        sheet.alpha_composite(image, (x + (370-image.width)//2, y + 25))
        draw.text((x + 8, y + 215), f"{slot}: model pending review", fill="black")
    sheet.convert("RGB").save(out / "provisional-reference-sheet.png")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("character")
    parser.add_argument("candidate", nargs="*")
    parser.add_argument("--allow-unverified-identity", action="store_true", help="permit a machine-generated pending identity when no supplied references exist")
    parser.add_argument("--provisional-slot", choices=SLOTS, help="visually inspected provisional slot; remains pending human review")
    parser.add_argument("--remove-slot", choices=SLOTS, action="append", default=[], help="revoke a pending asset that fails visual QA")
    parser.add_argument("--override-reason", help="required evidence note when setting --provisional-slot")
    args = parser.parse_args()
    if args.provisional_slot and not args.override_reason:
        parser.error("--override-reason is required for a visually inspected provisional slot")
    if not args.candidate and not args.remove_slot:
        parser.error("at least one candidate or --remove-slot is required")
    character = args.character
    refs = sorted((ROOT / "character-canon/references" / character).glob("*.png"))
    if not refs and not args.allow_unverified_identity:
        raise SystemExit(f"no supplied references for {character}")
    out = ROOT / "character-templates" / character / "provisional"
    assets = out / "validated-pending"
    assets.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "model-review-pending.json"
    manifest = {"character": character, "status": "pending_human_review", "review_method": "Qwen3-VL shortlist review; not calibrated or human-verified", "slots": {slot: "unavailable_unverified" for slot in SLOTS}, "candidates": []}
    if manifest_path.exists():
        prior = json.loads(manifest_path.read_text())
        if prior.get("character") == character:
            manifest.update(prior)
            manifest["slots"] = {slot: manifest.get("slots", {}).get(slot, "unavailable_unverified") for slot in SLOTS}
    # QA may revoke an earlier pending asset without running an unrelated VLM
    # inference pass.  The file is generated by this utility, so unlinking its
    # copied derivative never mutates source footage or supplied references.
    for slot in args.remove_slot:
        entry = manifest["slots"].get(slot)
        if isinstance(entry, dict):
            target = (ROOT / entry["asset"]).resolve()
            if target.is_relative_to(assets.resolve()):
                target.unlink(missing_ok=True)
            manifest["slots"][slot] = "unavailable_unverified"
            manifest["candidates"].append({"provisional_slot": None, "qa_revocation": {
                "slot": slot, "reason": "revoked after consolidated white-alpha visual inspection"
            }})
    model = processor = None
    if args.candidate:
        model, processor = load_vlm()
    for raw in args.candidate:
        candidate = (ROOT / raw).resolve()
        review = assess(model, processor, character, candidate, refs, args.allow_unverified_identity)
        bounds = isolation_bounds(candidate)
        identity_status = "machine_generated_pending_review" if not refs else "model_pending_review"
        record = {"asset": str(candidate.relative_to(ROOT)).replace("\\", "/"), "sha256": digest(candidate), "source_status": "authentic_source_crop", "identity_status": identity_status, "review": review, "isolation_bounds": bounds}
        slot = slot_for(review, bounds)
        if args.provisional_slot and bounds["has_subject"] and review.get("isolation_usable"):
            slot = args.provisional_slot
            record["assistant_visual_review"] = {"status": "pending_human_review", "reason": args.override_reason, "model_identity_result": review.get("same_design")}
        if slot and not isinstance(manifest["slots"][slot], dict):
            target = assets / f"{slot}.png"
            shutil.copy2(candidate, target)
            record["provisional_slot"] = slot
            manifest["slots"][slot] = {"asset": str(target.relative_to(ROOT)).replace("\\", "/"), "sha256": digest(target), "identity_status": identity_status, "source_asset": record["asset"], "vlm_review": review, "assistant_visual_review": record.get("assistant_visual_review")}
        else:
            record["provisional_slot"] = None
        manifest["candidates"].append(record)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    write_sheet(out, character, manifest)
    print(json.dumps({"character": character, "slots": manifest["slots"], "reviews": len(manifest["candidates"])}, indent=2))


if __name__ == "__main__":
    raise SystemExit(main())
