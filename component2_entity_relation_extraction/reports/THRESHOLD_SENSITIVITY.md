# Canonicalisation threshold sensitivity (τ = 75 / 85 / 95)

**Scope:** Component 2 only. Generated 26 Nov 2026 from the friend's returned
2,800 NLP / 1,200 COVID extraction outputs (`c2_full_bundle/.../output/`).
No training or re-extraction was involved.

Commands used (script in each C2 tree, outputs in separate directories):

```bash
python normalize_entities.py --input-dir <bundle output> --output-dir <scratch>/norm75 --threshold 75
python build_cutoff_views.py --source-dir <bundle output> --out-dir preprocessing/output_tau75 --threshold 75 --force
# same for 85 (staged, verified, then promoted into preprocessing/output/) and 95
```

## 1. Whole-corpus canonicalisation

| τ | NLP surface → canonical | COVID surface → canonical |
|---|---|---|
| 75 | 29,099 → **15,841** (13,258 merges) | 9,779 → **6,948** (2,831 merges) |
| **85 (paper setting)** | 29,099 → **24,195** (4,904 merges) | 9,779 → **8,688** (1,091 merges) |
| 95 | 29,099 → **27,599** (1,500 merges) | 9,779 → **9,384** (395 merges) |

Lowering τ from 85 to 75 merges 8,354 more NLP surface forms; raising it to 95
removes 3,404 NLP merges. The canonical ID space is strongly τ-dependent.

## 2. Per-cutoff train-view canonical entities

| Domain cutoff | τ=75 | τ=85 (live) | τ=95 |
|---|---|---|---|
| NLP 2021 | 9,858 | 14,254 | 16,008 |
| NLP 2022 | 11,868 | 17,556 | 19,860 |
| NLP 2023 | 13,770 | 20,864 | 23,756 |
| COVID 2020 | 2,932 | 3,257 | 3,395 |
| COVID 2021 | 3,927 | 4,515 | 4,751 |
| COVID 2022 | 4,903 | 5,837 | 6,222 |

All six cutoffs exist at every τ. Each view's manifest records its threshold.

## 3. Leak checks and holdout coverage (all three τ)

For all 36 views across the three sweeps: train years ≤ cutoff, test years >
cutoff, train/test paper IDs disjoint, test canonical IDs ⊆ train IDs, source
SHA-256 matches the new extracted files, and crosswalks are complete in train
views (test views intentionally have none). Holdout entity coverage is
**independent of τ** — exact `normalized_form` matching is used:

| Cutoff | Holdout entities mapped to train IDs |
|---|---|
| NLP 2021 | 10,875 / 27,334 (39.8%) |
| NLP 2022 | 8,103 / 18,614 (43.5%) |
| NLP 2023 | 4,339 / 9,541 (45.5%) |
| COVID 2020 | 4,902 / 13,231 (37.0%) |
| COVID 2021 | 4,178 / 10,290 (40.6%) |
| COVID 2022 | 2,920 / 6,946 (42.0%) |

Unmapped holdout mentions are surface forms never seen pre-cutoff; no new
canonical ID is created for them (C1 rule).

## 4. Holdout relation endpoints (bug fixed before these runs)

The old `build_cutoff_views.py` resolved holdout relation endpoints from the
train-only entity map, leaving every `train_canonical_source/target` as `None`.
The builder now resolves them from the holdout entities' train-derived IDs.
Relations with **both** endpoints mapped, per cutoff (identical across τ):

| Cutoff | Both endpoints mapped | Total holdout relations |
|---|---|---|
| NLP 2021 | 3,895 | 22,670 |
| NLP 2022 | 3,102 | 15,610 |
| NLP 2023 | 1,635 | 8,055 |
| COVID 2020 | 1,243 | 10,565 |
| COVID 2021 | 1,223 | 8,566 |
| COVID 2022 | 979 | 5,822 |

Counts were also checked directly on the live view JSONs, not only in the manifests.
These are the values after the **second** bundle arrived (trained relation classifier).
The earlier 2,155/1,770/996 and 889/835/574 counts came from the heuristic-relation
bundle and are superseded; all 36 views were rebuilt from the new outputs.

## 5. What this sweep does not yet answer

C7 also asks for two-annotator κ and "% of top-75 gaps with ≥1 erroneous
entity". Those require the evaluated gap list (Component 5/6) and human
annotation, so they are out of scope here. This file reports the C2-side
canonicalisation sensitivity only. No `annotation/` directory was created.

## Output locations

- Live τ=85 views: `preprocessing/output/{DOMAIN}_{cutoff}_{train,test}/`
- τ=75 views: `preprocessing/output_tau75/`
- τ=95 views: `preprocessing/output_tau95/`

The previous τ=85 views (built from the old 1,400/840 corpus) were verified
against and then removed before the new ones were promoted.
