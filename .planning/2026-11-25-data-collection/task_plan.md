# Task Plan: Data-collection changes (REVIEWER_CHANGES_CODEWISE.md C10/C11)

**Project:** `/Users/anjan/Desktop/sdp`
**Scope:** data_collection only. Source edits + regenerated sampled corpus.
**Reference:** `REVIEWER_CHANGES_CODEWISE.md` §C10.2, C10.3, C11.
**Status: COMPLETE** (2026-11-25). Change log: `CHANGES_MADE_DATA_COLLECTION.md`.

## Phases
1. [complete] Snapshot old sampled outputs → `data_collection/data_v1/` (8 NLP + 7 COVID files + report).
2. [complete] Verify pre-existing C11 script edits (`--covid-per-subtopic`, run-aware report seed/targets); `--seed` already existed (C10.2 satisfied). Add missing source-distribution table to `save_and_report` (C10.3).
3. [complete] Re-run sampler: `--nlp-target 400 --covid-target 200 --covid-per-subtopic 29 --seed 42` → 2,800 NLP + 1,200 COVID; old active outputs replaced.
4. [complete] Verify superset vs submitted corpus (NLP 1400/1400, COVID 839/839 unique titles, 0 missing) and byte-identical JSON re-run (SHA-256); write `data_collection/SUPERSET_CHECK.md`.
5. [complete] Confirm no stale outputs in active paths; write `CHANGES_MADE_DATA_COLLECTION.md`.

## Decisions / notes
- The user asked to remove old outputs when new ones arrive: old active files were overwritten; submitted-state versions are preserved only in `data_v1/` as the plan's snapshot, not in active paths.
- C10.2 multi-seed sampling sensitivity deliberately NOT run: it would require regenerating all downstream C2–C6 outputs; document as a limitation instead.
- No network harvesting, no S2 calls, no changes to C2–C6 or the paper in this phase.

## Next phase (not started)
Components 2–6 outputs are still derived from the old 1,400/840 corpus; they must be regenerated on the 2,800/1,200 corpus before revised results are quoted.
