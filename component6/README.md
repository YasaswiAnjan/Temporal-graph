# Component 6 — Cutoff-local Velocity Re-ranking Engine

**Status:** Complete — 2026-11-27 citation-weighted rebuild, all four stages run end-to-end for both domains.
**Folder:** `component6/` · **Output:** `component6/output/`
**Runtime:** Python 3 (`/opt/anaconda3/bin/python3`), `requests` + stdlib. CPU only; no torch / transformers / faiss / Neo4j.
**Scope:** Reads Components 1–5 and `evaluation/` read-only; writes only under `component6/output/`. Nothing outside this component was modified except documentation and two dashboard labels.

---

## 1. Overview

Component 6 takes Component 5's **cutoff-local** ranked gaps and re-ranks them by **entity velocity** derived from the same cutoff's training view. A gap connecting two fast-growing entities gets higher priority. A second, `--legacy-endpoint` path reproduces the old leaky whole-corpus signal so the two can be compared under one metric.

```
C1 cutoff views ─┐
                 ├─→ 01  S2 batch citation lookup (ACL: / DOI: external ids)
C2 entities ─────┘         │  429 → bounded retry → 2-pass retry → FALLBACK if truly down
                           ▼
                     02  entity velocity  ──→ cutoff-local velocity files (+ legacy)
                           │
C5 cutoff gaps ────────────┤
(fusion_mode=score)        ▼
                     03  re-rank (clamp + P95 cap + diversity cap) (+ legacy)
                           │
                           ▼
                     04  strict paired evaluation (fused vs corrected vs legacy vs random)
```

Every stage validates its inputs through `component6.common` before doing work; a missing prerequisite raises `FileNotFoundError` with the exact path. All six cutoff views are validated with `component5.common.CutoffView` (leak flags, source SHA-256, counts, year bounds, crosswalk, endpoints).

### Cutoffs and gap inputs

| Domain | Cutoffs | Gap files |
|---|---|---|
| NLP | 2021, 2022, 2023 | `component5/output/gaps/NLP_{cutoff}_alpha{a}.json` + `_meta.json` |
| COVID | 2020, 2021, 2022 | `component5/output/gaps/COVID_{cutoff}_alpha{a}.json` + `_meta.json` |

Alphas are `0.0, 0.25, 0.5, 0.75, 1.0`. Each gap file holds 500 pairs and its meta declares `fusion_mode: "score"`. **IDs are cutoff-local canonical IDs** from `preprocessing/output/{DOMAIN}_{CUTOFF}_train/{DOMAIN}_entities.json`; Component 6 never computes corrected velocity from the whole-corpus Component 2 tree. That tree is used only by the legacy path.

Configuration is centralized in `component6/common.py`:

- `COMP6_OUTPUT_DIR` — override the output root (used for staging a rebuild before replacing outputs).
- `COMP6_CANONICAL_SOURCE` (or `04 --canonical-source`) — root of the C1 cutoff views; default `preprocessing/output`.

---

## 2. Velocity signal: citation-weighted, with disclosed coverage

This run **used a Semantic Scholar API key**. `01_fetch_citations.py` resolved citation counts through S2's batch-by-external-id endpoint:

- **NLP** — `ACL:<paper_id>` (ACL Anthology ids).
- **COVID** — `DOI:<doi>` (from `data_collection/data/covid/covid_corpus_sampled.json`).
- **Fallback** — single title search (`GET /paper/search`) for IDs the batch path cannot resolve. On this key `/paper/search` was heavily throttled, so the final run used batch only.
- If the API is unreachable, `01` writes empty caches + `FALLBACK.txt` flags and the pipeline reverts to mention velocity. That path is still supported; it is **not** the current one.

`component6.common.citation_path()` decides the mode strictly from the cache + fallback flag — never guessed. All velocity artifacts in this run declare `citation_path: "Semantic Scholar API (citation-weighted)"`.

### Coverage (must be reported with any velocity number)

| Domain | Resolved / papers | Coverage | Notes |
|---|---|---|---|
| NLP | 1,806 / 2,800 | **64.5%** | 0% for 2018–2019 (old-style Anthology ids are not S2 `ACL:` ids); 88–100% for 2020–2023. |
| COVID | 931 / 1,194 | **78.0%** | 56–98% by year; 106 papers have no DOI. |

Provenance: `component6/output/citations/{DOMAIN}_citation_coverage.json` (counts, years attempted, key used). Papers without a resolved count contribute **0** to that year's total (`02_entity_velocity.py::_build_counts`), so coverage gaps are not neutral:

- **NLP cutoff 2021 is the weakest result.** Its window is `[2019, 2021]`, and 2019 has 0% coverage, so `n_2019 ≈ 0` and the velocity is effectively 2021 citation volume rather than a growth rate. Treat that cutoff as provisional.
- NLP cutoffs 2022 (`[2020, 2022]`) and 2023 (`[2021, 2023]`) and all COVID cutoffs have material coverage at both endpoints.
- Reported hit rates are therefore exploratory under partial coverage; do not present them as a complete citation-impact evaluation.

---

## 3. Formulas

### Velocity (corrected; `02_entity_velocity.py`)

For cutoff `c` and window length `K` (default 3), `W(c) = [c-K+1, c]`:

```
vel_c(u) = 1/(K-1) · Σ_{y=c-K+2}^{c} [ n_y(u) − n_{y-1}(u) ]
         = ( n_c(u) − n_{c-K+1}(u) ) / (K-1)     (mean of per-year deltas)
```

Missing years count 0. `n_y(u)` is the sum of `citationCount` over papers in the train view that mention `u` and have a cached count (unresolved papers add 0). Every canonical ID in the train view is emitted, including velocity 0.0, so each velocity file is a complete lookup for its matching gap file.

### Velocity (legacy; `02 --legacy-endpoint`)

```
vel(u) = ( n_2024(u) − n_2022(u) ) / 2
```

computed from whole-corpus Component 2 entities — the leaky fixed endpoint the revision replaces. Kept only as a before/after comparator, always scored with the same strict metric.

### Priority (`03_rerank.py`)

```
v'(e)    = min( max(vel(e), min_vel), P95 )        # min_vel default 0.0
vbar     = ( v'(u) + v'(v) ) / 2
priority = gap_score · vbar    if vbar > 0
         = gap_score           otherwise
```

`gap_score` is the gap's `fused_score` (kept under its original name); P95 is `component6.common.p95` over **all** velocities in the velocity file. Clamping to `[min_vel, P95]` removes the old negative-velocity inversion. Results are sorted by priority descending, passed through a **diversity cap of at most 2 pairs per entity** (`component6.common.apply_diversity_cap`, applied across the whole ranked list), then cut to the top 500. Every original gap field is preserved, with `vel_u`, `vel_v` (raw, pre-clamp), `priority`, `cutoff`, `fusion_mode`, `citation_path` and `vel_window` added.

---

## 4. Run order

Run from `/Users/anjan/Desktop/sdp`; use `/opt/anaconda3/bin/python3`. The citation fetch needs `S2_API_KEY` exported (the key lives in `~/.config/semantic-scholar/api_key`, mode 0600):

```bash
export S2_API_KEY="$(python3 -c 'from pathlib import Path; print(Path.home().joinpath(".config/semantic-scholar/api_key").read_text().strip())')"

python component6/01_fetch_citations.py --force --max-requests 0   # batch external-id lookup
python component6/02_entity_velocity.py --force                    # corrected, all 6 cutoffs
python component6/02_entity_velocity.py --force --legacy-endpoint
python component6/03_rerank.py --force                             # corrected
python component6/03_rerank.py --force --legacy-endpoint            # legacy
python component6/04_evaluate.py --force                           # one strict eval over both
```

To stage a rebuild before replacing outputs, set `COMP6_OUTPUT_DIR=/path/to/staging` for all commands, verify, then move the staged tree into `component6/output/` (per `CONVENTIONS.md`, verify new outputs and delete the old — no `output_v2/`).

### Flags

| Flag | Scripts | Meaning |
|---|---|---|
| `--force` | all | Redo work even if artifacts exist |
| `--domain NLP\|COVID` | all | Restrict to one domain (default: both) |
| `--max-requests N` | 01 | Cap total S2 HTTP requests (default 25; `0` only with `S2_API_KEY`) |
| `--title-fallback` | 01 | Also title-search IDs the batch path could not resolve (only when `/paper/search` is usable) |
| `--max-title-fallback N` | 01 | Cap on title-search requests (default 1500) |
| `--cutoff-year C` | 02 | Single cutoff (default: all for domain) |
| `--window-years K` | 02 | Window length `K`, `W(c)=[c-K+1,c]` (default 3) |
| `--legacy-endpoint` | 02, 03 | Use the leaky whole-corpus 2022–2024 path |
| `--cutoff Y` | 03, 04 | Single cutoff (default: all for domain) |
| `--alpha A` | 03 | Single alpha (default: all five) |
| `--min-vel V` | 03 | Velocity clamp floor (default 0.0) |
| `--canonical-source` | 04 | Root of C1 cutoff views |

---

## 5. Output tree (146 files, current)

```
component6/output/
├── citations/                                   # 4
│   ├── NLP_paper_citations.json                 # 1,806 counts
│   ├── NLP_citation_coverage.json               # provenance + coverage
│   ├── COVID_paper_citations.json               # 931 counts
│   └── COVID_citation_coverage.json             # provenance + coverage
├── entity_velocity_{NLP,COVID}_cutoff{c}.json   # 6 corrected (3 per domain)
├── entity_velocity_{NLP,COVID}_cutoff{c}_build_log.json   # 6
├── entity_velocity_{NLP,COVID}_legacy.json      # 2, whole-corpus
├── entity_velocity_{NLP,COVID}_legacy_build_log.json      # 2
├── reranked/                                    # 60 = 30 payload + 30 _meta
│   └── {NLP,COVID}_{cutoff}_alpha{a}[_meta].json
├── reranked_legacy/                             # 60 = 30 payload + 30 _meta
│   └── {NLP,COVID}_{cutoff}_alpha{a}[_meta].json
├── ablation_velocity_{NLP,COVID}.json           # 2 (tables + _metadata.comparisons)
├── ablation_velocity_{NLP,COVID}.md             # 2
└── top_velocity_gaps_{NLP,COVID}_latest.json    # 2
```

Count check: 4 citations + 16 velocity/build logs + 60 reranked + 60 reranked_legacy + 4 ablation + 2 top gaps = **146**. The former `*_FALLBACK.txt` flags are gone (they belonged to the mention-velocity build).

---

## 6. Evaluation and results

`04_evaluate.py` reuses `component5.baselines` (indices, scoring, candidate pool, random baseline) and `evaluation.validation_common` (Wilson CI, McNemar); it does not re-implement hit logic. **Strict hit** (both mapped canonical IDs extracted from one post-cutoff paper) is PRIMARY; lenient token co-mention is SECONDARY. Each of the five settings draws its top-75 from **its own pool**: C5 alpha=0 headline, C5 alpha=0.5 fusion control, corrected velocity, legacy velocity, and a random baseline from the shared candidate pool with **10 seeds (1–10)**. Wilson 95% CIs are per cell; paired McNemar results are in each ablation JSON's `_metadata.comparisons`.

Final **strict hits / 75** (full Wilson CIs in `ablation_velocity_{NLP,COVID}.md`; cutoffs in column order):

| Setting | NLP 2021 / 2022 / 2023 | COVID 2020 / 2021 / 2022 |
|---|---|---|
| fused alpha=0 (headline) | 2 / 0 / 0 | 10 / 10 / 11 |
| velocity corrected | 4 / 1 / 0 | 9 / 7 / 3 |
| velocity legacy | 1 / 1 / 0 | 5 / 4 / 4 |
| random baseline (pooled, n=750) | 0 / 0 / 0 | 0 / 0 / 1 |

**Corrected re-ranking does not beat fused-only under strict validation overall**, and legacy does not either. Paired McNemar over shared pair keys gives `b = 0`, `c = 0`, `p = 1.0` for both corrected-vs-fused and legacy-vs-fused, in both domains at every cutoff — no significant difference in either direction. NLP 2021's corrected 4/75 vs fused 2/75 is a raw-count difference on a small sample with zero discordant pairs; it is **not** evidence of improvement, and that cutoff has the coverage caveat above. These honest results are the deliverable; the revision is a correctness and methodology fix, **not a performance improvement**. `top_velocity_gaps_{domain}_latest.json` reports the top 10 corrected gaps at the **latest evaluated cutoff** (NLP 2023, COVID 2022), not the year 2024.

---

## 7. Limitations

- Citation coverage is partial (NLP 64.5%, COVID 78.0%) and year-skewed; unresolved papers contribute zero. NLP 2018–2019 are entirely unresolved, so cutoff-2021 velocity is provisional.
- `/paper/search` was rate-limited on this key, so the title-search fallback was not used in the final run. The batch path is the reproducible one here.
- Strict hit rates are low by construction and are not comparable to older lenient co-mention numbers; the strict definition is the primary metric now.
- Corrected and legacy velocity paths do not outperform the fused-only baseline under strict validation; McNemar finds no significant difference.
- Relation F1 is reported for SciBERT only (0.6890; 0.6757 in the newer handoff bundle). RoBERTa/PubMedBERT relation F1 was **closed by user decision — not required**; no pending work.

---

## 8. Definition of done

- [x] All six cutoff views validated via `component6.common` / `component5.common.CutoffView`.
- [x] C5 gaps are cutoff-local with `fusion_mode=score`; corrected IDs come only from the matching train view.
- [x] Corrected `W(c)=[c-K+1,c]`, `K=3`, mean-of-deltas; per-cutoff velocity files; legacy path reproduces the leaky 2022–2024 endpoint in `reranked_legacy/`.
- [x] Clamp to `[0, P95]`, piecewise priority fallback, diversity cap ≤2 pairs per entity in the top-75.
- [x] Strict hit primary with Wilson 95% CI; ≥10 seeds; own-pool comparators; paired McNemar in `_metadata.comparisons`; headline alpha=0 with alpha=0.5 fusion control.
- [x] S2 citation caches populated with an API key via batch external-id lookup; fallback flags removed; coverage sidecars written.
- [x] Full run order executed; 146-file output tree verified; superseded 79-file tree verified then deleted per `CONVENTIONS.md`.
- [x] 1,703 automated checks passed, including recomputation of sampled velocities from raw records + cache; nothing written outside `component6/output/`.

Superseded mention-velocity numbers from the earlier 2026-11-27 build are **HISTORICAL**; see `working_log.md`.
