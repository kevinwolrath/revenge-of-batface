# Reusable production architecture

The catalogue is model-independent and is the conditioning source for any
animation experiment. Authoritative episode media stays in `sources/`; derived
frames in `extracted/`; generated media and run logs in `outputs/`; weights in
`models/`. All are ignored by Git except documentation and manifests.

`source audit → immutable manifests → character/location/voice/continuity retrieval → storyboard/keyframes → local video pass → compositing → machine checks + visual review`

Initial library lanes:

- Character: the JSON coverage schema already records identity, variants,
  views, expressions, hands, accessories, palettes and poses. Expand from
  Episodes 1–39 without design substitution.
- Location: add source-referenced records for interiors/exteriors, palette,
  lighting, architecture and spatial links before using a location as a
  conditioning input.
- Audio: catalogue speaker-labelled dialogue and effects separately from any
  material authorised for synthetic voice work. The current repository has no
  authorisation record, so no voice generation is enabled.
- Continuity: preserve the existing `season-03/` research distinction between
  observed events, creator-confirmed plans and unconfirmed concepts. Retrieval
  must carry that status into every script/storyboard.

## POC gates

1. Complete and visually approve one character sheet plus one source-backed
   location sheet.
2. Generate and approve one authentic single frame using those references.
3. Run a two-second local motion test; then five seconds; only then a short
   dialogue scene if voice rights are established.

Candidate methods to evaluate against this gate: VACE, Wan-Animate,
EbSynth-style keyframe propagation, character LoRAs, and reference-conditioned
video. Each test must record implementation/version, VRAM peak, seed,
parameters, conditioning assets, runtime and failure review. Stylised 2D
identity fidelity—not photorealism—is the decision criterion.
