# Component 5 — Strict validation ablations: NLP

**Domain:** NLP  
**Cutoffs:** 2021, 2022, 2023  
**Top-K per setting:** 75  
**Canonical source:** `/Users/anjan/Desktop/sdp/preprocessing/output`  
**Generated:** 2026-11-27 12:07:20  

## Strict hit rate (PRIMARY) — 95% Wilson CI + lenient (SECONDARY)

Each cell: strict `hits/n [CI]` on the first line, lenient rate below.  **Bold** = best strict rate for that cutoff.

| Setting | Cutoff 2021 | Cutoff 2022 | Cutoff 2023 |
|---|---|---|---|
| alpha=0 (semantic-only, HEADLINE) | 2.7% (2/75) [0.7%–9.2%] <br>lenient 96.0% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 92.0% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 90.7% |
| alpha=0.25 | 0.0% (0/75) [0.0%–4.9%] <br>lenient 84.0% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 85.3% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 74.7% |
| alpha=0.5 (fusion control) | 0.0% (0/75) [0.0%–4.9%] <br>lenient 82.7% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 78.7% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 68.0% |
| alpha=0.75 | 0.0% (0/75) [0.0%–4.9%] <br>lenient 52.0% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 40.0% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 40.0% |
| alpha=1 (structural-only) | 0.0% (0/75) [0.0%–4.9%] <br>lenient 5.3% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 38.7% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 21.3% |
| trajectory ablation (separate row) | **4.0% (3/75) [1.4%–11.1%] <br>lenient 89.3%** | **2.7% (2/75) [0.7%–9.2%] <br>lenient 85.3%** | 0.0% (0/75) [0.0%–4.9%] <br>lenient 77.3% |
| structural_only (alpha=1) | 0.0% (0/75) [0.0%–4.9%] <br>lenient 5.3% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 38.7% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 21.3% |
| semantic_only (alpha=0) | 2.7% (2/75) [0.7%–9.2%] <br>lenient 96.0% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 92.0% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 90.7% |
| random_baseline (>=10 seeds, own pool) | 0.0% (0/750) [0.0%–0.5%] <br>lenient 45.6% | 0.0% (0/750) [0.0%–0.5%] <br>lenient 49.2% | 0.0% (0/750) [0.0%–0.5%] <br>lenient 46.4% |

## Notes

- **PRIMARY = strict hit**: both mapped canonical IDs extracted from one post-cutoff paper. Lenient token co-mention (Eq. 18) is reported only as a secondary, comparable metric. n=75 for every cell (except the pooled random row, n=750).
- **Headline: alpha=0 (semantic-only)**; alpha=0.5 remains in the sweep as the fusion control (reviewer C9).
- **Trajectory** is its own row: `fused_score * max(0, fused_score - score_{cutoff-1})`, re-ranked top-75; it is never merged into the alpha sweep.
- **structural_only / semantic_only** are explicitly labelled copies of the alpha=1 / alpha=0 rows so the ablation table is self-contained.
- **random_baseline** uses >=10 seeds ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) and draws each top-75 from its OWN no-edge, near-duplicate-filtered candidate pool — never from another setting's top-75.
- **strict-rel** (a typed relation in a later paper) is reported in the JSON where test relations are available; it is a stricter diagnostic, not the primary metric.
- Wilson 95% interval for a binomial rate; no cell borrows a comparator setting's pool. Paired McNemar comparisons are in `statistics.md`.
