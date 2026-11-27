# Component 6 — Strict validation of velocity re-ranking: COVID

**Domain:** COVID  
**Cutoffs:** 2020, 2021, 2022  
**Top-K per setting:** 75  
**Canonical source:** `/Users/anjan/Desktop/sdp/preprocessing/output`  
**Citation path:** Semantic Scholar API (citation-weighted)  
**Velocity window (corrected):** W(c)=[c-2, c], K=3, mean-of-deltas  
**Velocity window (legacy):** 2022–2024 endpoint  
**Generated:** 2026-11-27T15:34:21  

## Strict hit rate (PRIMARY) — 95% Wilson CI + lenient (SECONDARY)

Each cell: strict `hits/n [CI]` on the first line, lenient rate below.  **Bold** = best strict rate for that cutoff. Every setting draws its top-75 from its OWN pool.

| Setting | Cutoff 2020 | Cutoff 2021 | Cutoff 2022 |
|---|---|---|---|
| fused_only alpha=0 (HEADLINE, C5) | **13.3% (10/75) [7.4%–22.8%] <br>lenient 94.7%** | **13.3% (10/75) [7.4%–22.8%] <br>lenient 94.7%** | **14.7% (11/75) [8.4%–24.4%] <br>lenient 89.3%** |
| fusion control alpha=0.5 (C5) | 2.7% (2/75) [0.7%–9.2%] <br>lenient 50.7% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 46.7% | 0.0% (0/75) [0.0%–4.9%] <br>lenient 44.0% |
| velocity corrected (rolling K=3, clamped priority) | 12.0% (9/75) [6.4%–21.3%] <br>lenient 60.0% | 9.3% (7/75) [4.6%–18.0%] <br>lenient 81.3% | 4.0% (3/75) [1.4%–11.1%] <br>lenient 77.3% |
| velocity legacy (2022–2024 endpoint) | 6.7% (5/75) [2.9%–14.7%] <br>lenient 70.7% | 5.3% (4/75) [2.1%–12.9%] <br>lenient 77.3% | 5.3% (4/75) [2.1%–12.9%] <br>lenient 77.3% |
| random baseline (≥10 seeds, own pool) | 0.0% (0/750) [0.0%–0.5%] <br>lenient 20.3% | 0.0% (0/750) [0.0%–0.5%] <br>lenient 20.9% | 0.1% (1/750) [0.0%–0.8%] <br>lenient 18.7% |

## Legacy vs corrected

Both velocity settings are scored with the identical strict metric on their own top-75. The corrected setting uses the reviewer's rolling cutoff-local window `W(c) = [c-K+1, c]` (K=3, mean-of-deltas) with P95-clamped, diversity-capped priority; the legacy setting keeps the leaky fixed 2022–2024 endpoint path. The paired, same-pair-key McNemar chi2 and p for `corrected vs fused_only_alpha0` and `legacy vs fused_only_alpha0` are in `_metadata.comparisons` of the ablation JSON; `b`/`c` are the discordant strict-hit counts.

## Notes

- **PRIMARY = strict hit**: both mapped canonical IDs extracted from one post-cutoff paper. Lenient token co-mention (Eq. 18) is only a secondary, comparable metric. n=75 for every cell except the pooled random row (n=750).
- **These strict numbers are expected to be LOWER than the old lenient ablation** — token co-mention is not the same event as both canonical IDs being extracted from one later paper. Report the lower rates as-is.
- **Corrected results may be negative relative to fused-only** (a lower strict hit rate / negative discordant balance). Honest lower numbers are the deliverable; they are not tuned to a favourable sign.
- **Headline is alpha=0**; alpha=0.5 remains only as the fusion control (reviewer C9).
- **random_baseline** uses ≥10 seeds ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) and draws each top-75 from its OWN candidate pool — never from another setting's top-75.
- Wilson 95% intervals are for a binomial rate; no cell borrows a comparator setting's pool.
