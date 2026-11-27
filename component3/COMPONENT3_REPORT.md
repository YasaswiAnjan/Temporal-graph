# COMPONENT 3 REPORT — Retrospective Gap Validation

**Contribution 3 of the Temporal Research Gap Detection pipeline.**  
**Status:** rewritten 2026-11-27 from the six regenerated JSON reports in `output/`. All numbers below trace to those files; the earlier 2019–2021 / 75-gap narrative was superseded and its outputs removed.

---

## Methodology

### Input

C1 cutoff-local views built from the active 2,800 NLP / 1,200 COVID extraction
(`preprocessing/output/{DOMAIN}_{cutoff}_{train,test}/`). Each view contains
`{DOMAIN}_entities.json`, `{DOMAIN}_relations.json`, `{DOMAIN}_extracted.json`,
a train-only canonical crosswalk and a manifest of leak checks. For every run
the manifest reports `no_future_paper_in_train`, `train_test_paper_ids_disjoint`,
`test_canonical_ids_subset_of_train`, `crosswalk_complete` = **true**.

- `*_train/`: papers with `year ≤ cutoff`; canonical IDs come from these papers only.
- `*_test/`: papers with `year > cutoff`; mentions mapped onto train IDs. Unmapped
  mentions carry `canonical_id=None` / `mapped_in_train=false` and can never
  create a node or score a strict hit.

### Process

1. Keep entities appearing in ≥ `min_papers` (default 3) train papers.
2. Candidate gaps = canonical pairs co-mentioned in a train paper but with no
   typed relation edge anywhere in G(cutoff). Rank by number of pre-cutoff
   co-mentions; take the top `top_k = 75`.
3. On the untouched test view compute three hit flags per pair using the shared
   `evaluation/validation_common.py`:
   - `hit_strict` (primary): both IDs extracted from the same later paper;
   - `hit_strict_rel`: a typed relation between them in a later paper
     (`no_relation` excluded);
   - `hit_lenient` (Eq. 18, secondary): ≥4-char surface tokens from both appear
     in a later paper's title. Cutoff views do not carry abstracts, so this is
     title-only and **weaker** than the original abstract-based check.
4. Report hits, misses, Wilson 95% CI at n=75, and the test-entity mapping
   coverage for each (domain, cutoff).

### Cutoffs and parameters

| Domain | Cutoffs | Train window | Test window |
|---|---|---|---|
| NLP (ACL/arXiv) | 2021, 2022, 2023 | 2018–c | c+1–2024 |
| COVID-19 (CS-adjacent) | 2020, 2021, 2022 | 2019–c | c+1–2024 |

`top_k=75`, `min_papers=3`, `alpha=0.0` (reserved for the opt-in embedding mode).

---

## Results

### NLP (ACL/arXiv)

| Cutoff | Train entities / relations | Train / test papers | Test IDs mapped | Strict hits | Strict rate [95% CI] | Strict-rel | Lenient |
|---:|---:|---:|---:|---:|---|---:|---:|
| 2021 | 14,254 / 26,893 | 1,600 / 1,200 | 39.8% | 70/75 | **93.3%** [85.3, 97.1] | 19/75 | 48/75 |
| 2022 | 17,556 / 33,953 | 2,000 / 800 | 43.5% | 68/75 | **90.7%** [82.0, 95.4] | 11/75 | 41/75 |
| 2023 | 20,864 / 41,508 | 2,400 / 400 | 45.5% | 49/75 | **65.3%** [54.0, 75.1] | 4/75 | 43/75 |

Strict hits fall sharply at the 2023 cutoff (65.3%): the holdout shrinks from
1,200 to 400 papers, so fewer later papers can contain both concepts. The CIs
do not overlap between 2021 and 2023.

### COVID-19 (CS-adjacent)

| Cutoff | Train entities / relations | Train / test papers | Test IDs mapped | Strict hits | Strict rate [95% CI] | Strict-rel | Lenient |
|---:|---:|---:|---:|---:|---|---:|---:|
| 2020 | 3,257 / 3,730 | 400 / 800 | 37.0% | 67/75 | **89.3%** [80.3, 94.5] | 23/75 | 23/75 |
| 2021 | 4,515 / 5,729 | 600 / 600 | 40.6% | 67/75 | **89.3%** [80.3, 94.5] | 16/75 | 27/75 |
| 2022 | 5,837 / 8,473 | 800 / 400 | 42.0% | 64/75 | **85.3%** [75.6, 91.6] | 5/75 | 34/75 |

COVID strict rates are close to NLP's despite a smaller corpus; strict-rel drops
from 23/75 to 5/75 as the holdout shortens. Lenient is consistently the lowest
metric because it uses title tokens only.

### Cross-domain comparison

| Metric | NLP | COVID |
|---|---|---|
| Corpus papers | 2,800 | 1,200 |
| Strict rate across cutoffs | 93.3 → 90.7 → 65.3% | 89.3 → 89.3 → 85.3% |
| Best strict-rel | 19/75 (2021) | 23/75 (2020) |
| Test-entity mapping coverage | 39.8–45.5% | 37.0–42.0% |
| Leak checks in all six manifests | all true | all true |

---

## What this validates — and what it does not

1. **Co-mentioned pairs persist.** Frequent pre-cutoff co-mentions without a
   typed edge are very often extracted again in later papers. That is a real,
   reproducible property of the corpus, not a random artefact.
2. **Typed relations are rarer.** Strict-rel (4–23/75) is the honest estimate of
   "a relation actually formed later." The large gap between strict and
   strict-rel shows co-extraction is a weak proxy for gap closure.
3. **Holdout length matters.** Both domains lose hits when the post-cutoff
   window shrinks; this is a coverage effect, not a domain-quality ranking.
4. **No embedding claim.** This run scores a co-occurrence baseline. It does
   **not** validate the dual-channel fused ranker in Component 5. Use these
   numbers as the baseline row in the paper's results table, not as the main
   method's hit rate.
5. **No random baseline here.** The random/own-pool baselines belong to
   `component5/baselines.py` + `eval_all.py`; they are not part of this script.

---

## Limitations

- **Ranking proxy:** top-75 by co-mention count is dominated by generic pairs
  ("models"/"language models"), which inflates strict co-extraction. A
  diversity cap is applied only in the opt-in embedding path.
- **Coverage ceiling:** only 37–46% of test entity mentions map to train IDs.
  A concept first appearing after the cutoff cannot be scored; this is a
  conservative limit, not a failed hit.
- **Lenient is title-only:** cutoff views omit abstracts. Do not compare these
  lenient numbers with the older abstract-based 2019–2021 reports.
- **`alpha` is unused** in the default path; it is only passed to the embedding
  ranker, which dashboard's `gap_engine.py` scores with the trajectory Δ term
  (a dashboard-path ablation, not the paper's Eq. 12).
- **No `output_v2/` copy:** per the project output-lifecycle convention, the
  superseded 2019/2020/2021 reports were deleted after the six new runs were
  verified. Earlier numbers remain only in Version control history / old logs.
- **Run-to-run variance:** the default path is deterministic (fixed sort order,
  no sampling); the old "±2 hits" note applied to the removed path and no
  longer holds.

---

## Files and reproduction

```text
component3/
├── component3_retrospective_validation.py
├── COMPONENT3_REPORT.md
├── README.md
└── output/
    ├── validation_NLP_cutoff2021.{json,md}
    ├── validation_NLP_cutoff2022.{json,md}
    ├── validation_NLP_cutoff2023.{json,md}
    ├── validation_COVID_cutoff2020.{json,md}
    ├── validation_COVID_cutoff2021.{json,md}
    └── validation_COVID_cutoff2022.{json,md}
```

```bash
cd /Users/anjan/Desktop/sdp/component3
for cutoff in 2021 2022 2023; do
  /opt/anaconda3/bin/python3 component3_retrospective_validation.py \
    --domain "NLP (ACL/arXiv)" --cutoff "$cutoff"
done
for cutoff in 2020 2021 2022; do
  /opt/anaconda3/bin/python3 component3_retrospective_validation.py \
    --domain "COVID-19 (CS-adjacent)" --cutoff "$cutoff"
done
/opt/anaconda3/bin/python3 -m unittest evaluation/test_validation_common.py -v
```

## Next steps

1. Port this co-occurrence ranker into `component5/baselines.py` so the paper's
   main table uses the same strict hit definition, n=75, pool and CIs.
2. Dashboard exports have been regenerated from the active corpus (2026-11-27);
   run Component 3 with `--scoring embedding` and compare against these six baselines.
3. Add a generic-pair filter / same-sentence strict variant to reduce the
   inflation from frequent concepts.
4. Extend the holdout if post-2024 data becomes available.
