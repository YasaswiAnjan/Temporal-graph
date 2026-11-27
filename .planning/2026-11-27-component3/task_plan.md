# Task Plan: Component 3 (`component3/`) revision

**Project:** `/Users/anjan/Desktop/sdp`
**Scope:** `component3/` directory only (retrospective gap validation). Related shared eval module noted as a dependency; Components 5/6 edits are a separate task.
**Reference:** `REVIEWER_CHANGES_CODEWISE.md` §C1, §C5 (and §C4 for the embedding path); `CONVENTIONS.md` (output lifecycle); `CHANGES_MADE_COMPONENT2.md`; `CHANGES_MADE_C1_CUTOFF_VIEWS.md`.
**Status:** PLAN ONLY — no pipeline code changed yet (2026-11-27).
**Note on naming:** reviewer work-package "C3" = score fusion in `component5/04_fuse_and_rank.py`; this plan is for the *directory* `component3/`.

## Goal
Make Component 3 a leakage-free, strict-hit retrospective validator over the current 2,800/1,200-paper corpus and the six reviewer cutoffs, with reproducible outputs whose reported numbers match the JSON files on disk.

## Phases
1. [complete] Create shared `evaluation/validation_common.py` (strict hit, strict-rel hit, lenient hit, Wilson 95% CI, annotated examples) + `evaluation/test_validation_common.py`. Refactor C3 to import it instead of keeping a third copy of the hit check. Coordinate with the C5 task so C5/C6 import the same module.
2. [complete] Refactor `component3/component3_retrospective_validation.py`:
   - `--source` selects cutoff-local views (`preprocessing/output/{DOMAIN}_{cutoff}_{train,test}/`) by default; whole-corpus mode kept only as a legacy comparison flag.
   - Cutoffs become NLP {2021,2022,2023}, COVID {2020,2021,2022} (6 runs), not 2019/2020/2021.
   - Strict hit (both canonical IDs extracted from the same test paper) is primary; strict-rel (typed relation in test relations) and lenient token overlap are secondary columns. Use the train-only crosswalk for labels.
   - Remove silent embedding auto-detection: `--scoring {cooccurrence,embedding}` explicit, default cooccurrence (the paper's Table III baseline). Embedding mode must assert that its CSVs match the active corpus/ID space. Add the max-2-pairs-per-entity diversity cap to any ranked path.
   - Add `n=75`, Wilson 95% CI, hit-definition and data-source fields to JSON + Markdown.
3. [complete] Regenerate all 6 runs into a clean `component3/output/`. Verify counts/schema/spot-check a strict hit, then delete the superseded 2019/2020/2021 reports (user's standing output-lifecycle rule overrides the older `output_v2/` side-by-side suggestion). Normalize the lowercase `validation_nlp_cutoff2021.*` filename.
4. [complete] Rewrite `component3/README.md` and `COMPONENT3_REPORT.md` from the regenerated JSONs: methodology, 6 cutoffs, strict vs lenient numbers with CIs, coverage limits, and the note that old numbers are superseded.
5. [complete] Optional last: wire Tab 4 of the dashboard to call the corrected validator (real-data button) — only after phases 1–4 are verified.
6. [complete] Final verification: `py_compile`, CLI smoke test, all 6 JSONs parse, paper counts match 2,800/1,200, no stale outputs remain, docs numbers == JSON numbers.

## Decisions / constraints
- Data source: cutoff-local views are verified consistent with active C2 outputs (manifest SHA-256 == SHA-256 of `component2_entity_relation_extraction/output/NLP_{entities,extracted,relations}.json`, `rebuild_after_reextraction: true`).
- Coverage limit: NLP 2021 test entities mapped to train IDs = 10,875/27,334 (39.8%). Strict hits can only be scored on mapped pairs; report this, do not treat as failure.
- Dashboard embedding CSVs are dated 2026-09-26 (old 1,400/840 corpus) while C2 outputs are 2026-11-27 (new 2,800/1,200). They must not silently drive C3 scoring.
- `dashboard/gap_engine.py:96–99` uses the Δ/trajectory score, which reviewer item C4 says was never in the evaluated pipeline. Embedding mode must label this explicitly as a dashboard-path ablation.
- No retraining, no S2 API calls, no changes to C2 scripts in this task.

## Errors encountered
| Error | Attempt | Resolution |
|---|---|---|
| Docs quote 75 gaps / 57.3% NLP & 17.3% COVID at 2021; JSONs show 45 gaps / 57.78% & 37.78% (embedding method) | 1 | Diagnosed: 4 older runs = co-occurrence path (`scoring_method: null`), 2 newer = silent embedding path on stale CSVs. Fix in phase 2. |
| First co-occurrence rewrite produced 0 candidates | 1 | Candidate pairs and "connected" edges came from the same relation records; changed co-mention to come from extracted entities, edges from typed relations. |
| Stale-embedding guard based on ID overlap failed (94% overlap) | 2 | Canonical ID namespaces are reused across corpora; switched to file-mtime guard against active cutoff views. Guard now raises with dated error. |
| Cleanup deleted the freshly generated NLP-2021 reports | 1 | macOS filesystem is case-insensitive: unlinking `validation_nlp_cutoff2021.*` also removed `validation_NLP_cutoff2021.*`. Re-ran NLP-2021 after cleanup; final output dir re-verified (12 files, all new schema). |
| Old `validation_NLP_cutoff2020.*` survived (not a reviewer cutoff) | 1 | Detected by anomalous JSON size during final listing; deleted. |
