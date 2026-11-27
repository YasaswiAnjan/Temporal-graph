# Figures 3–8 — results rebuilt from the current /sdp project

Generated from the active pipeline artifacts in `/Users/anjan/Desktop/sdp`. The supplied PDF reports the **superseded** 1,400 NLP / 840 COVID corpus with a lenient token co-mention hit check; everything below uses the active 2,800 / 1,200 corpus, cutoff-local graphs and **strict hits as the primary metric** (both canonical IDs extracted from one post-cutoff paper). Lenient co-mention is shown only as the comparable secondary metric. Every value is also in `figure_data.json`.

| Figure | Source artifact(s) in /sdp |
|---|---|
| 3 — extraction backbones | `component2_entity_relation_extraction/output/{NLP,COVID}_relations.json` + `*_relation_method.json`; `c2_full_bundle/.../checkpoints/scibert_scierc/scierc_test_f1.json`; `component2_entity_relation_extraction/scripts/checkpoints/{roberta,pubmedbert}_scierc/scierc_test_f1.json`; `reports/COMPONENT2_MODEL_COMPARISON.md` |
| 4 — graph growth | `component4/graph_summary.json` → `graphs.NLP_2023.cumulative_by_year`, `graphs.COVID_2022.cumulative_by_year` |
| 5 — hit rate @ α=0.5 | `component5/output/ablation_{NLP,COVID}.json` (random from same files; co-occurrence from `component5/output/statistics.json`) |
| 6 — velocity re-ranking | `component6/output/ablation_velocity_{NLP,COVID}.json`; `component6/output/citations/{NLP,COVID}_citation_coverage.json` |
| 7 — α heatmap | `component5/output/ablation_{NLP,COVID}.json` |
| 8 — α curves | `component5/output/ablation_{NLP,COVID}.json` |

## Figure 3 — Extraction backbones

Entity F1 (SciERC test, 551 sentences):

| Backbone | Entity F1 | provenance |
|---|---:|---|
| SciBERT (current extraction) | 0.6001 | new handoff bundle `scierc_test_f1.json` |
| SciBERT (old active checkpoint) | 0.5974 | canonical tree checkpoint |
| RoBERTa | 0.5642 | canonical tree checkpoint |
| PubMedBERT | 0.6082 | canonical tree checkpoint |
| spaCy baseline | n/a | not scored against SciERC |

Relation-type share (non-dominant / non-generic, %):

| Corpus | Relations | Dominant type | Non-dominant share |
|---|---:|---|---:|
| NLP (current, 2,800 papers) | 49,563 | USED_FOR (21,262) | 57.1% |
| COVID (current, 1,200 papers) | 14,295 | ENTITY_ASSOCIATED_WITH_ENTITY (8,591) | 39.9% |

Old-corpus reference values (shown hatched in the figure, **not** current results):

| Model | NLP | COVID |
|---|---:|---:|
| SciBERT | 65.9% | 45.6% |
| RoBERTa | 61.1% | 39.7% |
| PubMedBERT | 61.6% | 34.6% |
| spaCy baseline | 4.3% | 2.6% |

Note: the active relation method is `scibert_relation_finetuned`; both relation JSONs were counted directly, giving 57.1% / 39.9%. An earlier heuristic-output stage reported 5.9% / 3.2% (`reports/RELATION_EXTRACTION_STATUS.md`) and was superseded by the second bundle.

## Figure 4 — Cumulative graph growth (cutoff-local, leakage-free)

| Domain | Source graph | Year | Nodes | Edges |
|---|---|---:|---:|---:|
| NLP | NLP_2023 | 2018 | 3,507 | 6,329 |
| NLP | NLP_2023 | 2019 | 6,412 | 13,003 |
| NLP | NLP_2023 | 2020 | 9,267 | 19,891 |
| NLP | NLP_2023 | 2021 | 12,015 | 26,893 |
| NLP | NLP_2023 | 2022 | 14,785 | 33,953 |
| NLP | NLP_2023 | 2023 | 17,579 | 41,508 |
| COVID | COVID_2022 | 2019 | 1,353 | 1,889 |
| COVID | COVID_2022 | 2020 | 2,284 | 3,730 |
| COVID | COVID_2022 | 2021 | 3,211 | 5,729 |
| COVID | COVID_2022 | 2022 | 4,235 | 8,473 |

These replace the old whole-corpus 2018–2024 series. The deepest cutoff-local graph per domain is used (NLP 2023 covers 2018–2023, COVID 2022 covers 2019–2022). Component 5 slice logs list slightly different edge counts because they use a different canonical slice definition.

## Figure 5 — Hit rate at α=0.5 vs random and co-occurrence

Cells: **strict% / lenient% (strict hits / n)**. Random n=750 pooled over ≥10 seeds; co-occurrence pools are tiny (n=4–8 NLP, 19–29 COVID), so its rates are unstable.


**NLP**

| Setting | Cutoff 2021 | Cutoff 2022 | Cutoff 2023 |
|---|---|---|---|
| Fused α=0.5 | 0.0% / 82.7% (0/75) | 0.0% / 78.7% (0/75) | 0.0% / 68.0% (0/75) |
| Random (own pool) | 0.0% / 45.6% (0/750) | 0.0% / 49.2% (0/750) | 0.0% / 46.4% (0/750) |
| Co-occurrence | 0.0% / 16.7% (0/6) | 0.0% / 75.0% (0/4) | 0.0% / 50.0% (0/8) |

**COVID**

| Setting | Cutoff 2020 | Cutoff 2021 | Cutoff 2022 |
|---|---|---|---|
| Fused α=0.5 | 2.7% / 50.7% (2/75) | 0.0% / 46.7% (0/75) | 0.0% / 44.0% (0/75) |
| Random (own pool) | 0.0% / 20.3% (0/750) | 0.0% / 20.9% (0/750) | 0.1% / 18.7% (1/750) |
| Co-occurrence | 10.5% / 36.8% (2/19) | 0.0% / 24.1% (0/29) | 0.0% / 21.7% (0/23) |

## Figure 6 — Velocity re-ranking (current, citation-weighted)

Cells: **strict% / lenient% (strict hits / n)**. Corrected = rolling cutoff-local W(c)=[c−2,c], K=3, P95-clamped priority; legacy = fixed 2022–2024 endpoint (leaky). Citation coverage: NLP 1,806/2,800 = 64.5%; COVID 931/1,194 = 78.0% (`component6/output/citations/*_citation_coverage.json`). Paired McNemar, corrected vs fused α=0: p = 1.0 in both domains.


**NLP**

| Setting | Cutoff 2021 | Cutoff 2022 | Cutoff 2023 |
|---|---|---|---|
| Fused α=0 (headline) | 2.7% / 96.0% (2/75) | 0.0% / 92.0% (0/75) | 0.0% / 90.7% (0/75) |
| Fused α=0.5 (control) | 0.0% / 82.7% (0/75) | 0.0% / 78.7% (0/75) | 0.0% / 68.0% (0/75) |
| Velocity corrected | 5.3% / 89.3% (4/75) | 1.3% / 85.3% (1/75) | 0.0% / 81.3% (0/75) |
| Velocity legacy | 1.3% / 85.3% (1/75) | 1.3% / 90.7% (1/75) | 0.0% / 85.3% (0/75) |
| Random (own pool) | 0.0% / 45.6% (0/750) | 0.0% / 49.2% (0/750) | 0.0% / 46.4% (0/750) |

**COVID**

| Setting | Cutoff 2020 | Cutoff 2021 | Cutoff 2022 |
|---|---|---|---|
| Fused α=0 (headline) | 13.3% / 94.7% (10/75) | 13.3% / 94.7% (10/75) | 14.7% / 89.3% (11/75) |
| Fused α=0.5 (control) | 2.7% / 50.7% (2/75) | 0.0% / 46.7% (0/75) | 0.0% / 44.0% (0/75) |
| Velocity corrected | 12.0% / 60.0% (9/75) | 9.3% / 81.3% (7/75) | 4.0% / 77.3% (3/75) |
| Velocity legacy | 6.7% / 70.7% (5/75) | 5.3% / 77.3% (4/75) | 5.3% / 77.3% (4/75) |
| Random (own pool) | 0.0% / 20.3% (0/750) | 0.0% / 20.9% (0/750) | 0.1% / 18.7% (1/750) |

## Figure 7 — Fusion-weight ablation heatmap

Cells: **strict% / lenient% (strict hits / n)**, top-75 per setting.


**NLP**

| α | Cutoff 2021 | Cutoff 2022 | Cutoff 2023 |
|---|---|---|---|
| 0.0 | 2.7% / 96.0% (2/75) | 0.0% / 92.0% (0/75) | 0.0% / 90.7% (0/75) |
| 0.25 | 0.0% / 84.0% (0/75) | 0.0% / 85.3% (0/75) | 0.0% / 74.7% (0/75) |
| 0.5 | 0.0% / 82.7% (0/75) | 0.0% / 78.7% (0/75) | 0.0% / 68.0% (0/75) |
| 0.75 | 0.0% / 52.0% (0/75) | 0.0% / 40.0% (0/75) | 0.0% / 40.0% (0/75) |
| 1.0 | 0.0% / 5.3% (0/75) | 0.0% / 38.7% (0/75) | 0.0% / 21.3% (0/75) |

**COVID**

| α | Cutoff 2020 | Cutoff 2021 | Cutoff 2022 |
|---|---|---|---|
| 0.0 | 13.3% / 94.7% (10/75) | 13.3% / 94.7% (10/75) | 14.7% / 89.3% (11/75) |
| 0.25 | 4.0% / 68.0% (3/75) | 1.3% / 65.3% (1/75) | 0.0% / 53.3% (0/75) |
| 0.5 | 2.7% / 50.7% (2/75) | 0.0% / 46.7% (0/75) | 0.0% / 44.0% (0/75) |
| 0.75 | 2.7% / 26.7% (2/75) | 2.7% / 33.3% (2/75) | 0.0% / 34.7% (0/75) |
| 1.0 | 0.0% / 16.0% (0/75) | 0.0% / 17.3% (0/75) | 0.0% / 8.0% (0/75) |

## Figure 8 — Hit rate vs α

α=0 = SPECTER semantic-only (headline), α=1 = Node2Vec structural-only. Dashed line = own-pool random baseline pooled over the domain's three cutoffs.

| Domain | Metric | Random baseline (pooled) | Cutoffs |
|---|---|---:|---|
| NLP | strict (PRIMARY) | 0.00% | 2021: [2.7, 0.0, 0.0, 0.0, 0.0], 2022: [0.0, 0.0, 0.0, 0.0, 0.0], 2023: [0.0, 0.0, 0.0, 0.0, 0.0] |
| NLP | lenient (SECONDARY) | 47.07% | 2021: [96.0, 84.0, 82.7, 52.0, 5.3], 2022: [92.0, 85.3, 78.7, 40.0, 38.7], 2023: [90.7, 74.7, 68.0, 40.0, 21.3] |
| COVID | strict (PRIMARY) | 0.04% | 2020: [13.3, 4.0, 2.7, 2.7, 0.0], 2021: [13.3, 1.3, 0.0, 2.7, 0.0], 2022: [14.7, 0.0, 0.0, 0.0, 0.0] |
| COVID | lenient (SECONDARY) | 19.96% | 2020: [94.7, 68.0, 50.7, 26.7, 16.0], 2021: [94.7, 65.3, 46.7, 33.3, 17.3], 2022: [89.3, 53.3, 44.0, 34.7, 8.0] |

## Discrepancies found while tracing these numbers

1. `PROJECT_REPORT_SECTIONS.md` §12.5 lists velocity cells 1/0/1 (NLP) and 6/3/3 (COVID). The current `component6/output/ablation_velocity_{NLP,COVID}.md/.json` files list 4/1/0 and 9/7/3. The README's pooled "24/450 vs 33/450" agrees with the current files; the §12.5 table is stale. Figures here use the current files.
2. The old PDF and the old tables in `PROJECT_REPORT_SECTIONS.md` §12.3–12.5 use the 1,400/840 corpus and lenient hits; they are not mixed into these figures.
3. Old spaCy typed-share values (4.3% / 2.6%) exist only in the supplied PDF; no current file re-runs spaCy, so they are labelled old-corpus in Figure 3.

## Reproduce

```bash
cd /Users/anjan/Desktop/sdp
env -u PYTHONPATH /opt/anaconda3/bin/python3 figures/build_figures.py
```

Outputs: `fig3_*.png` … `fig8_*.png`, `figures_3_8.pdf`, `figure_data.json` in `figures/`.
