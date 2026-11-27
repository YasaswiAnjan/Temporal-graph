# Changes made — C1 cutoff-local views (Component 2)

**Project:** `/Users/anjan/Desktop/sdp`
**Date:** 2026-11-25
**Reference:** `REVIEWER_CHANGES_CODEWISE.md` §C1
**Scope:** Component 2 scripts + new cutoff views. **No model training, no re-extraction, no changes to Components 3–6 or the paper.**

## Why this is the C1 fix

The submitted paper canonicalized entity surface forms over the **whole corpus**. A gap list built at cutoff 2021 therefore used canonical IDs and surface forms derived from 2022–2024 papers — future information. This script rebuilds canonicalization per cutoff using only papers with `year <= cutoff`.

## What "train" and "test" mean here

For each (domain, cutoff):
- **`*_train/`** = papers with `year <= cutoff`. Canonicalization runs **only** on these. This is what the pipeline may see when it builds the gap list.
- **`*_test/`** = papers with `year > cutoff` (holdout). Used **only** for the retrospective validation check. Their mentions are mapped onto train-derived canonical IDs; a mention never seen in train gets `canonical_id=None` and `mapped_in_train=false`. No test paper ever creates or changes a canonical node.

This is the train/test divide requested: the training side defines the concept space, the testing side is the untouched holdout used to score results.

## Changes applied

### 1. `normalize_entities.py` — BOTH trees
(`component2_entity_relation_extraction/scripts/` and `com2_using_3models/scripts/`)
- Added `import argparse`.
- `cluster_domain(entities, threshold=FUZZY_THRESHOLD)` — threshold is now a parameter instead of a hardcoded global (also enables C7 τ ∈ {0.75, 0.85, 0.95}).
- `main()` gained `--input-dir`, `--output-dir`, `--threshold`, `--domain`. With no arguments the behaviour is identical to before (whole corpus, in place).

### 2. `build_cutoff_views.py` — NEW, in BOTH trees
Builds 12 view pairs (3 NLP cutoffs × 2 domains + 3 COVID cutoffs; i.e. 6 cutoffs × 2 views). Each view has entities/relations/extracted JSONs, the train-derived normalization map, a crosswalk (`canonical_id -> most frequent surface form`, train-only), and a manifest with counts, year ranges, source SHA-256s, and four leak-check flags. Runtime assertions abort on any violation.

### 3. `extract_relations_scibert.py:128` — BOTH trees
`AutoModel.from_pretrained(model_name, use_safetensors=True)` → `use_safetensors=False`. Same base-model issue already fixed in the NER trainer; this one was left broken until now.

## Generated outputs (verified)

`preprocessing/output/{DOMAIN}_{cutoff}_{train,test}/` for NLP cutoffs 2021/2022/2023 and COVID 2020/2021/2022.

| Domain cutoff | train papers | train entities | test papers | test entities | test mapped to train IDs |
|---|---:|---:|---:|---:|---:|
| NLP 2021 | 800 | 15,414 | 600 | 13,049 | 4,696 / 13,049 |
| NLP 2022 | 1,000 | 19,614 | 400 | 8,849 | 3,600 / 8,849 |
| NLP 2023 | 1,200 | 23,946 | 200 | 4,517 | 2,022 / 4,517 |
| COVID 2020 | 280 | 3,345 | 560 | 8,573 | 3,308 / 8,573 |
| COVID 2021 | 420 | 5,229 | 420 | 6,689 | 2,763 / 6,689 |
| COVID 2022 | 560 | 7,508 | 280 | 4,410 | 1,934 / 4,410 |

## Verification performed

- All six cutoff manifests report `no_future_paper_in_train`, `train_test_paper_ids_disjoint`, `test_canonical_ids_subset_of_train`, `crosswalk_complete` = **true** (asserted in code, then read back).
- NLP 2021 train years = 2018–2021; test years = 2022–2024.
- **The fix changes real IDs:** of 8,825 normalized forms present in both the whole-corpus map and the 2021 train-only map, **8,776 (99.4%) received a different canonical ID**. This proves the leak was real and is removed.
- All test canonical IDs are a subset of the train map; no test-created ID entered the train view.
- `py_compile` passed on all edited scripts; `--help` works for both new CLIs.

## Important limitations

- These views were built from the **current** C2 outputs, which are the old 1,400 NLP / 840 COVID extraction. After your friend returns the new 2,800/1,200 extraction outputs, **re-run** `build_cutoff_views.py --force`; each manifest records source SHA-256s and `rebuild_after_reextraction: true`.
- At NLP 2021 only 4,696/13,049 (36%) of holdout mentions map onto train canonical IDs. That is expected — a concept first appearing after the cutoff cannot be known at the cutoff — but it limits how many strict hits can be scored. Report it as a coverage limit, not a failure.
- C5 still reads whole-corpus canonical IDs. Adding `--canonical-source` to `component5/01,02,03,04` is required to actually *consume* these views; that is a C5 change and was not made here because you scoped this phase to Component 2.
- No `--threshold` sensitivity run was performed (τ = 75/85/95) — the flag exists, the runs are C7 and remain pending.
