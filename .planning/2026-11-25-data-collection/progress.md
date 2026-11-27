# Progress log — data-collection changes

## 2026-11-25 — Session 1
- User asked whether I had read `REVIEWER_CHANGES_CODEWISE.md` (no) and to make data-collection changes first, with a markdown log of every change, removing old outputs when new ones arrive.
- Read the review file in full (392 lines). Data-collection items: C10.2 seed CLI, C10.3 corpus statistics, C11 corpus enlargement (Option A: 2,800 NLP + 1,200 COVID).
- Created isolated plan `.planning/2026-11-25-data-collection/` and `CHANGES_MADE_DATA_COLLECTION.md`.
- Snapshotted submitted-state sampled outputs to `data_collection/data_v1/` (8 NLP + 7 COVID JSONs + report).
- **Discovery:** working copy already had 2,800/1,200 outputs (19:22:34) and the C11 script edits (19:20:32). First script read was stale (809 lines); fresh read showed 821 lines. Logged this honestly — did not claim authorship of pre-existing edits.
- Verified pre-existing edits by diff against `capstone_sep_15` baseline: `--covid-per-subtopic` added, report uses actual seed/targets, `--seed` already existed.
- Made one new code edit: source-distribution table + corpus-composition note in `save_and_report` (C10.3 / R3-Q3). Syntax check clean.
- Re-ran sampler with `--nlp-target 400 --covid-target 200 --covid-per-subtopic 29 --seed 42`. All 15 sampled JSONs regenerated; SHA-256 of 4 checked files byte-identical to before; report hash changed only due to new section.
- Verified superset vs submitted corpus: NLP 1,400/1,400, COVID 839/839 unique normalized titles, 0 missing. One duplicate title in submitted COVID sample documented.
- Wrote `data_collection/SUPERSET_CHECK.md` with counts, hashes, source/subtopic composition, and the caveat that C2–C6 outputs remain from the old corpus.
- Confirmed active output dirs contain only new-timestamp files; no stale outputs in active paths.
- Marked all plan phases complete; change log finalized.

**No pipeline code outside data_collection was modified. No paper edits. Next phase requires user instruction.**
