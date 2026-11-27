# Superset / reproducibility check — data collection (25 Nov 2026)

**Baseline (submitted corpus):** `/Users/anjan/Desktop/capstone_sep_15/data_collection/data` — 1,400 NLP + 840 COVID
**Current (sdp working copy):** `/Users/anjan/Desktop/sdp/data_collection/data` — 2,800 NLP + 1,200 COVID
**Method:** normalized-title key = lowercase, non-alphanumerics → single spaces, stripped.

**Update 26 Nov 2026:** `data_collection/data_v1/` was deleted after verification (exact duplicate of the active sampled JSONs plus an older copy of the sampling report). The baseline comparison above used the separate `capstone_sep_15` tree and is unaffected.

## Result

| Domain | Submitted | Current | Unique keys matched | Keys missing from current | Verdict |
|---|---:|---:|---:|---:|---|
| NLP | 1,400 | 2,800 | 1,400 / 1,400 | **0** | Strict superset ✓ |
| COVID | 840 | 1,200 | 839 / 839 unique | **0** | Superset ✓ |

The submitted COVID sample contained one duplicate normalized title — "A deep learning algorithm using CT images to screen for Corona Virus Disease (COVID-19)" appeared twice (two distinct `paper_id` values). Matching is therefore reported on 839 unique keys, all of which survive in the new sample. The duplicate itself is also still represented in the current sample after re-ranking.

## Per-year counts (submitted → current)

| Domain | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---:|---:|---:|---:|---:|---:|---:|
| NLP | 200 → 400 | 200 → 400 | 200 → 400 | 200 → 400 | 200 → 400 | 200 → 400 | 200 → 400 |
| COVID | n/a | 140 → 200 | 140 → 200 | 140 → 200 | 140 → 200 | 140 → 200 | 140 → 200 |

## Reproducibility (same seed 42, same targets)

Re-ran `06_preprocess_and_sample.py --nlp-target 400 --covid-target 200 --covid-per-subtopic 29 --seed 42` and compared SHA-256 before/after:

| File | Before = After |
|---|---|
| `nlp_corpus_sampled.json` | `188ff69e…a295bf` ✓ |
| `covid_corpus_sampled.json` | `444e9d3e…ad353` ✓ |
| `acl_anthology_2021_sampled.json` | `a087a4c3…dac89` ✓ |
| `covid_harvested_2021_sampled.json` | `4d38db4b…ea02ed` ✓ |
| `SAMPLING_REPORT.md` | changed — expected, new source-distribution section added |

## Sampled source composition (from report, verified by direct JSON count)

- NLP: **100% ACL Anthology** in all seven years (0 arXiv in the final sample, despite raw arXiv files present).
- COVID: OpenAlex + Semantic Scholar CS API only (2019: 197+3; 2020: 166+34; 2022: 160+40; 2021/2023/2024: 200 OpenAlex).
- Subtopics remain skewed: misinformation 420, NLP 281, epidemiology 233, health informatics 221, social media 40, chatbots 3, contact tracing 2 (total 1,200). Setting a 29/subtopic quota does not help the two thin subtopics — backfill from misinformation/health-informatics fills the year targets. Do not claim subtopic balance in the paper.

## Old outputs

Submitted-state sampled files were copied to `data_collection/data_v1/` before regeneration (8 NLP + 7 COVID files + `SAMPLING_REPORT_v1.md`). Active output paths contain only the new 2,800/1,200 files (all timestamps 25 Nov 19:22/after re-run) — no stale outputs remain in active locations.

## Caveat

This checks the **corpus**, not the downstream pipeline. Components 2–6 in `sdp/` still hold outputs derived from the old 1,400/840 sample; they must be regenerated before any revised result is quoted.
