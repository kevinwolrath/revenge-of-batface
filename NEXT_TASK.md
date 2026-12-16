# Next task — freeze real-footage evaluation fixtures

## Objective

Create a clearly labelled, machine-readable provisional evaluation fixture for
two representative episodes before attempting production-scale indexing.

## Required inputs and scope

- Use real source frames and preserve checksums/timecodes.
- Include He-Man, Skeletor, the armored feline/Battle Cat look-alike and hard
  negatives.  Keep the contradictory Cringer references explicitly pending.
- Separate seed, calibration and held-out shots.  Machine labels must be marked
  `pending_review`; they are not human ground truth.

## Acceptance criteria

- No empty-result loophole: each held-out target has positive and hard-negative
  evidence or an explicit insufficiency record.
- Run actual detection, masking, fragment retrieval and view/matte evaluation
  on two episodes.
- Report sample counts, precision/recall, top-20/fragment retrieval, view and
  matte usability, runtime and resources against Issue #5 targets.
- Do not start all-episode indexing unless the representative benchmark passes.

## Baseline and completion

Baseline is the current provisional inventory and white-alpha QA contact sheet
under `outputs/issue-6-approved/`.  Complete only when the frozen labelled
fixture, benchmark invocation/evidence and requirement-mapped result are
recorded; otherwise retain results as exploratory/pending.
