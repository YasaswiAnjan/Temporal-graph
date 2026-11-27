# Component 5 — Strict validation ablations: COVID

**Domain:** COVID  
**Cutoffs:** 2020, 2021, 2022  
**Top-K per setting:** 75  
**Canonical source:** `/Users/anjan/Desktop/sdp/preprocessing/output`  
**Generated:** 2026-11-27 12:07:25  

## Strict hit rate (PRIMARY) — 95% Wilson CI + lenient (SECONDARY)

Each cell: strict `hits/n [CI]` on the first line, lenient rate below.  **Bold** = best strict rate for that cutoff.

| Setting | Cutoff 2020 | Cutoff 2021 | Cutoff 2022 |
|---|---|---|---|
| alpha=0 (semantic-only, HEADLINE) | **13.3% (10/75) [7.4%–22.8%] <br>lenient 94.7%** | 13.3% (10/75) [7.4%–22.8%] <br>lenient 94.7% | **14.7% (11/75) [8.4%–24.4%] <br>lenient 89.3%** |
| alpha=0.25 | 4.0% (3/75) [1.4%–11.1%] <br>lenient 68.0% | 1.3% (1/75) [0.2%–7.2%] <br>lenient 65.3% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 53.3% |
| alpha=0.5 (fusion control) | 2.7% (2/75) [0.7%–9.2%] <br>lenient 50.7% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 46.7% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 44.0% |
| alpha=0.75 | 2.7% (2/75) [0.7%–9.2%] <br>lenient 26.7% | 2.7% (2/75) [0.7%–9.2%] <br>lenient 33.3% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 34.7% |
| alpha=1 (structural-only) | 0.0% (0/75) [0.0%–4.9%] <br>lenient 16.0% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 17.3% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 8.0% |
| trajectory ablation (separate row) | 12.0% (9/75) [6.4%–21.3%] <br>lenient 78.7% | **16.0% (12/75) [9.4%–25.9%] <br>lenient 93.3%** | 12.0% (9/75) [6.4%–21.3%] <br>lenient 94.7% |
| structural_only (alpha=1) | 0.0% (0/75) [0.0%–4.9%] <br>lenient 16.0% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 17.3% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 8.0% |
| semantic_only (alpha=0) | **13.3% (10/75) [7.4%–22.8%] <br>lenient 94.7%** | 13.3% (10/75) [7.4%–22.8%] <br>lenient 94.7% | **14.7% (11/75) [8.4%–24.4%] <br>lenient 89.3%** |
| random_baseline (>=10 seeds, own pool) | 0.0% (0/750) [0.0%–0.5%] <br>lenient 20.3% | 0.0% (0/750) [0.0%–0.5%] <br>lenient 20.9% | 0.1% (1/750) [0.0%–0.8%] <br>lenient 18.7% |

## Notes

- **PRIMARY = strict hit**: both mapped canonical IDs extracted from one post-cutoff paper. Lenient token co-mention (Eq. 18) is reported only as a secondary, comparable metric. n=75 for every cell (except the pooled random row, n=750).
- **Headline: alpha=0 (semantic-only)**; alpha=0.5 remains in the sweep as the fusion control (reviewer C9).
- **Trajectory** is its own row: `fused_score * max(0, fused_score - score_{cutoff-1})`, re-ranked top-75; it is never merged into the alpha sweep.
- **structural_only / semantic_only** are explicitly labelled copies of the alpha=1 / alpha=0 rows so the ablation table is self-contained.
- **random_baseline** uses >=10 seeds ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) and draws each top-75 from its OWN no-edge, near-duplicate-filtered candidate pool — never from another setting's top-75.
- **strict-rel** (a typed relation in a later paper) is reported in the JSON where test relations are available; it is a stricter diagnostic, not the primary metric.
- Wilson 95% interval for a binomial rate; no cell borrows a comparator setting's pool. Paired McNemar comparisons are in `statistics.md`.
