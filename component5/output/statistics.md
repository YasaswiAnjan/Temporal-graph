# Component 5 — Validation statistics (strict hit PRIMARY)

**Generated:** 2026-11-27T12:10:49  
**Top-K per setting:** 75  
**Seeds:** [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]  
**Canonical source:** `/Users/anjan/Desktop/sdp/preprocessing/output`  
**Headline:** alpha=0.0; alpha=0.5 is the fusion control.  

Strict = both mapped canonical IDs extracted from one post-cutoff paper.  Lenient = Eq. 18 token co-mention (secondary).  strict-rel = typed relation in a later paper (reported only where test relations exist).  Every rate carries a 95% Wilson interval.  Each setting's top-75 comes from its own pool; no comparator cell borrows another setting's pool.

---

## NLP — cutoff 2021

| Setting | Pool | Strict (PRIMARY) | 95% CI | Lenient | strict-rel |
|---|---|---:|---|---:|---:|
| 0.0 | `NLP_2021_alpha0.json` | 2.7% (2/75) | [0.7%–9.2%] | 96.0% | 0.0% |
| 0.25 | `NLP_2021_alpha0.25.json` | 0.0% (0/75) | [0.0%–4.9%] | 84.0% | 0.0% |
| 0.5 | `NLP_2021_alpha0.5.json` | 0.0% (0/75) | [0.0%–4.9%] | 82.7% | 0.0% |
| 0.75 | `NLP_2021_alpha0.75.json` | 0.0% (0/75) | [0.0%–4.9%] | 52.0% | 0.0% |
| 1.0 | `NLP_2021_alpha1.json` | 0.0% (0/75) | [0.0%–4.9%] | 5.3% | 0.0% |
| trajectory | `NLP_2021_alpha0_traj.json` | **4.0% (3/75)** | [1.4%–11.1%] | 89.3% | 0.0% |
| token_overlap | `NLP_2021_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 84.0% | 0.0% |
| cooccurrence | `NLP_2021_candidates.json` | 0.0% (0/6) | [0.0%–39.0%] | 16.7% | 0.0% |
| embedding_only | `NLP_2021_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 82.7% | 0.0% |
| temporal_link_prediction | `NLP_2021_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 49.3% | 0.0% |
| random_baseline | `NLP_2021_candidates.json` | 0.0% (0/750) | [0.0%–0.5%] | 45.6% | — |
| structural_only | `NLP_2021_alpha1.json` | 0.0% (0/75) | [0.0%–4.9%] | 5.3% | 0.0% |
| semantic_only | `NLP_2021_alpha0.json` | 2.7% (2/75) | [0.7%–9.2%] | 96.0% | 0.0% |

### Paired McNemar — chi2 (p) on shared top-75 pair keys

Cell = chi2 (p), `n_shared` = pairs common to both settings' own top-75. `b` = row hit / column miss, `c` = row miss / column hit. The random baseline has no fixed matched set and is N/A.  structural_only/semantic_only are labelled aliases of alpha=1/0.

| row \ col | 0.0 | 0.25 | 0.5 | 0.75 | 1.0 | trajectory | token_overlap | cooccurrence | embedding_only | temporal_link_prediction | random_baseline | structural_only | semantic_only |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=6] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=1] | n/a | n/a | n/a | 0.00 (1.000) [n=75] |
| 0.25 | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=48] | 0.00 (1.000) [n=9] | n/a | n/a | 0.00 (1.000) [n=8] | n/a | 0.00 (1.000) [n=48] | 0.00 (1.000) [n=1] | n/a | n/a | 0.00 (1.000) [n=2] |
| 0.5 | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=48] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=21] | n/a | n/a | 0.00 (1.000) [n=8] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=3] | n/a | n/a | 0.00 (1.000) [n=1] |
| 0.75 | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=9] | 0.00 (1.000) [n=21] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=3] | n/a | 0.00 (1.000) [n=2] | n/a | 0.00 (1.000) [n=21] | 0.00 (1.000) [n=13] | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=1] |
| 1.0 | n/a | n/a | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a |
| trajectory | 0.00 (1.000) [n=6] | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=6] |
| token_overlap | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=8] | 0.00 (1.000) [n=8] | 0.00 (1.000) [n=2] | n/a | n/a | 0.00 (1.000) [n=75] | n/a | 0.00 (1.000) [n=8] | n/a | n/a | n/a | 0.00 (1.000) [n=1] |
| cooccurrence | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=6] | n/a | n/a | n/a | n/a | n/a |
| embedding_only | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=48] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=21] | n/a | n/a | 0.00 (1.000) [n=8] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=3] | n/a | n/a | 0.00 (1.000) [n=1] |
| temporal_link_prediction | n/a | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=13] | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=75] | n/a | n/a | n/a |
| random_baseline | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| structural_only | n/a | n/a | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a |
| semantic_only | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=6] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=1] | n/a | n/a | n/a | 0.00 (1.000) [n=75] |

---

## NLP — cutoff 2022

| Setting | Pool | Strict (PRIMARY) | 95% CI | Lenient | strict-rel |
|---|---|---:|---|---:|---:|
| 0.0 | `NLP_2022_alpha0.json` | 0.0% (0/75) | [0.0%–4.9%] | 92.0% | 0.0% |
| 0.25 | `NLP_2022_alpha0.25.json` | 0.0% (0/75) | [0.0%–4.9%] | 85.3% | 0.0% |
| 0.5 | `NLP_2022_alpha0.5.json` | 0.0% (0/75) | [0.0%–4.9%] | 78.7% | 0.0% |
| 0.75 | `NLP_2022_alpha0.75.json` | 0.0% (0/75) | [0.0%–4.9%] | 40.0% | 0.0% |
| 1.0 | `NLP_2022_alpha1.json` | 0.0% (0/75) | [0.0%–4.9%] | 38.7% | 0.0% |
| trajectory | `NLP_2022_alpha0_traj.json` | **2.7% (2/75)** | [0.7%–9.2%] | 85.3% | 0.0% |
| token_overlap | `NLP_2022_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 85.3% | 0.0% |
| cooccurrence | `NLP_2022_candidates.json` | 0.0% (0/4) | [0.0%–49.0%] | 75.0% | 0.0% |
| embedding_only | `NLP_2022_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 78.7% | 0.0% |
| temporal_link_prediction | `NLP_2022_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 48.0% | 0.0% |
| random_baseline | `NLP_2022_candidates.json` | 0.0% (0/750) | [0.0%–0.5%] | 49.2% | — |
| structural_only | `NLP_2022_alpha1.json` | 0.0% (0/75) | [0.0%–4.9%] | 38.7% | 0.0% |
| semantic_only | `NLP_2022_alpha0.json` | 0.0% (0/75) | [0.0%–4.9%] | 92.0% | 0.0% |

### Paired McNemar — chi2 (p) on shared top-75 pair keys

Cell = chi2 (p), `n_shared` = pairs common to both settings' own top-75. `b` = row hit / column miss, `c` = row miss / column hit. The random baseline has no fixed matched set and is N/A.  structural_only/semantic_only are labelled aliases of alpha=1/0.

| row \ col | 0.0 | 0.25 | 0.5 | 0.75 | 1.0 | trajectory | token_overlap | cooccurrence | embedding_only | temporal_link_prediction | random_baseline | structural_only | semantic_only |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=1] | n/a | n/a | n/a | 0.00 (1.000) [n=8] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] |
| 0.25 | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=39] | 0.00 (1.000) [n=6] | n/a | n/a | 0.00 (1.000) [n=4] | n/a | 0.00 (1.000) [n=39] | n/a | n/a | n/a | 0.00 (1.000) [n=1] |
| 0.5 | n/a | 0.00 (1.000) [n=39] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=20] | n/a | n/a | 0.00 (1.000) [n=2] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=3] | n/a | n/a | n/a |
| 0.75 | n/a | 0.00 (1.000) [n=6] | 0.00 (1.000) [n=20] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=2] | n/a | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=20] | 0.00 (1.000) [n=6] | n/a | 0.00 (1.000) [n=2] | n/a |
| 1.0 | n/a | n/a | n/a | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=75] | n/a | 0.00 (1.000) [n=1] | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a |
| trajectory | 0.00 (1.000) [n=8] | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=8] |
| token_overlap | n/a | 0.00 (1.000) [n=4] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=75] | n/a | 0.00 (1.000) [n=2] | n/a | n/a | 0.00 (1.000) [n=1] | n/a |
| cooccurrence | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=4] | n/a | n/a | n/a | n/a | n/a |
| embedding_only | n/a | 0.00 (1.000) [n=39] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=20] | n/a | n/a | 0.00 (1.000) [n=2] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=3] | n/a | n/a | n/a |
| temporal_link_prediction | n/a | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=6] | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=75] | n/a | n/a | n/a |
| random_baseline | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| structural_only | n/a | n/a | n/a | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=75] | n/a | 0.00 (1.000) [n=1] | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a |
| semantic_only | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=1] | n/a | n/a | n/a | 0.00 (1.000) [n=8] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] |

---

## NLP — cutoff 2023

| Setting | Pool | Strict (PRIMARY) | 95% CI | Lenient | strict-rel |
|---|---|---:|---|---:|---:|
| 0.0 | `NLP_2023_alpha0.json` | 0.0% (0/75) | [0.0%–4.9%] | 90.7% | 0.0% |
| 0.25 | `NLP_2023_alpha0.25.json` | 0.0% (0/75) | [0.0%–4.9%] | 74.7% | 0.0% |
| 0.5 | `NLP_2023_alpha0.5.json` | 0.0% (0/75) | [0.0%–4.9%] | 68.0% | 0.0% |
| 0.75 | `NLP_2023_alpha0.75.json` | 0.0% (0/75) | [0.0%–4.9%] | 40.0% | 0.0% |
| 1.0 | `NLP_2023_alpha1.json` | 0.0% (0/75) | [0.0%–4.9%] | 21.3% | 0.0% |
| trajectory | `NLP_2023_alpha0_traj.json` | 0.0% (0/75) | [0.0%–4.9%] | 77.3% | 0.0% |
| token_overlap | `NLP_2023_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 76.0% | 0.0% |
| cooccurrence | `NLP_2023_candidates.json` | 0.0% (0/8) | [0.0%–32.4%] | 50.0% | 0.0% |
| embedding_only | `NLP_2023_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 68.0% | 0.0% |
| temporal_link_prediction | `NLP_2023_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 37.3% | 0.0% |
| random_baseline | `NLP_2023_candidates.json` | 0.0% (0/750) | [0.0%–0.5%] | 46.4% | — |
| structural_only | `NLP_2023_alpha1.json` | 0.0% (0/75) | [0.0%–4.9%] | 21.3% | 0.0% |
| semantic_only | `NLP_2023_alpha0.json` | 0.0% (0/75) | [0.0%–4.9%] | 90.7% | 0.0% |

### Paired McNemar — chi2 (p) on shared top-75 pair keys

Cell = chi2 (p), `n_shared` = pairs common to both settings' own top-75. `b` = row hit / column miss, `c` = row miss / column hit. The random baseline has no fixed matched set and is N/A.  structural_only/semantic_only are labelled aliases of alpha=1/0.

| row \ col | 0.0 | 0.25 | 0.5 | 0.75 | 1.0 | trajectory | token_overlap | cooccurrence | embedding_only | temporal_link_prediction | random_baseline | structural_only | semantic_only |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=7] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] |
| 0.25 | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=42] | 0.00 (1.000) [n=4] | n/a | n/a | 0.00 (1.000) [n=8] | n/a | 0.00 (1.000) [n=42] | 0.00 (1.000) [n=1] | n/a | n/a | n/a |
| 0.5 | n/a | 0.00 (1.000) [n=42] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=19] | n/a | n/a | 0.00 (1.000) [n=3] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=5] | n/a | n/a | n/a |
| 0.75 | n/a | 0.00 (1.000) [n=4] | 0.00 (1.000) [n=19] | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=19] | 0.00 (1.000) [n=2] | n/a | n/a | n/a |
| 1.0 | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a |
| trajectory | 0.00 (1.000) [n=7] | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=7] |
| token_overlap | n/a | 0.00 (1.000) [n=8] | 0.00 (1.000) [n=3] | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=1] | n/a | n/a | n/a |
| cooccurrence | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=8] | n/a | n/a | n/a | n/a | n/a |
| embedding_only | n/a | 0.00 (1.000) [n=42] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=19] | n/a | n/a | 0.00 (1.000) [n=3] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=5] | n/a | n/a | n/a |
| temporal_link_prediction | n/a | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=2] | n/a | n/a | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=75] | n/a | n/a | n/a |
| random_baseline | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| structural_only | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a |
| semantic_only | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=7] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] |

---

## COVID — cutoff 2020

| Setting | Pool | Strict (PRIMARY) | 95% CI | Lenient | strict-rel |
|---|---|---:|---|---:|---:|
| 0.0 | `COVID_2020_alpha0.json` | **13.3% (10/75)** | [7.4%–22.8%] | 94.7% | 0.0% |
| 0.25 | `COVID_2020_alpha0.25.json` | 4.0% (3/75) | [1.4%–11.1%] | 68.0% | 0.0% |
| 0.5 | `COVID_2020_alpha0.5.json` | 2.7% (2/75) | [0.7%–9.2%] | 50.7% | 2.7% |
| 0.75 | `COVID_2020_alpha0.75.json` | 2.7% (2/75) | [0.7%–9.2%] | 26.7% | 2.7% |
| 1.0 | `COVID_2020_alpha1.json` | 0.0% (0/75) | [0.0%–4.9%] | 16.0% | 0.0% |
| trajectory | `COVID_2020_alpha0_traj.json` | 12.0% (9/75) | [6.4%–21.3%] | 78.7% | 1.3% |
| token_overlap | `COVID_2020_candidates.json` | 2.7% (2/75) | [0.7%–9.2%] | 92.0% | 0.0% |
| cooccurrence | `COVID_2020_candidates.json` | 10.5% (2/19) | [2.9%–31.4%] | 36.8% | 0.0% |
| embedding_only | `COVID_2020_candidates.json` | 2.7% (2/75) | [0.7%–9.2%] | 50.7% | 2.7% |
| temporal_link_prediction | `COVID_2020_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 28.0% | 0.0% |
| random_baseline | `COVID_2020_candidates.json` | 0.0% (0/750) | [0.0%–0.5%] | 20.3% | — |
| structural_only | `COVID_2020_alpha1.json` | 0.0% (0/75) | [0.0%–4.9%] | 16.0% | 0.0% |
| semantic_only | `COVID_2020_alpha0.json` | **13.3% (10/75)** | [7.4%–22.8%] | 94.7% | 0.0% |

### Paired McNemar — chi2 (p) on shared top-75 pair keys

Cell = chi2 (p), `n_shared` = pairs common to both settings' own top-75. `b` = row hit / column miss, `c` = row miss / column hit. The random baseline has no fixed matched set and is N/A.  structural_only/semantic_only are labelled aliases of alpha=1/0.

| row \ col | 0.0 | 0.25 | 0.5 | 0.75 | 1.0 | trajectory | token_overlap | cooccurrence | embedding_only | temporal_link_prediction | random_baseline | structural_only | semantic_only |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=14] | 0.00 (1.000) [n=7] | 0.00 (1.000) [n=3] | n/a | 0.00 (1.000) [n=20] | 0.00 (1.000) [n=9] | n/a | 0.00 (1.000) [n=7] | n/a | n/a | n/a | 0.00 (1.000) [n=75] |
| 0.25 | 0.00 (1.000) [n=14] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=43] | 0.00 (1.000) [n=16] | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=8] | 0.00 (1.000) [n=18] | n/a | 0.00 (1.000) [n=43] | 0.00 (1.000) [n=2] | n/a | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=14] |
| 0.5 | 0.00 (1.000) [n=7] | 0.00 (1.000) [n=43] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=37] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=10] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=4] | n/a | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=7] |
| 0.75 | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=16] | 0.00 (1.000) [n=37] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=4] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=5] | n/a | 0.00 (1.000) [n=37] | 0.00 (1.000) [n=7] | n/a | 0.00 (1.000) [n=4] | 0.00 (1.000) [n=3] |
| 1.0 | n/a | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=4] | 0.00 (1.000) [n=75] | n/a | n/a | n/a | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=4] | n/a | 0.00 (1.000) [n=75] | n/a |
| trajectory | 0.00 (1.000) [n=20] | 0.00 (1.000) [n=8] | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=2] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=6] | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=5] | n/a | n/a | n/a | 0.00 (1.000) [n=20] |
| token_overlap | 0.00 (1.000) [n=9] | 0.00 (1.000) [n=18] | 0.00 (1.000) [n=10] | 0.00 (1.000) [n=5] | n/a | 0.00 (1.000) [n=6] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=10] | 0.00 (1.000) [n=1] | n/a | n/a | 0.00 (1.000) [n=9] |
| cooccurrence | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=19] | n/a | n/a | n/a | n/a | n/a |
| embedding_only | 0.00 (1.000) [n=7] | 0.00 (1.000) [n=43] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=37] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=10] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=4] | n/a | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=7] |
| temporal_link_prediction | n/a | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=4] | 0.00 (1.000) [n=7] | 0.00 (1.000) [n=4] | n/a | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=4] | 0.00 (1.000) [n=75] | n/a | 0.00 (1.000) [n=4] | n/a |
| random_baseline | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| structural_only | n/a | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=4] | 0.00 (1.000) [n=75] | n/a | n/a | n/a | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=4] | n/a | 0.00 (1.000) [n=75] | n/a |
| semantic_only | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=14] | 0.00 (1.000) [n=7] | 0.00 (1.000) [n=3] | n/a | 0.00 (1.000) [n=20] | 0.00 (1.000) [n=9] | n/a | 0.00 (1.000) [n=7] | n/a | n/a | n/a | 0.00 (1.000) [n=75] |

---

## COVID — cutoff 2021

| Setting | Pool | Strict (PRIMARY) | 95% CI | Lenient | strict-rel |
|---|---|---:|---|---:|---:|
| 0.0 | `COVID_2021_alpha0.json` | 13.3% (10/75) | [7.4%–22.8%] | 94.7% | 0.0% |
| 0.25 | `COVID_2021_alpha0.25.json` | 1.3% (1/75) | [0.2%–7.2%] | 65.3% | 0.0% |
| 0.5 | `COVID_2021_alpha0.5.json` | 0.0% (0/75) | [0.0%–4.9%] | 46.7% | 0.0% |
| 0.75 | `COVID_2021_alpha0.75.json` | 2.7% (2/75) | [0.7%–9.2%] | 33.3% | 2.7% |
| 1.0 | `COVID_2021_alpha1.json` | 0.0% (0/75) | [0.0%–4.9%] | 17.3% | 0.0% |
| trajectory | `COVID_2021_alpha0_traj.json` | **16.0% (12/75)** | [9.4%–25.9%] | 93.3% | 0.0% |
| token_overlap | `COVID_2021_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 81.3% | 0.0% |
| cooccurrence | `COVID_2021_candidates.json` | 0.0% (0/29) | [0.0%–11.7%] | 24.1% | 0.0% |
| embedding_only | `COVID_2021_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 46.7% | 0.0% |
| temporal_link_prediction | `COVID_2021_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 36.0% | 0.0% |
| random_baseline | `COVID_2021_candidates.json` | 0.0% (0/750) | [0.0%–0.5%] | 20.9% | — |
| structural_only | `COVID_2021_alpha1.json` | 0.0% (0/75) | [0.0%–4.9%] | 17.3% | 0.0% |
| semantic_only | `COVID_2021_alpha0.json` | 13.3% (10/75) | [7.4%–22.8%] | 94.7% | 0.0% |

### Paired McNemar — chi2 (p) on shared top-75 pair keys

Cell = chi2 (p), `n_shared` = pairs common to both settings' own top-75. `b` = row hit / column miss, `c` = row miss / column hit. The random baseline has no fixed matched set and is N/A.  structural_only/semantic_only are labelled aliases of alpha=1/0.

| row \ col | 0.0 | 0.25 | 0.5 | 0.75 | 1.0 | trajectory | token_overlap | cooccurrence | embedding_only | temporal_link_prediction | random_baseline | structural_only | semantic_only |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=21] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=1] | n/a | n/a | n/a | 0.00 (1.000) [n=75] |
| 0.25 | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=39] | 0.00 (1.000) [n=15] | n/a | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=13] | n/a | 0.00 (1.000) [n=39] | 0.00 (1.000) [n=1] | n/a | n/a | 0.00 (1.000) [n=2] |
| 0.5 | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=39] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=39] | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=5] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=1] |
| 0.75 | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=15] | 0.00 (1.000) [n=39] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=11] | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=39] | 0.00 (1.000) [n=3] | n/a | 0.00 (1.000) [n=11] | 0.00 (1.000) [n=1] |
| 1.0 | n/a | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=11] | 0.00 (1.000) [n=75] | n/a | n/a | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=75] | n/a |
| trajectory | 0.00 (1.000) [n=21] | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=2] | n/a | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=2] | n/a | 0.00 (1.000) [n=2] | n/a | n/a | n/a | 0.00 (1.000) [n=21] |
| token_overlap | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=13] | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=3] | n/a | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=75] | n/a | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=3] | n/a | n/a | 0.00 (1.000) [n=1] |
| cooccurrence | n/a | n/a | n/a | 0.00 (1.000) [n=1] | n/a | n/a | n/a | 0.00 (1.000) [n=29] | n/a | n/a | n/a | n/a | n/a |
| embedding_only | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=39] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=39] | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=5] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=1] |
| temporal_link_prediction | n/a | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=3] | n/a | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=75] | n/a | 0.00 (1.000) [n=1] | n/a |
| random_baseline | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| structural_only | n/a | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=11] | 0.00 (1.000) [n=75] | n/a | n/a | n/a | 0.00 (1.000) [n=3] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=75] | n/a |
| semantic_only | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=21] | 0.00 (1.000) [n=1] | n/a | 0.00 (1.000) [n=1] | n/a | n/a | n/a | 0.00 (1.000) [n=75] |

---

## COVID — cutoff 2022

| Setting | Pool | Strict (PRIMARY) | 95% CI | Lenient | strict-rel |
|---|---|---:|---|---:|---:|
| 0.0 | `COVID_2022_alpha0.json` | **14.7% (11/75)** | [8.4%–24.4%] | 89.3% | 0.0% |
| 0.25 | `COVID_2022_alpha0.25.json` | 0.0% (0/75) | [0.0%–4.9%] | 53.3% | 0.0% |
| 0.5 | `COVID_2022_alpha0.5.json` | 0.0% (0/75) | [0.0%–4.9%] | 44.0% | 0.0% |
| 0.75 | `COVID_2022_alpha0.75.json` | 0.0% (0/75) | [0.0%–4.9%] | 34.7% | 0.0% |
| 1.0 | `COVID_2022_alpha1.json` | 0.0% (0/75) | [0.0%–4.9%] | 8.0% | 0.0% |
| trajectory | `COVID_2022_alpha0_traj.json` | 12.0% (9/75) | [6.4%–21.3%] | 94.7% | 0.0% |
| token_overlap | `COVID_2022_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 89.3% | 0.0% |
| cooccurrence | `COVID_2022_candidates.json` | 0.0% (0/23) | [0.0%–14.3%] | 21.7% | 0.0% |
| embedding_only | `COVID_2022_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 44.0% | 0.0% |
| temporal_link_prediction | `COVID_2022_candidates.json` | 0.0% (0/75) | [0.0%–4.9%] | 41.3% | 0.0% |
| random_baseline | `COVID_2022_candidates.json` | 0.1% (1/750) | [0.0%–0.8%] | 18.7% | — |
| structural_only | `COVID_2022_alpha1.json` | 0.0% (0/75) | [0.0%–4.9%] | 8.0% | 0.0% |
| semantic_only | `COVID_2022_alpha0.json` | **14.7% (11/75)** | [8.4%–24.4%] | 89.3% | 0.0% |

### Paired McNemar — chi2 (p) on shared top-75 pair keys

Cell = chi2 (p), `n_shared` = pairs common to both settings' own top-75. `b` = row hit / column miss, `c` = row miss / column hit. The random baseline has no fixed matched set and is N/A.  structural_only/semantic_only are labelled aliases of alpha=1/0.

| row \ col | 0.0 | 0.25 | 0.5 | 0.75 | 1.0 | trajectory | token_overlap | cooccurrence | embedding_only | temporal_link_prediction | random_baseline | structural_only | semantic_only |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=17] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] |
| 0.25 | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=44] | 0.00 (1.000) [n=16] | n/a | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=11] | n/a | 0.00 (1.000) [n=44] | 0.00 (1.000) [n=1] | n/a | n/a | n/a |
| 0.5 | n/a | 0.00 (1.000) [n=44] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=38] | 0.00 (1.000) [n=2] | n/a | 0.00 (1.000) [n=8] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=5] | n/a | 0.00 (1.000) [n=2] | n/a |
| 0.75 | n/a | 0.00 (1.000) [n=16] | 0.00 (1.000) [n=38] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=5] | n/a | 0.00 (1.000) [n=4] | n/a | 0.00 (1.000) [n=38] | 0.00 (1.000) [n=8] | n/a | 0.00 (1.000) [n=5] | n/a |
| 1.0 | n/a | n/a | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=75] | n/a | n/a | n/a | 0.00 (1.000) [n=2] | n/a | n/a | 0.00 (1.000) [n=75] | n/a |
| trajectory | 0.00 (1.000) [n=17] | 0.00 (1.000) [n=1] | n/a | n/a | n/a | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=17] |
| token_overlap | n/a | 0.00 (1.000) [n=11] | 0.00 (1.000) [n=8] | 0.00 (1.000) [n=4] | n/a | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=8] | 0.00 (1.000) [n=4] | n/a | n/a | n/a |
| cooccurrence | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=23] | n/a | n/a | n/a | n/a | n/a |
| embedding_only | n/a | 0.00 (1.000) [n=44] | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=38] | 0.00 (1.000) [n=2] | n/a | 0.00 (1.000) [n=8] | n/a | 0.00 (1.000) [n=75] | 0.00 (1.000) [n=5] | n/a | 0.00 (1.000) [n=2] | n/a |
| temporal_link_prediction | n/a | 0.00 (1.000) [n=1] | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=8] | n/a | n/a | 0.00 (1.000) [n=4] | n/a | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=75] | n/a | n/a | n/a |
| random_baseline | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| structural_only | n/a | n/a | 0.00 (1.000) [n=2] | 0.00 (1.000) [n=5] | 0.00 (1.000) [n=75] | n/a | n/a | n/a | 0.00 (1.000) [n=2] | n/a | n/a | 0.00 (1.000) [n=75] | n/a |
| semantic_only | 0.00 (1.000) [n=75] | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=17] | n/a | n/a | n/a | n/a | n/a | n/a | 0.00 (1.000) [n=75] |

---

## Interpretation notes

- Wilson 95% score interval on n=75 per setting; the pooled random row uses n=75 x seeds and treats draws as binomial (an approximation).
- McNemar compares settings on the intersection of their own top-75 pair keys; it never scores a pair against another setting's pool.
- alpha=0 (semantic-only) is the headline; alpha=0.5 is the retained fusion control; trajectory and the four named baselines are separate rows.
