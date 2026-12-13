# Character canon — mandatory rules for Codex and all agents

Scope: Mike Young Productions He-Man and the Masters of the Universe (2002–2004) only.

## User workflow
Drop authentic reference images into `character-canon/references/<character-slug>/`. Create a folder for any additional character. Use descriptive filenames, e.g. front.png, left.png, rear.png. Multiple images are welcome. No metadata is required from the user at intake. The agent must record provenance where known, and ask only about material ambiguity. User-supplied placement is an identity assertion, not automatic approval of every view or source. Explicit user approval promotes a reference to master status.

## Mandatory rules
- CANON-01: User-approved master references are the authority for identity and visual design. Never replace, edit, relabel or overwrite them without explicit approval.
- CANON-02: Only authentic episode frames or original production artwork may become masters. No generated images, fan art, toys or other incarnations. Unknown provenance stays pending; never invent source URLs, episode numbers or timestamps.
- CANON-03: Compare actual pixels against approved masters. Names, filenames, subtitles, episode summaries and timestamps alone are insufficient. Reject ambiguous matches; do not guess.
- CANON-04: Keep identity, provenance, view, costume/variant and approval separate. Never count reconstructed images as authentic references. Do not mirror asymmetric designs.
- CANON-05: Before bulk extraction or animation, show actual candidate images beside the approved master for visual review. No master means no approved automated classification for that character.
- CANON-06: Oracle of Zalesia is not Hordak. Quarantine previously misidentified frames and all dependent assets; audit prior classifications. Never use an episode's subject as proof of a frame's identity.
- CANON-07: Keep a tracked index of relative image paths, SHA-256, character ID, variant, view, source type, source URL or local episode locator (if known), identity status, approval status and approval evidence. Missing values must be null, not invented. A changed master hash invalidates dependent approvals until reviewed.
- CANON-08: Reference images remain local and ignored by Git by default, consistent with existing source-media policy. Commit rules and metadata only. Never upload reference images to cloud services without approval.

## Agent integration
Read this ruleset before any character extraction, classification or animation task. Integrate it into Issue #1's existing pipeline without weakening its acceptance criteria. Existing manifests are not proof of identity. Keep hardware guards intact.

Before implementation freeze runnable assertions: pending/rejected assets cannot enter approved coverage or animation inputs; absent master blocks approval; master hash change invalidates dependent approval; Oracle-labelled fixtures cannot enter Hordak coverage; unknown provenance cannot become authentic master; originals remain unchanged. Use real image review in addition to structural tests. No stubs, fabricated approvals or mocked core functionality. Record execution evidence against CANON-01–08 in Issue #1. Continue unaffected work.

This directory is a scaffold, not an approved canon. Empty folders do not establish character existence, coverage or identity.
