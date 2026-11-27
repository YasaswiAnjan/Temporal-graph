# Changes made — data collection phase

**Project:** `/Users/anjan/Desktop/sdp`
**Started / completed:** 2026-11-25
**Reference:** `REVIEWER_CHANGES_CODEWISE.md` (C10.2, C10.3, C11)
**Scope:** data collection only. No changes to C2–C6 or the manuscript.

**Update 26 Nov 2026:** `data_collection/data_v1/` was deleted after verification — it was an exact duplicate of the active sampled JSONs, and its only unique file was an older, shorter copy of `SAMPLING_REPORT.md`. Only the active 2,800/1,200 sample remains. The snapshot description below is historical.

This log records what was found, what was changed, and what was verified. Files changed: 1 script + 3 markdown files; outputs regenerated in place with old versions snapshotted first.

## State found on arrival (important)

`REVIEWER_CHANGES_CODEWISE.md` states the corpus is 1,400 NLP / 840 COVID. That was true of the submitted baseline but **not** of this working copy: on arrival `sdp/data_collection/` already contained 2,800 NLP / 1,200 COVID sampled files (timestamp 25 Nov 19:22:34), and `06_preprocess_and_sample.py` already contained the C11 changes (`--covid-per-subtopic`, run-aware seed/targets in the report). My first read returned a stale 809-line copy of the script; a fresh check showed the live file at 821 lines, modified 19:20:32. No claim is made that I authored those pre-existing edits — the diff against `/Users/anjan/Desktop/capstone_sep_15/` is recorded below as the state I verified.

## Changes applied by me in this session

1. **Snapshot of submitted-state outputs** → `data_collection/data_v1/`
   - Copied 8 NLP + 7 COVID `*_sampled.json` files and `SAMPLING_REPORT.md` → `data_collection/data_v1/SAMPLING_REPORT_v1.md`.
   - Reason: C11 step 1 requires a snapshot before `save_and_report` overwrites sampled files in place.
2. **`data_collection/scripts/06_preprocess_and_sample.py` — added source-distribution reporting** (C10.3 / R3-Q3, which was still missing)
   - Inserted a "Sampled Source Distribution per Year" table into `save_and_report`, counting `source` per year for both domains.
   - Inserted an explicit corpus-composition note: NLP sampled 100% ACL, COVID OpenAlex + S2 CS API, "multi-source" applies to harvesting only.
   - No change to sampling logic, quality scoring, dedup, or seeds.
3. **Regenerated all sampled outputs** with the exact C11 Option A parameters:
   ```
   /opt/anaconda3/bin/python3 data_collection/scripts/06_preprocess_and_sample.py \
     --nlp-target 400 --covid-target 200 --covid-per-subtopic 29 --seed 42
   ```
   - 7 NLP year files + `nlp_corpus_sampled.json` (2,800), 6 COVID year files + `covid_corpus_sampled.json` (1,200), and `SAMPLING_REPORT.md`.
   - Replaced the old active outputs in place; old versions remain only in `data_v1/`.
4. **New file `data_collection/SUPERSET_CHECK.md`** — superset proof, per-year counts, SHA-256 reproducibility check, sampled source/subtopic composition, and the caveat that C2–C6 outputs are still from the old corpus.
5. **New file `CHANGES_MADE_DATA_COLLECTION.md`** (this file) and plan files under `.planning/2026-11-25-data-collection/`.

## Pre-existing script changes verified (C11 — not authored by me here)

Diff of `sdp` script against the submitted baseline in `capstone_sep_15`:
- `save_and_report`: derives `run_seed`, `nlp_target`, `covid_target`, `covid_per_subtopic` from the report dicts instead of hardcoded module constants; report text now shows the actual targets/seed.
- `main()`: new `--covid-per-subtopic` argument (default 20), passed into `sample_covid_domain`; CLI print line reports it.
- `--seed` already existed in the baseline (C10.2 is satisfied; no edit needed).

## Verification performed

- Superset vs submitted corpus: NLP 1,400/1,400 unique normalized titles retained; COVID 839/839 unique titles retained (the submitted sample had one duplicate title with two paper IDs). `missing_from_current = 0` for both.
- Byte-identical re-run: SHA-256 of `nlp_corpus_sampled.json`, `covid_corpus_sampled.json`, `acl_anthology_2021_sampled.json`, `covid_harvested_2021_sampled.json` unchanged after regeneration. Only `SAMPLING_REPORT.md` hash changed, as expected from the new section.
- Active output directories contain only files timestamped with the new run — no stale outputs in active paths.
- `python ... --help` smoke test lists all four arguments.
- Python syntax check on the edited script: clean.

## Outstanding / next phase (not done here)

- Components 2–6 still hold outputs derived from the old 1,400/840 corpus. They must be re-run before any revised paper number is quoted (`REVIEWER_CHANGES_CODEWISE.md` C11 step 4).
- C10.2's "sampling sensitivity" (multiple seeds) was not run — it requires regenerating downstream extraction/graphs per seed; report the limitation rather than pretending.
- Corpus diversity is not fixed by enlargement: NLP remains 100% ACL; COVID remains OpenAlex + S2; subtopic quotas for contact tracing/chatbots cannot be filled from the current pool.
