# Component 3 — Retrospective Gap Validation

**Contribution 3 of the Temporal Research Gap Detection pipeline.**

Checks whether candidate gaps found before a cutoff reappear in the untouched
post-cutoff literature. The script now reads **C1 cutoff-local train/test views**
(`preprocessing/output/{DOMAIN}_{cutoff}_{train,test}/`), so no canonical ID or
surface form from a future paper can enter gap scoring.

---

## What it does

1. **Load** the `*_train/` view (papers with `year ≤ cutoff`, canonicalised on
   those papers only) and the `*_test/` holdout (`year > cutoff`, mentions
   mapped onto train IDs).
2. **Score gaps** at the cutoff: entity pairs that were co-mentioned in
   pre-cutoff papers but have **no typed relation edge** in cumulative G(cutoff).
   Top 75 by pre-cutoff co-mention count (`min_papers=3`).
3. **Check the holdout** with three hit definitions from the shared
   `evaluation/validation_common.py`:
   - **strict (primary)** — both canonical IDs extracted from one later paper;
   - **strict-rel** — a typed relation between them in a later paper;
   - **lenient (Eq. 18, secondary)** — surface tokens from both appear in one
     later paper's title (cutoff views omit abstracts).
4. **Report** JSON + Markdown with n=75, hit counts and Wilson 95% CIs.

---

## Run it

Use `/opt/anaconda3/bin/python3` (the project interpreter), from the project root:

```bash
cd component3
/opt/anaconda3/bin/python3 component3_retrospective_validation.py \
  --domain "NLP (ACL/arXiv)" --cutoff 2021

# all six reviewer cutoffs
for cutoff in 2021 2022 2023; do
  /opt/anaconda3/bin/python3 component3_retrospective_validation.py \
    --domain "NLP (ACL/arXiv)" --cutoff "$cutoff"
done
for cutoff in 2020 2021 2022; do
  /opt/anaconda3/bin/python3 component3_retrospective_validation.py \
    --domain "COVID-19 (CS-adjacent)" --cutoff "$cutoff"
done
```

| Flag | Default | Meaning |
|---|---|---|
| `--domain` | `NLP (ACL/arXiv)` | One of the two `config.DOMAINS` keys |
| `--cutoff` | `2021` | NLP: 2021/2022/2023; COVID: 2020/2021/2022 |
| `--top_k` | `75` | Gaps evaluated (n for the Wilson CI) |
| `--min_papers` | `3` | Minimum papers an entity must appear in |
| `--alpha` | `0.0` | Fusion weight; reserved except in embedding mode |
| `--source` | `cutoff` | `cutoff` = leak-free views; `whole` = legacy whole-corpus comparison |
| `--scoring` | `cooccurrence` | `embedding` = ranked gaps from dashboard CSVs (explicit opt-in) |
| `--allow-stale-embeddings` | off | Override the CSV-vs-view timestamp guard (legacy only) |
| `--output` | `./output/` | Directory for JSON + Markdown reports |

Embedding mode refuses to run when the per-cutoff `dashboard/exports/*.csv` files
are older than the active C2/cutoff views. Old exports share the same canonical
ID namespace, so ID overlap alone cannot detect staleness — the guard uses file
timestamps and reads `node2vec_{domain}_cutoff{c}_{y}.csv` /
`specter2_{domain}_cutoff{c}.csv`.

---

## Results (2,800 NLP + 1,200 COVID papers; strict hit, n=75)

| Domain | Cutoff | Strict hits | Strict rate (95% CI) | Strict-rel | Lenient |
|---|---:|---:|---|---:|---:|
| NLP | 2021 | 70/75 | **93.3%** [85.3, 97.1] | 19/75 | 48/75 |
| NLP | 2022 | 68/75 | **90.7%** [82.0, 95.4] | 11/75 | 41/75 |
| NLP | 2023 | 49/75 | **65.3%** [54.0, 75.1] | 4/75 | 43/75 |
| COVID | 2020 | 67/75 | **89.3%** [80.3, 94.5] | 23/75 | 23/75 |
| COVID | 2021 | 67/75 | **89.3%** [80.3, 94.5] | 16/75 | 27/75 |
| COVID | 2022 | 64/75 | **85.3%** [75.6, 91.6] | 5/75 | 34/75 |

**Read these carefully.** The candidate pool is ranked by how often two
concepts were *co-mentioned*, so the top 75 are frequent generic pairs
(e.g. "models" ⟷ "language models"). A strict hit means those concepts were
extracted again together later — not that a paper meaningfully bridged a
research gap. The **strict-rel** column (4–23/75) is the much stricter evidence
that a typed relation actually formed, and is the number to use when claiming
relational gap closure. Pre-cutoff co-occurrence ranking is a baseline, not the
project's fused embedding ranker.

Details, coverage limits and per-run numbers: [`COMPONENT3_REPORT.md`](COMPONENT3_REPORT.md).

---

## Dashboard vs Component 3

| Mode | Data source | Gap signal | Hit check |
|---|---|---|---|
| Dashboard demo (Tab 4) | `dashboard/exports/*.csv` (synthetic embeddings) | Fused similarity × trajectory Δ | Abstract token overlap |
| Component 3 (default) | C1 cutoff-local train/test views | Pre-cutoff co-mention, no typed edge | Strict canonical-ID co-extraction |

The dashboard's Tab 4 "Run real-data validation" button calls this module's
`validate_with_real_data()` and displays the strict hit rate with its CI.

---

## Files

```text
component3/
├── component3_retrospective_validation.py   # CLI + library
├── COMPONENT3_REPORT.md                     # full methodology and results
├── README.md                                # this file
└── output/
    ├── validation_NLP_cutoff202{1,2,3}.{json,md}
    └── validation_COVID_cutoff202{0,1,2}.{json,md}
```

Shared hit definitions live in `../evaluation/validation_common.py`; unit tests:
```bash
/opt/anaconda3/bin/python3 -m unittest evaluation/test_validation_common.py -v
```

## Dependencies

`pandas`, `networkx`, plus `dashboard/config.py`, `data_loader.py` and
`gap_engine.py` (embedding mode only), imported via `sys.path`. No GPU, no
trained models, no network calls.

## Future work

- Dashboard exports have been regenerated from the active corpus (2026-11-27);
  compare the embedding-ranked path against this co-occurrence baseline at all
  six cutoffs with `--scoring embedding`.
- Add the co-occurrence ranker to `component5/baselines.py` so the same pool and
  hit definitions are used in the paper's main results table.
- Tighten the candidate definition (same-sentence co-mention, or exclude generic
  pairs) so the strict rate is not dominated by frequent concepts.
