# Findings — Component 3 audit (2026-11-27)

## What is actually in `component3/`
- One script: `component3_retrospective_validation.py` (570 lines). Two scoring modes: co-occurrence heuristic fallback, and `gap_engine.rank_gaps()` on dashboard embedding CSVs. It silently picks embeddings when CSVs exist (lines 252–264).
- Six output pairs under `output/` (2019/2020/2021 × NLP/COVID) + `README.md` + `COMPONENT3_REPORT.md`. No other code.

## Evidence: docs disagree with files
| File | `candidate_gaps_scored` | hits | hit_rate | scoring_method |
|---|---:|---:|---:|---|
| `validation_NLP_cutoff2019.json` | 75 | 50 | 66.67% | null (cooccurrence) |
| `validation_NLP_cutoff2020.json` | 75 | 44 | 58.67% | null (cooccurrence) |
| `validation_nlp_cutoff2021.json` | 45 | 26 | 57.78% | embedding |
| `validation_COVID_cutoff2019.json` | 0 | 0 | 0% | null |
| `validation_COVID_cutoff2020.json` | 75 | 14 | 18.67% | null |
| `validation_COVID_cutoff2021.json` | 45 | 17 | 37.78% | embedding |
- `COMPONENT3_REPORT.md` claims 75 scored at every cutoff and 57.3% NLP / 17.3% COVID at 2021. Those numbers match the older co-occurrence regime, not the two current 2021 files. `README.md` likewise quotes 75/43 and 75/13.
- `validation_nlp_cutoff2021.*` uses lowercase `nlp` while the other five use uppercase `NLP`.

## Evidence: stale embeddings drive the newest results
- `dashboard/exports/node2vec_nlp_2021.csv` and `specter2_nlp_2021.csv` mtime = 2026-09-26; `component2_entity_relation_extraction/output/NLP_extracted.json` mtime = 2026-11-27.
- Active C2 corpus = 2,800 NLP / 1,200 COVID papers (verified by reading `year` on every record in both `*_extracted.json`); dashboard CSVs predate it and come from the submitted 1,400/840 corpus.
- 9 of the 10 top hits in `validation_nlp_cutoff2021.md` contain the same entity `canon_Method_02349` — the diversity cap in reviewer item C2 is not applied.
- `dashboard/gap_engine.py:96–99` ranks by `sim_t * max(0, sim_t - sim_t-1)` (trajectory term); reviewer item C4 says this term was never in the evaluated pipeline.

## Evidence: leakage in the current data path
- `component3_retrospective_validation.py:43,62–70` reads whole-corpus `component2_entity_relation_extraction/output/`; canonical IDs and surface forms therefore see post-cutoff papers (reviewer C1).
- Correct inputs already exist: `preprocessing/output/{NLP_2021,2022,2023}_{train,test}/`, `{COVID_2020,2021,2022}_{train,test}/` with crosswalks and leak-check manifests.
- NLP 2021 manifest: source 59,862 entities / 2,800 papers / 49,563 relations; train 1,600 papers (2018–2021), test 1,200 papers (2022–2024), 10,875/27,334 test entities mapped to train IDs, 3,895 test relations with both endpoints mapped. SHA-256s match the active C2 output files exactly.

## Required changes traced to source
1. C1 — consume cutoff-local train/test views; six reviewer cutoffs. (`REVIEWER_CHANGES_CODEWISE.md` lines 60–81, 38)
2. C5 — strict hit is primary; shared `evaluation/validation_common.py`; Wilson 95% CI; ≥10 seeds where sampling is used; co-occurrence baseline at all 6 cutoffs. (lines 178–221, 378)
3. C4 — do not silently use the dashboard Δ/trajectory score. (lines 158–175)
4. C9 — α=0 is the headline elsewhere; C3's unused `alpha=0.5` should be documented as reserved, not reported as tuned. (lines 277–283)
5. Output lifecycle — verify new outputs, then delete old ones; keep only new (`CONVENTIONS.md`).

## Post-implementation findings (2026-11-27)
- Old and new canonical IDs share the same `canon_<TYPE>_<NNNNN>` namespace, so 94% of stale embedding CSV IDs match cutoff-train IDs. ID overlap is NOT a valid provenance check; file mtime against the active view is.
- Default co-occurrence candidate pool is dominated by frequent generic pairs (e.g. "models"/"language models"), producing 65–93% strict co-extraction but only 4–23/75 strict-rel hits. Report strict-rel as the relational-gap-closure evidence.
- Embedding mode was exercised with `--allow-stale-embeddings --alpha 0.5` into a scratch dir: it runs mechanically (75 gaps) but scores strict=0/75 and lenient=32% because the old CSV IDs point into a different concept space. The mtime guard is therefore required, not cosmetic; a valid embedding comparison needs regenerated exports.
- macOS filesystem is case-insensitive: unlinking `validation_nlp_cutoff2021.*` also removed `validation_NLP_cutoff2021.*`. Never delete a case-variant of a freshly generated output on this host without re-checking the directory.

## Not in scope for this task
- Reviewer work-package "C3" (score fusion in `component5/04_fuse_and_rank.py`) — different component.
- C2 velocity, relation-F1 re-measurement, dashboard exports regeneration, paper edits.
