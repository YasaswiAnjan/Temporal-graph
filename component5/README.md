# Component 5 — Dual-Channel Temporal Gap Detection Engine (revised)

**Status:** rebuilt and verified 2026-11-27 from C1 cutoff-local views.
**Model stack:** unchanged — SciBERT (upstream), SPECTER v1 `allenai/specter` (768-d), Node2Vec (128-d). No retraining, no model substitution, no SPECTER2/context enrichment.
**Inputs:** six train/test view pairs in `preprocessing/output/{DOMAIN}_{CUTOFF}_{train,test}/`.
**Outputs:** `component5/output/` (198 files; regenerated, superseded outputs removed).
**Python:** `/opt/anaconda3/bin/python3` (3.12). CPU-only on this machine.

---

## 1. What changed from the submitted pipeline

| Item | Submitted | Now |
|---|---|---|
| Canonical IDs | whole-corpus (leaks post-cutoff names) | cutoff-local, train-only (`C1`) |
| Slices | 13 whole-corpus years | 24 per-year slices inside 6 cutoff views |
| Fusion | padded vector addition (Eq. 10) | `α·cos_struct + (1−α)·cos_sem` (`--fusion-mode score`, primary) |
| Headline α | 0.5 | 0.0 (semantic-only); 0.5 kept as fusion control |
| Hit definition | lenient token co-mention only | **strict primary** (both mapped IDs extracted from one later paper), lenient secondary, strict-rel diagnostic |
| Baselines | random from α=0.5 top-75 | token-overlap, co-occurrence, embedding-only, temporal-LP, random — each from its own pool |
| Statistics | 3 seeds, no CIs | 10 seeds, Wilson 95% CI on every rate, paired McNemar in `statistics.md` |
| Trajectory | dashboard only | separate ablation row, never merged into the sweep |

---

## 2. Architecture

```
preprocessing/output/{DOMAIN}_{CUTOFF}_train/   (C1 views, validated)
    ├── 01_build_slices.py      → 24 cumulative DiGraph slices (per year inside each cutoff)
    ├── 02_structural_embeddings.py → Node2Vec 128-d + chained Procrustes WITHIN each view
    ├── 03_semantic_embeddings.py   → SPECTER v1 768-d per (domain, cutoff), train-view names
    ├── 04_fuse_and_rank.py         → score fusion + FAISS top-20 → 500 gaps per (cutoff, α)
    │                                  + traj maps + candidate pools for baselines
    └── 05_evaluate.py / eval_all.py → strict evaluation, ablations, CIs, McNemar
```

`common.py` holds all paths, the `CutoffView.validate()` assertions (manifest leak flags,
source SHA-256, counts, year bounds, crosswalk completeness, endpoint resolution), and
atomic JSON writes. No script merges NLP and COVID. Canonical IDs are cutoff-local;
compare pairs by the per-cutoff crosswalk `surface_form`, never by raw ID across cutoffs.

---

## 3. Run order

Everything is driven by `--canonical-source` (or `COMP5_CANONICAL_SOURCE`). Set
`COMP5_OUTPUT_DIR` to a staging directory if you want to verify before replacing outputs.

```bash
cd /Users/anjan/Desktop/sdp
export SRC=/Users/anjan/Desktop/sdp/preprocessing/output
# export COMP5_OUTPUT_DIR=/Users/anjan/Desktop/sdp/component5/output_stage

/opt/anaconda3/bin/python3 component5/01_build_slices.py        --canonical-source "$SRC" --force
/opt/anaconda3/bin/python3 component5/02_structural_embeddings.py --canonical-source "$SRC" --force
/opt/anaconda3/bin/python3 component5/03_semantic_embeddings.py  --canonical-source "$SRC" --batch-size 32 --force
/opt/anaconda3/bin/python3 component5/04_fuse_and_rank.py       --canonical-source "$SRC" --force
/opt/anaconda3/bin/python3 component5/05_evaluate.py            --canonical-source "$SRC" --force
/opt/anaconda3/bin/python3 component5/eval_all.py               --canonical-source "$SRC" --force
```

Selective: `--domain NLP|COVID`, `--cutoff <year>` (01–05, eval_all), `--alpha` (04),
`--fusion-mode score|padded|concat_proj` (04). `--force` rewrites cached artifacts.
Full rebuild on this machine: ~50 min (Node2Vec ~25 min, SPECTER ~15 min, rest ~5 min).

**SPECTER note:** the model repo ships `pytorch_model.bin` only, so 03 loads with
`use_safetensors=False`; TensorFlow is disabled via `TRANSFORMERS_NO_TF=1` because its
lazy import hangs here. Weights are cached locally (sha256 `a260abd9…`, 419,803,023 bytes).
These are environment/format fixes — the weights and architecture are official SPECTER v1.

---

## 4. Outputs (verified counts)

```
component5/output/
├── slices/                  24 *.gpickle   ({domain}_{cutoff}_slice_{year})
├── embeddings/structural/   24 .npy + 24 id_map.json + structural_build_log.json
├── embeddings/semantic/      6 .npy + 6 id_map.json + semantic_build_log.json
├── gaps/                    30 gaps + 30 meta + 30 traj + 6 candidate pools (+6 meta)
├── ablation_{NLP,COVID}.json/.md
├── top_gaps_{NLP,COVID}_latest.json
├── statistics.json / statistics.md
├── slices_build_log.json, full_run.log
```

Gap records keep the original field names (`entity_a`, `entity_b`, `structural_score`,
`semantic_score`, `fused_score`, `alpha`, `year=cutoff`); meta records add `fusion_mode`.
Cutoffs: NLP 2021/2022/2023, COVID 2020/2021/2022. `TOP_K_EVAL=75`, `GAP_TOP_N=500`,
FAISS top-20, near-duplicate thresholds 0.75 (Levenshtein) / 0.90 (token-set), seeds 1–10.

---

## 5. Results — strict hit (PRIMARY), 95% Wilson CI

Lenient (secondary) rates and strict-rel are in `ablation_{domain}.json` and `statistics.md`.

| Setting | NLP 2021 | NLP 2022 | NLP 2023 | COVID 2020 | COVID 2021 | COVID 2022 |
|---|---|---|---|---|---|---|
| α=0 headline | 2.7% (2/75) | 0.0% | 0.0% | 13.3% (10/75) | 13.3% (10/75) | 14.7% (11/75) |
| α=0.5 control | 0.0% | 0.0% | 0.0% | 2.7% (2/75) | 0.0% | 0.0% |
| trajectory | 4.0% (3/75) | 2.7% (2/75) | 0.0% | 12.0% (9/75) | 16.0% (12/75) | 12.0% (9/75) |
| random (10 seeds) | 0/750 | 0/750 | 0/750 | 0/750 | 0/750 | 1/750 |

Lenient remains high (e.g. NLP α=0: 96.0/92.0/90.7%; COVID α=0: 94.7/94.7/89.3%),
which quantifies how much of the old 90%+ result was name co-mention rather than
materialization. **Coverage limit:** only 6–21 of each cutoff's top-75 pairs have both
canonical IDs mapped onto holdout papers (37–46% of holdout mentions map to train IDs),
so strict rates are bounded well below 100%. This is a property of the C1 views, not a
scoring bug; it must be reported as a limitation.

---

## 6. Design decisions

- **Score fusion** uses exact channel cosines; a weighted padded vector is only the FAISS
  retrieval proxy for the top-20 shortlist. `padded` and `concat_proj` remain as tagged
  ablation modes; the primary field name `fused_score` is unchanged for downstream readers.
- **Zero-vector entities** are excluded before indexing — they cannot rank but previously
  occupied neighbour slots.
- **Procrustes alignment** is chained within a cutoff view only (first year is the anchor);
  canonical IDs are not stable across cutoffs, so no cross-view alignment is attempted.
- **Near-duplicate filter** (unchanged): most frequent train-view surface form; lowercase +
  strip non-alphanumerics with Levenshtein ≥ 0.75 OR lowercase token-set ratio ≥ 0.90.
- **Caching / `--force`**: stages skip completed outputs; `--force` rewrites them. All JSON
  is written atomically (`.tmp` → `os.replace`).
- **Degenerate slices**: <10 nodes get a zero placeholder; <2 nodes produce no gaps;
  every stage seeds numpy/random/torch and Node2Vec with 42.
- **Evaluation** imports `evaluation/validation_common.py` — no inline duplicated hit checks.
  Trajectory is `fused_score × max(0, fused_score − score_{cutoff−1})`, re-ranked top-75.

---

## 7. Verification performed (2026-11-27)

- All six `CutoffView.validate()` checks PASS; no record with `year > cutoff` in any slice.
- Artifact counts: 24 slices, 24 structural, 6 semantic, 30 gaps/metas/traj, 6 candidate pools.
- Every gap ID belongs to that cutoff's train crosswalk; every meta has `fusion_mode=score`.
- Score fusion recomputed from the two channel cosines matches `fused_score` within 0.002.
- Trajectory maps non-empty for all 30 (cutoff, α) combinations.
- `evaluation/test_validation_common.py`: 7/7 unit tests pass.
- Smoke run on COVID 2020 and full six-cutoff rebuild both finished `EXIT=0`.
- Superseded whole-corpus outputs were deleted after verification (CONVENTIONS.md).

## 8. Files

`common.py`, `01_build_slices.py`, `02_structural_embeddings.py`, `03_semantic_embeddings.py`,
`04_fuse_and_rank.py`, `05_evaluate.py`, `baselines.py`, `eval_all.py`, `README.md`,
`working_log.md`, `output/`.

## 9. Downstream follow-ups (not done here)

- `component6/` still reads whole-corpus C5 gap filenames and uses the fixed `(2022, 2024)`
  velocity window; it needs cutoff-local gaps + rolling window before any C6 number is current.
- `dashboard/exports/*.csv` — regenerated from the active 2,800/1,200 corpus on
  2026-11-27 (see `dashboard/BUILD.md`); no longer the submitted 1,400/840 artifacts.
- Paper Table II / `PROJECT_REPORT_SECTIONS.md` historical tables must use the corrected C5 numbers.
