# Task Plan: C1 cutoff-local views + train/test split (Component 2 only)

**Project:** `/Users/anjan/Desktop/sdp`
**Scope:** Component 2 scripts and the new cutoff-view builder. Model training is explicitly OUT OF SCOPE (friend will train). C5/C6 changes are NOT in this phase.
**Reference:** `REVIEWER_CHANGES_CODEWISE.md` §C1.

## Phases
1. [in_progress] Make `cluster_domain` accept a threshold argument; add CLI flags to `normalize_entities.py` in BOTH C2 trees (default behaviour unchanged).
2. [pending] New `build_cutoff_views.py` in BOTH C2 trees: for each (domain, cutoff) output `*_train/` (year ≤ cutoff, canonicalized locally) and `*_test/` (year > cutoff, mapped onto train canonical IDs), plus crosswalk and manifest.
3. [pending] Fix `extract_relations_scibert.py:128` `use_safetensors=True` in BOTH trees.
4. [pending] Run the builder on the current C2 outputs as verification; check train years ≤ cutoff, test years > cutoff, no paper overlap, crosswalk completeness.
5. [pending] Log everything in `CHANGES_MADE_C1_CUTOFF_VIEWS.md` and update `CHANGES_MADE_COMPONENT2.md`.

## Rules
- No model training, no re-extraction, no changes to Components 3–6 or the paper.
- Current C2 outputs are from the OLD 1,400/840 corpus; views built now are provisional and must be rebuilt after the friend returns new extraction outputs. Manifests record this.
- Any change to a shared C2 script is applied to both trees.
