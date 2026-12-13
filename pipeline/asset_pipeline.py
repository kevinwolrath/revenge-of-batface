#!/usr/bin/env python3
"""Deterministic, source-first catalogue tooling for Issue #1.

This tool never writes under sources/.  It intentionally treats missing source
views as data, not as permission to invent an asset.
"""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
import re
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_SLOTS = ["front", "back", "left", "right", "front_3q_left", "front_3q_right", "rear_3q_left", "rear_3q_right", "head_closeups", "expressions", "hands", "accessories", "palette", "combat_poses"]
FULL_BODY = REQUIRED_SLOTS[:8]
STATES = {"extracted", "reconstructed", "missing"}
IDENTITY_STATES = {"candidate", "verified", "rejected", "user_approved"}
ACTIVE_MASTER_STATES = {"candidate", "verified", "user_approved"}

def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def slug(text):
    return "".join(c.lower() if c.isalnum() else "-" for c in text).strip("-")

def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def write(path, value):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")

def source_kind(path):
    suffix = path.suffix.lower()
    if suffix in {".mkv", ".mp4", ".mov", ".avi"}: return "episode"
    if suffix in {".cbr", ".cbz", ".pdf"}: return "comic"
    if "script" in path.parts: return "screenplay"
    if "production-art" in path.parts: return "production_art"
    if "dvd-extras" in path.parts: return "dvd_extra"
    return "other"

def cmd_inventory(args):
    roots = [ROOT / "sources", ROOT / "episode-040-captured"]
    items = []
    for base in roots:
        for path in sorted(p for p in base.rglob("*") if p.is_file() and p.name != ".gitkeep"):
            rel = path.relative_to(ROOT).as_posix()
            items.append({"source_id": slug(rel), "path": rel, "kind": source_kind(path), "sha256": sha256(path), "bytes": path.stat().st_size, "provenance": "locally_available_original_media" if path.suffix.lower() in {".mkv", ".cbr"} else "unclassified"})
    write(args.output, {"schema": "issue-1-source-inventory/v1", "sources": items})
    print(json.dumps({"written": args.output, "sources": len(items)}, sort_keys=True))

def approved_animation_assets(manifest, masters):
    master_index = {item["id"]: item for item in masters.get("masters", [])}
    return [asset for asset in manifest["assets"]
            if asset.get("identity_status") in {"verified", "user_approved"}
            and master_index.get(asset.get("master_reference_id"), {}).get("status") in {"verified", "user_approved"}]


def coverage_statistics(manifest, coverage, masters):
    master_index = {item["id"]: item for item in masters.get("masters", [])}
    result = {item["id"]: {"approved_assets": 0, "rejected_assets": 0} for item in coverage["characters"]}
    for asset in manifest["assets"]:
        entry = result.get(asset["character_id"])
        if not entry:
            continue
        if asset.get("identity_status") == "rejected":
            entry["rejected_assets"] += 1
        elif asset.get("identity_status") in {"verified", "user_approved"} and master_index.get(asset.get("master_reference_id"), {}).get("status") in {"verified", "user_approved"}:
            entry["approved_assets"] += 1
    return result


def validate(manifest, coverage, masters=None):
    errors = []
    masters = masters or {"masters": []}
    master_index = {item["id"]: item for item in masters.get("masters", [])}
    characters = {x["id"]: x for x in coverage["characters"]}
    for char in characters.values():
        slots = char.get("slots", {})
        for slot in REQUIRED_SLOTS:
            entry = slots.get(slot)
            if not entry or entry.get("state") not in STATES:
                errors.append(f"{char['id']}:{slot} has no declared state")
    for asset in manifest["assets"]:
        for field in ("id", "character_id", "source_id", "source_locator", "crop", "sha256", "provenance", "path"):
            if not asset.get(field): errors.append(f"{asset.get('id','unknown')}: missing {field}")
        path = ROOT / asset["path"]
        if not path.exists(): errors.append(f"{asset['id']}: missing file {asset['path']}")
        elif sha256(path) != asset["sha256"]: errors.append(f"{asset['id']}: checksum mismatch")
        if Path(asset["path"]).is_relative_to("sources"): errors.append(f"{asset['id']}: generated asset points into sources")
        if asset["character_id"] not in characters: errors.append(f"{asset['id']}: unknown character")
        identity_status = asset.get("identity_status")
        if identity_status not in IDENTITY_STATES:
            errors.append(f"{asset['id']}: invalid or missing identity status")
        evidence = asset.get("identity_evidence", [])
        if identity_status == "candidate" and not any(item.get("kind") == "visual_comparison" for item in evidence):
            errors.append(f"{asset['id']}: candidate identity requires visual comparison evidence")
        master_id = asset.get("master_reference_id")
        if masters.get("masters"):
            master = master_index.get(master_id)
            if not master:
                errors.append(f"{asset['id']}: missing master reference")
            elif master.get("status") not in ACTIVE_MASTER_STATES:
                errors.append(f"{asset['id']}: master reference is not active")
    return errors, characters

def cmd_validate(args):
    manifest, coverage = load(args.manifest), load(args.coverage)
    errors, characters = validate(manifest, coverage)
    report = {"valid": not errors, "errors": errors, "characters": sorted(characters)}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if not errors else 1

def cmd_extract(args):
    """Rebuild reviewed frame assets from immutable local episode sources."""
    manifest = load(args.manifest)
    for asset in manifest["assets"]:
        source = ROOT / asset["source_path"]
        target = ROOT / asset["path"]
        match = re.search(r"(\d\d:\d\d:\d\d(?:\.\d+)?)", asset["source_locator"])
        if not source.exists() or not match:
            raise SystemExit(f"cannot extract {asset['id']}: missing source or timestamp")
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", match.group(1), "-i", str(source), "-frames:v", "1", str(target)], check=True)
        actual = sha256(target)
        if actual != asset["sha256"]:
            raise SystemExit(f"checksum mismatch for {asset['id']}: {actual}")
    print(json.dumps({"extracted": len(manifest["assets"]), "manifest": args.manifest}))

def svg_sheet(character, assets, output):
    width, height = 1200, 820
    cards = []
    for index, slot in enumerate(REQUIRED_SLOTS):
        col, row = index % 4, index // 4
        x, y = 20 + col * 295, 85 + row * 185
        slot_data = character["slots"][slot]
        matching = next((a for a in assets if a["character_id"] == character["id"] and a["slot"] == slot), None)
        image = ""
        if matching:
            image = f'<image href="../../{escape(matching["path"])}" x="{x+8}" y="{y+30}" width="279" height="120" preserveAspectRatio="xMidYMid meet"/>'
        note = escape(slot_data.get("note", ""))
        cards.append(f'<g><rect x="{x}" y="{y}" width="275" height="170" fill="#f7f7f4" stroke="#30343b"/><text x="{x+8}" y="{y+20}" class="slot">{escape(slot.replace("_", " "))}</text><text x="{x+8}" y="{y+164}" class="state">{escape(slot_data["state"])} — {note}</text>{image}</g>')
    body = "\n".join(cards)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><style>.title{{font:700 28px sans-serif}}.slot{{font:700 15px sans-serif}}.state{{font:12px sans-serif;fill:#333}}</style><rect width="100%" height="100%" fill="#e9e7e0"/><text x="20" y="42" class="title">{escape(character["name"])} — 200X source reference sheet</text><text x="20" y="65" class="state">Only original-series extraction is shown. Missing means not inferred.</text>{body}</svg>'''
    target = ROOT / output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(svg, encoding="utf-8")

def cmd_sheet(args):
    manifest, coverage = load(args.manifest), load(args.coverage)
    character = next(x for x in coverage["characters"] if x["id"] == args.character)
    svg_sheet(character, manifest["assets"], args.output)
    print(json.dumps({"written": args.output, "character": args.character}))

def cmd_catalogue(args):
    manifest, coverage = load(args.manifest), load(args.coverage)
    cards = []
    for i, character in enumerate(coverage["characters"]):
        x, y = 20 + (i % 3) * 400, 80 + (i // 3) * 190
        states = [v["state"] for v in character["slots"].values()]
        cards.append(f'<g><rect x="{x}" y="{y}" width="370" height="160" fill="#f7f7f4" stroke="#30343b"/><text x="{x+12}" y="{y+28}" class="name">{escape(character["name"])}</text><text x="{x+12}" y="{y+55}" class="meta">extracted: {states.count("extracted")}  reconstructed: {states.count("reconstructed")}  missing: {states.count("missing")}</text><text x="{x+12}" y="{y+82}" class="meta">variants: {escape(", ".join(character.get("variants", [])) or "none logged")}</text><text x="{x+12}" y="{y+110}" class="meta">{escape(character.get("review_status", "not reviewed"))}</text></g>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720"><style>.title{{font:700 28px sans-serif}}.name{{font:700 20px sans-serif}}.meta{{font:14px sans-serif}}</style><rect width="100%" height="100%" fill="#e9e7e0"/><text x="20" y="42" class="title">200X character catalogue — source-audit status</text>{"".join(cards)}</svg>'
    target = ROOT / args.output; target.parent.mkdir(parents=True, exist_ok=True); target.write_text(svg, encoding="utf-8")
    print(json.dumps({"written": args.output, "requires_video_model": False}))

def cmd_animation_gate(args):
    _, coverage = load(args.manifest), load(args.coverage)
    blocked = []
    for character in coverage["characters"]:
        if character["id"] in {"he-man", "hordak"}:
            incomplete = [slot for slot in FULL_BODY if character["slots"][slot]["state"] not in {"extracted", "reconstructed"}]
            if incomplete: blocked.append({"character": character["id"], "missing_full_body_views": incomplete})
    print(json.dumps({"status": "blocked" if blocked else "ready", "blocked": blocked}, indent=2))
    return 1 if blocked else 0

def main():
    parser = argparse.ArgumentParser(); sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("inventory"); p.add_argument("--output", required=True); p.set_defaults(fn=cmd_inventory)
    p = sub.add_parser("validate"); p.add_argument("--manifest", required=True); p.add_argument("--coverage", required=True); p.set_defaults(fn=cmd_validate)
    p = sub.add_parser("extract"); p.add_argument("--manifest", required=True); p.set_defaults(fn=cmd_extract)
    p = sub.add_parser("sheet"); p.add_argument("--manifest", required=True); p.add_argument("--coverage", required=True); p.add_argument("--character", required=True); p.add_argument("--output", required=True); p.set_defaults(fn=cmd_sheet)
    p = sub.add_parser("catalogue"); p.add_argument("--manifest", required=True); p.add_argument("--coverage", required=True); p.add_argument("--output", required=True); p.set_defaults(fn=cmd_catalogue)
    p = sub.add_parser("animation-gate"); p.add_argument("--manifest", required=True); p.add_argument("--coverage", required=True); p.set_defaults(fn=cmd_animation_gate)
    args = parser.parse_args(); sys.exit(args.fn(args))

if __name__ == "__main__": main()
