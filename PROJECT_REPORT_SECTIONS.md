# Temporal Knowledge Graph Embedding for Emerging Research Gap Detection — Report Sections

> **Revision note (2026-11-27):** all corpus/extraction counts and hit rates in this document
> describe the submitted 1,400/840 corpus and are retained only as a record of the paper's
> tables. The active corpus is 2,800/1,200; active Component 2 counts are 59,862/18,602
> entity records, 24,195/8,688 canonical IDs, 49,563/14,295 relations. Component 5 has been
> rebuilt on C1 cutoff-local views with strict hits as primary; its current numbers are in
> `component5/output/ablation_{NLP,COVID}.md` and `statistics.md` (summary in
> `component5/README.md` §5). Component 6 was rebuilt 2026-11-27 on cutoff-local C5 gaps
> with rolling `W(c)=[c-2,c]` K=3 citation-weighted velocity (Semantic Scholar API),
> P95-clamped priority and strict-hit
> evaluation (Wilson 95% CI, ≥10 seeds, headline α=0); its current numbers are in
> `component6/output/ablation_velocity_{NLP,COVID}.md`. Dashboard exports were
regenerated from the current C2/C5/C6 outputs on 2026-11-27 (see `dashboard/BUILD.md`).

---

## 1. Introduction

Scientific literature is growing faster than any researcher can track: over 4 million papers were indexed on Semantic Scholar in 2023 alone (`README`-adjacent claim in the DOCX; citation `\cite{kinney2023semantic}` in `paper_with_equations.tex`). Commercial discovery tools (Semantic Scholar, Connected Papers, ResearchRabbit, Litmaps) are effective at showing which *papers* cite or resemble each other, but none operate on the *concept* as the unit of analysis. Two concepts can each appear in thousands of papers and never once be studied together — and that absence produces no signal in a citation graph.

This project builds a **7-component ML/NLP pipeline** that converts scientific abstracts into yearly cumulative knowledge graphs, extracts typed concepts and relations with a fine-tuned SciBERT, learns two independent embedding channels (structural Node2Vec + semantic SPECTER), ranks unconnected concept pairs as candidate "gaps," re-ranks them by a velocity signal, and validates them retrospectively against papers published after a cutoff year. It is evaluated on two domains: **NLP** (ACL Anthology + arXiv, 2018–2024, 1,400 papers) and **COVID-19 CS-adjacent** (multi-source, 2019–2024, 840 papers).

Source: `README.md` lines 1–7; DOCX Abstract; `paper_with_equations.tex` §I (lines 45–66).

---

## 2. Project Overview

| Item | Value (from files) |
|---|---|
| Title | Temporal Knowledge Graph Embedding for Emerging Research Gap Detection in Scientific Literature |
| Paper | `paper_with_equations.tex` (IEEE Access format, 21 numbered equations) + DOCX version; `equations_mapping.md` maps every equation to code |
| Components | 7 (data collection → extraction → retrospective validation → KG builder → embeddings/ranking → velocity rerank → dashboard) |
| Domains | NLP: 1,400 papers, 2018–2024 (200/yr); COVID-19 CS-adjacent: 840 papers, 2019–2024 (140/yr) |
| Extracted (SciBERT run, on disk) | NLP: 28,463 entities / 22,690 relations; COVID: 11,918 entities / 8,081 relations |
| Canonical entities | NLP: 12,867; COVID: 5,500 (fuzzy-match canonicalized from 15,084 / 6,117 surface forms) |
| Final artifacts | `top_gaps_*_latest.json`, `ablation_*.md/json`, `top_velocity_gaps_*_latest.json`, validation reports, Streamlit dashboard with 32 real-data CSV exports |
| Language/runtime | Python 3.12 via `/opt/anaconda3/bin/python3` (Homebrew Python 3.14 has no deps) |
| License | MIT |

**Important data-integrity note.** The canonical Component 2 tree contains two different extraction runs:
- `output/{NLP,COVID}_stats.json` and `README.md` report the **baseline/spaCy** run: 30,248 / 29,814 entities and 13,122 / 12,162 relations.
- The actual JSON files on disk (`*_entities.json`, `*_relations.json`) and `reports/COMPONENT2_REPORT_SCIBERT.md` report the **SciBERT production** run: 28,463 / 11,918 entities and 22,690 / 8,081 relations.

Verified directly: `len(NLP_entities.json)=28,463`, `len(NLP_relations.json)=22,690`, `len(COVID_entities.json)=11,918`, `len(COVID_relations.json)=8,081`. All downstream components (3–7) consume the SciBERT numbers, so those are the ones used throughout this document. The README/`_stats.json` numbers are stale baseline figures — do not mix them into reported results.

Source: `README.md` lines 56–67, 227–237; `COMPONENT2_REPORT_SCIBERT.md` lines 10–18, 147–155; `dashboard/BUILD.md` lines 13–18.

---

## 3. Problem Statement & Motivations

Three specific failures of existing tools (DOCX "Problem Statement"; `paper_with_equations.tex` §I):

1. **Citation-only view.** Connected Papers, Litmaps, etc. show paper→paper citation links. They do not show concept→concept relationships *inside* papers. Two concepts can each appear in thousands of papers and never be studied together — citation tools cannot detect that absence.
2. **Static snapshot.** Every existing approach analyzes knowledge at a single point in time. A gap that emerged 18 months ago and one dormant for five years look identical, even though they represent very different opportunities.
3. **No impact awareness.** When multiple gaps are found, there is no principled way to rank them. A gap between two stagnant concepts is treated the same as one between two fast-growing areas.

The underlying research question: *"It is no longer enough to ask what exists. The more pressing question is what is missing, and among everything that is missing, what matters most right now?"*

Scope decisions made explicit in the paper: data capped at 2024 (citation-velocity needs a 2-year accumulation window; retrospective validation needs a closed future window 2022–2024); COVID domain restricted to a CS-adjacent subset (misinformation, contact tracing, symptom-checker chatbots, epidemiological modeling, health informatics, NLP-for-COVID, social media analysis) to stay compatible with the SciERC entity schema; velocity is a mention count because the Semantic Scholar citation lookup returned no matches.

---

## 4. Objectives & Expected Impact

From the DOCX "Research Objectives" (mapped to the paper's contributions and implemented components):

| # | Objective | Intended goal | Implementation |
|---|---|---|---|
| 1 | Temporal gap emergence scoring | Find gaps that are structurally absent today but directionally inevitable — concepts growing toward each other | `gap_engine.py:rank_gaps()` line 68: `gs = sim_t * max(0, sim_t - sim_t1)`; Component 5 |
| 2 | Citation-velocity weighted ranking | Prioritize timely opportunities over dormant ones | Component 6 (2026-11-27): per-cutoff rolling `W(c)=[c-2,c]` K=3; clamp velocities to [0, P95], `vbar=mean`, `priority = fused_score × vbar` if `vbar>0` else `fused_score`; ≤2 pairs per entity in top-75. S2 key resolved citation counts via batch lookup (`ACL:`/`DOI:`); coverage is recorded in `component6/output/citations/*_citation_coverage.json` and must be quoted with results |
| 3 | Dual-domain empirical validation | Generalize across NLP and COVID-19; validate by retrospective publication record | Component 3 + `component5/05_evaluate.py` + `component6/04_evaluate.py` |
| 4 | Dual-channel embedding fusion | Combine structural convergence (Node2Vec) with semantic/citation-context convergence (SPECTER) | `component5/02–04_*.py`, α ∈ {0, 0.25, 0.5, 0.75, 1.0} |

**Six claimed contributions** (DOCX "NOVELTY AND CONTRIBUTIONS"; §I of the paper): (1) temporal gap emergence scoring via embedding convergence velocity, (2) citation-velocity weighted prioritization, (3) cross-domain retrospective validation protocol, (4) dual-channel late fusion (architecturally distinct from AGATHA's single joint space), (5) concept-level rather than paper-level graph construction, (6) structural/inferential rather than extractive gap detection.

**Expected impact vs. measured impact — be precise:** the system was *expected* to show that fusion helps and that velocity surfaces urgent gaps. The submitted-paper (lenient-hit) results in §12 show the opposite: **semantic-only beats fusion at every cutoff**, and the old velocity re-ranker **hurt in COVID-19 at all three cutoffs** — HISTORICAL, superseded by the 2026-11-27 strict evaluation below. Under that strict-hit evaluation the velocity re-ranker is **not shown to help in either domain**: corrected velocity does not beat fused-only α=0 overall and paired McNemar tests show no significant differences (§12.5; `component6/output/ablation_velocity_{NLP,COVID}.md`). The paper itself states: *"We do not claim that fusion improves on a single channel... the sweep shows that it does not under our evaluation."*

---

## 5. Background & Related Work / Literature Review

The paper divides prior work into two groups (`paper_with_equations.tex` §II, Table `tab:relatedwork`; DOCX "RELATED WORK"):

**(a) Consumer-facing citation/recommendation platforms** — Semantic Scholar, Connected Papers, ResearchRabbit, Litmaps, SciSpace/ResearchGap AI. Effective at paper-level retrieval/visualization; structurally incapable of concept-level absence detection, static, and impact-unaware.

**(b) Academic systems that build graphs over extracted concepts:**

| System | Domain | Main signal | Time handling | How this work differs |
|---|---|---|---|---|
| **AGATHA** (Sybrandt et al., 2020) | Biomedical (MEDLINE) | Joint graph + text embedding (PyTorch-BigGraph) + transformer ranking | Temporal holdout (top-10 AP 0.83) | Two independently trained channels fused late; two non-biomedical domains; explicit velocity signal |
| **Choudhury & Faisal** (2019) | Obesity, sleep apnea | Handcrafted temporal/network/citation features + LSTM | Dynamic link prediction | Learned embeddings instead of handcrafted features; velocity as standalone post-hoc re-ranker |
| **Jung & Segev** (2022) | 20 topic networks (MAG) | Structural network features; acc/F1 > 0.91 | Topic emergence over time | Predicts *disconnected concept pairs* (gaps), not emerging already-connected topics; fusion architecture absent |
| **Dachepally & Kandasamy** (2026) | Medical image segmentation (8-paper pilot) | Louvain orphan clusters + temporal decay + TransE | Temporal decay | Dual-channel structural+semantic signal; TransE contributed no gaps in sparse pilot |
| **ResearchRAG** (Ghosh, 2026) | TREC-COVID, SCIDOCS | BM25 + dense retrieval + graph attention + citation-aware self-correction (P@10 0.831, MRR 0.774, BERTScore-F1 0.871) | None reported | Ranked concept-pair list + retrospective future-publication test, not adaptive RAG synthesis |

**Temporal KG embedding as representation learning:** multi-aspect TKG embedding (Xie et al., 2023) on ICEWS14/18, GDELT, WIKI, YAGO; surveys by Zhang et al. (2024) and Wang et al. (2023). Included because this pipeline also embeds a KG at successive time points, but it uses Node2Vec on cumulative yearly graphs, not a dedicated TKG embedding model.

**Positioning statement:** *"We do not claim to be first in attempting temporal, graph based gap detection... Our contribution is the pipeline, the comparison of the two channels, and a clear account of which channel carries the signal."*

---

## 6. Existing Solutions / Related Work & Their Limitations

| Existing solution | What it does well | Limitation identified in the project files |
|---|---|---|
| Semantic Scholar / Connected Papers / ResearchRabbit / Litmaps | Paper-level related-work discovery, citation visualization | Citation-only view; cannot see concept→concept links inside papers; no temporal evolution; no principled gap ranking (DOCX §Problem Statement) |
| SciSpace agent / ResearchGap AI | Extract gap language stated by authors; semantic clustering of existing text | Extractive only — cannot surface gaps authors have not yet articulated; no structural inference (DOCX Contribution 6) |
| AGATHA | Strong biomedical-scale hypothesis ranking with temporal holdout | Biomedical-only; single joint embedding space; no velocity signal |
| Kandasamy / Dachepally | Structural anomaly detection with inspectable graph justification | Purely structural — no semantic channel; temporal decay does not model citation velocity; tiny pilot corpus |
| Choudhury & Faisal | Citation-aware features for dynamic link prediction | Hand-engineered features + supervised classifier; citation count is an input feature, not a standalone re-ranking signal |
| Jung & Segev | Strong cross-domain generalization of structural emergence signals (20 domains) | Topic-level, not concept-level; predicts already-connected emerging topics, not disconnected gaps |
| SPECTER2-based document embedding (planned) | Citation-informed semantic document representation | Not loadable as a standard HuggingFace model in this environment → implementation fell back to SPECTER v1 (`component5/README.md` §5.4) |
| Semantic Scholar citation API (used for velocity) | Real citation impact | An API key is configured; `01_fetch_citations.py` resolves counts in batches by `ACL:`/`DOI:` external id with bounded 429 retry. Coverage is partial and year-skewed (old-style ACL ids are unresolvable), so per-domain/per-year coverage from `component6/output/citations/*_citation_coverage.json` must accompany reported velocity results (`component6/README.md` §2) |

---

## 7. Improvements Over Existing Solutions

Implemented or claimed, with honest qualification:

1. **Concept-level graph construction** — typed entity/relation extraction (SciBERT on SciERC) produces a concept→concept KG, not a paper→paper citation graph. Gaps are detectable even if the papers never cite each other.
2. **Explicit temporal structure** — one cumulative directed graph per year (7 NLP slices 2018–2024; 6 COVID slices 2019–2024), not a single merged/static snapshot.
3. **Convergence-velocity scoring** — asks "are these concepts getting more similar *faster* than everything else?" rather than "are they similar now?": `gap_score(u,v,t) = sim(u,v,t) × max(0, sim(u,v,t) − sim(u,v,t−1))`. (Note: the α-sweep results use the simpler similarity-only score; the delta term is in the dashboard gap engine — `equations_mapping.md` "Critical Discrepancy Fixed".)
4. **Dual-channel late fusion** — Node2Vec (structural) and SPECTER (semantic) trained independently then combined: `z_u(t) = normalize(α·ŝ_u(t) + (1−α)·ê_u)`. Contrast with AGATHA's joint single space. **Measured result: fusion does not beat the semantic channel alone under this evaluation.**
5. **Standalone velocity re-ranking** — applied after scoring rather than as a classifier input: velocities are clamped to [0, P95], `vbar=mean(vel(u),vel(v))` and `priority = fused_score × vbar` (or `fused_score` when `vbar<=0`), with ≤2 pairs per entity in the top-75; rolling `W(c)=[c-2,c]` K=3 on cutoff-local views. The signal is **citation-weighted** from S2 where resolvable (coverage disclosed per domain/year); **not shown to help under strict validation** (§12.5).
6. **Cross-domain retrospective protocol** — gaps predicted from data up to a cutoff cross-checked against papers published afterward, in two non-biomedical domains, against random and co-occurrence baselines.
7. **Engineering improvements** — Procrustes alignment for cross-year comparability, FAISS IndexFlatIP to avoid ~82M-pair O(n²) scans, rapidfuzz canonicalization + near-duplicate filter (82,954 duplicate pairs removed), fully offline/resumable stages with caching and `--force`.

---

## 8. Proposed Solution

**End-to-end pipeline** (as proposed in the DOCX / §III of the paper):

1. **Temporal paper collection** — ACL Anthology (primary NLP) + Semantic Scholar API + arXiv cs.CL, 2018–2024; CORD-19 metadata.csv filtered to CS-adjacent subtopics (primary COVID, 2019–2022) + Semantic Scholar API for 2023–2024; OpenAlex, Europe PMC, PubMed as additional sources. Static timestamped local snapshot for reproducibility; no live re-querying.
2. **Entity extraction** — SciBERT (`allenai/scibert_scivocab_uncased`) fine-tuned on SciERC NER; 6 types: Method, Task, Metric, Material, Dataset, Model. In the actual run, 5 entity types appear in output (Method, Task, Material, Metric, Other).
3. **Relation extraction** — SciBERT span-pair classifier on SciERC relation labels: used-for, feature-of, hyponym-of, evaluate-for, part-of, compare, conjunction → mapped to the project's 5-value schema (USED_FOR, ENTITY_ASSOCIATED_WITH_ENTITY, METHOD_EVALUATED_BY, METHOD_APPLIED_TO, METHOD_IMPROVES_TASK in baseline). Output: time-stamped triples `(Entity, Relation, Entity, Year)`.
4. **Temporal KG builder** — one cumulative snapshot per year; fuzzy entity dedup (RapidFuzz token-sort ratio ≥ 0.85), type-constrained and domain-isolated; edge stores first observed year.
5. **Dual-channel embedding detector** — Node2Vec (128-dim, walk length 80, window 10, p=q=1, 10 epochs, seed 42) per annual snapshot + orthogonal Procrustes alignment to previous year; SPECTER (768-dim, BERT-based; SPECTER2 planned but unavailable) of `surface_form + " [type]"`, time-independent; α-weighted vector fusion; similarity delta; gap score; near-duplicate filter; FAISS top-20 structural neighbors → top-500 gaps.
6. **Velocity re-ranker** — as originally proposed (HISTORICAL): `vel(u) = (count_2024(u) − count_2022(u)) / 2`; `priority = gap_score × mean(vel(u), vel(v))`. As implemented after the 2026-11-27 revision: cutoff-local rolling `W(c)=[c-2,c]` K=3 mean-of-deltas, velocities clamped to [0, P95], `vbar=mean`, `priority = fused_score × vbar` if `vbar>0` else `fused_score`, diversity cap ≤2 pairs per entity in the top-75; current results in `component6/output/ablation_velocity_{NLP,COVID}.md`.
7. **Interactive dashboard** — Streamlit + PyVis + Plotly; 4 tabs: Corpus Overview, Top Gaps, Graph Timeline, Validation.

**Core equations** (verified line-by-line in `equations_mapping.md`, 21 total): quality score (sampling), cosine, canonical entity, canonicalization threshold τ=0.85, cumulative graph, graph delta, Node2Vec params, Procrustes, SPECTER encoding, fused vector, fused similarity, gap score, FAISS inner product, near-duplicate filter, velocity, velocity window (2022–2024 in the paper; now rolling `W(c)=[c-2,c]`, K=3, with the old fixed endpoint retained only as legacy), priority, cutoff split, pre-cutoff graph/embeddings, hit test.

---

## 9. System Architecture / Workflow / Model / Block / UML Diagrams

**Top-level block flow** (from `README.md` architecture and the DOCX §SYSTEM ARCHITECTURE):

```
[Sources: ACL Anthology / arXiv / S2 / CORD-19 / OpenAlex / Europe PMC / PubMed]
        │  Component 1: 6 collector scripts → data/{nlp,covid}/*.json (frozen snapshot)
        ▼
[Component 2] SciBERT NER + relation classifier → {domain}_entities.json, _relations.json
        │  (canonicalization: rapidfuzz ≥0.85, type-constrained)
        ▼
[Component 3] Retrospective validation (pre-cutoff scoring → post-cutoff co-mention) ──► validation_*.json/.md
        │
[Component 4] build_graph.py → six cutoff-local NetworkX MultiDiGraphs (domain × reviewer cutoff) + static graph_viewer.html
        ▼
[Component 5] 01 slices → 02 Node2Vec+Procrustes → 03 SPECTER → 04 fuse+FAISS rank → 05 evaluate
        │                                    └──► ablation_*.md/json, top_gaps_*_latest.json
        ▼
[Component 6] cutoff-local C5 gaps → 01 S2 batch citation lookup (ACL/DOI external ids, Bounded 429 retry; coverage sidecar) → 02 rolling citation-weighted velocity W(c)=[c-2,c] K=3
        │                    → 03 rerank (clamp + diversity cap) → 04 strict evaluate (Wilson CI, ≥10 seeds)
        │                    → ablation_velocity_*.md/json, top_velocity_gaps_*.json (+ reranked_legacy/ for comparison)
        ▼
[Component 7] dashboard/ export_real_*.py → 32 CSVs → app.py (Streamlit, 4 tabs)
```

**Component 5 detailed workflow** (verbatim Mermaid from `component5/README.md`):

```mermaid
flowchart TD
    CP2[Component 2 Outputs\n(NLP/COVID entities + relations JSON)] --> S1[01_build_slices.py\nper-year cumulative DiGraph slices]
    S1 --> S2[02_structural_embeddings.py\nNode2Vec 128-dim + Procrustes alignment]
    CP2 --> S3[03_semantic_embeddings.py\nSPECTER / MiniLM surface_form + type embeddings]
    S2 --> S4[04_fuse_and_rank.py\nFAISS top-K structural neighbors\n+ fuse with semantic\n+ rank gaps per alpha]
    S3 --> S4
    S4 --> S5[05_evaluate.py\nretrospective co-mention check\nalpha sweep + ablations\nablation JSON + markdown + top-10 gaps]
    S5 --> OUT[component5/output/\nablation_*.json + .md\ntop_gaps_*.json]
```

**Component 6 pipeline** (from `component6/README.md`):

```
Cutoff-local Component 5 gaps ──→ 01_fetch_citations ──→ S2 batch lookup by ACL:/DOI: id
                                     └─→ citation-weighted velocity (coverage reported per year)
                                                  ▼
                         02_entity_velocity → per-cutoff velocity W(c)=[c-2,c], K=3, mean-of-deltas
                                              (+ legacy 2022–2024 endpoint for comparison)
                                                  ▼
                         03_rerank → clamp [0, P95]; vbar=mean; priority=fused_score*vbar (or
                                     fused_score if vbar<=0); ≤2 pairs/entity in top-75 → reranked/
                                     + reranked_legacy/
                                                  ▼
                         04_evaluate → strict hit (PRIMARY, Wilson 95% CI, ≥10 seeds, α=0 headline)
                                      vs lenient (secondary) vs random; McNemar vs fused-only
```

**Data model / UML-style class sketch** (derived from the JSON schemas documented in `COMPONENT2_REPORT_SCIBERT.md` §"What Component 3 should consume" and the export scripts):

```
Paper            {paper_id, title, abstract, year, domain}
EntityMention    {entity_id, canonical_id, type, surface_form, confidence, year, paper_id, domain}
Relation         {source_id, target_id, relation_type, scierc_relation_type, year, paper_id, domain}
GraphSlice       {domain, year, nodes=[canonical_id], edges=[Relation], cumulative}
EmbeddingMatrix  {domain, kind=structural|semantic, dim, year(s), id_map:{canonical_id→row}}
Gap              {entity_a, entity_b, surface_forms, types, structural_score,
                  semantic_score, fused_score, alpha, year}
RankedGap        extends Gap with {vel_u, vel_v, priority, citation_path}
ValidationRun    {domain, cutoff, top_k, min_papers, scored, hits, misses, hit_rate}
```

---

## 10. Key Components / Features & Modules

| # | Directory | Purpose | Key outputs |
|---|---|---|---|
| 1 | `data_collection/` | 6 collector scripts (ACL Anthology, S2, arXiv, CORD-19 filter, COVID harvest, preprocess/sample) | `nlp_corpus_sampled.json` (1,400), `covid_corpus_sampled.json` (840); `SAMPLING_REPORT.md` |
| 2 | `component2_entity_relation_extraction/` | **Canonical** SciBERT NER + relation extraction, eval, normalization | `*_entities.json` (28,463 / 11,918), `*_relations.json` (22,690 / 8,081), `COMPONENT2_REPORT_SCIBERT.md` |
| 2b | `com2_using_3models/` | Multi-model evolution (SciBERT + RoBERTa + PubMedBERT), reference only | `all_models_stats.json`, `COMPONENT2_MODEL_COMPARISON.md` |
| 3 | `component3/` | Retrospective validation; cutoff 2019/2020/2021 × 2 domains | `validation_*.json/.md`, `COMPONENT3_REPORT.md` |
| 4 | `component4/` | Six cutoff-local NetworkX MultiDiGraphs + static HTML viewer | `output/graphs/*.gpickle`, `graph_viewer.html`, `graph_summary.json` |
| 5 | `component5/` | Cutoff-local slices → Node2Vec → SPECTER → score fusion → FAISS rank → strict validation | 24 slices, 24 structural + 6 semantic matrices, 30 gap/meta/traj files, `ablation_*.md/json`, `statistics.md`, `top_gaps_*_latest.json` |
| 6 | `component6/` | Cutoff-local C5 gaps → rolling citation-weighted velocity → clamped rerank → strict evaluation | `reranked/` (60 JSON) + `reranked_legacy/` (60 JSON), 8 per-cutoff velocity + 8 legacy/build logs, 2 citation caches + 2 coverage sidecars, 2 ablation JSON + 2 MD, 2 `top_velocity_gaps_*_latest.json` (146 files total) |
| 7 | `dashboard/` | Streamlit explorer with real-data bridge | `app.py`, `config.py`, `data_loader.py`, `gap_engine.py`, 3 `export_real_*.py`, 32 CSVs |

**Dashboard features** (`dashboard/BUILD.md` §Architecture note): year-range slider for animated KG growth (PyVis); top-10 ranked gaps with trend lines, velocity indicators and supporting paper abstracts; graph timeline with focus concept; retrospective validation tab (demo and real modes).

---

## 11. Algorithms and Methods Used / Technologies, Frameworks, Tools

**Algorithms / methods** (all mapped to code in `equations_mapping.md`):
- Quality-scored stratified sampling (venue tier + authors + title + venue expectancy + abstract + ID; max 60 NLP / 55 COVID)
- SciBERT fine-tuning for NER; SciBERT span-pair classifier for relations (SciERC supervision); spaCy baseline, RoBERTa and PubMedBERT compared
- Fuzzy canonicalization: RapidFuzz token-sort ratio ≥ 0.85, type-constrained, domain-isolated; near-duplicate filter (Levenshtein ≥ 0.75 OR token-sort ≥ 0.90 in the paper's Eq. 14; `component5/README.md` documents a 0.85 normalized-ratio variant — both thresholds appear in different code paths)
- Cumulative yearly directed graphs; graph-delta statistics
- Node2Vec (d=128, walk length ℓ=80, window w=10, p=q=1, epochs=10, seed=42) + chained orthogonal Procrustes alignment (SVD; Schönemann 1966)
- SPECTER v1 document embedding (768-d) of surface form + type label; MiniLM (384-d) fallback; time-independent
- α-weighted late fusion with L2 normalization; cosine similarity; FAISS `IndexFlatIP` top-20 structural-neighbor candidate generation (avoids ~82M pairs/year/α)
- Gap score with convergence-delta term; random and co-occurrence baselines
- Entity velocity (2026-11-27): cutoff-local rolling `W(c)=[c-2,c]` K=3 mean-of-deltas (legacy fixed 2022–2024 endpoint retained for before/after comparison), **citation-weighted from S2** where resolvable (coverage disclosed); clamp to [0, P95], `vbar=mean`, `priority = fused_score × vbar` if `vbar>0` else `fused_score`, ≤2 pairs per entity in top-75
- Retrospective holdout validation: pre-cutoff graph/embeddings, post-cutoff lexical co-mention materialization test (surface tokens ≥ 4 chars)
- Ablation design: α ∈ {0, 0.25, 0.5, 0.75, 1}; structural_only, semantic_only, random_baseline (3 seeds: 42, 123, 456); top-75 per setting
- Component 6 velocity ablation (2026-11-27): strict hit as PRIMARY with Wilson 95% CI, ≥10 seeds [1–10], own-pool random baseline, paired McNemar vs fused-only α=0; α=0 is the headline and α=0.5 only the fusion control — `component6/output/ablation_velocity_{NLP,COVID}.md`.

**Technologies / frameworks / tools** (`README.md` §Technologies; component READMEs): Python 3.12 (Anaconda at `/opt/anaconda3/bin/python3`), PyTorch, HuggingFace Transformers, SciBERT / RoBERTa / PubMedBERT, SPECTER (v1 in practice; SPECTER2 planned), SciERC, spaCy, NetworkX, node2vec, FAISS (`faiss-cpu`), rapidfuzz, SciPy (`orthogonal_procrustes`), scikit-learn, NumPy, Pandas, Streamlit, PyVis, Plotly, OpenAlex / Europe PMC / PubMed / arXiv / ACL Anthology / CORD-19 / Semantic Scholar API. CPU for Node2Vec and FAISS (seed 42, exact index); SPECTER computed on CUDA in 277.84 s.

---

## 12. Implementation and Results

### 12.1 Extraction quality (`paper_with_equations.tex` §IV-A; `COMPONENT2_MODEL_COMPARISON.md`)

| Model | P | R | Entity F1 (SciERC test, n=551 sentences) | Typed relation share NLP / COVID |
|---|---|---|---|---|
| SciBERT | 0.611 | 0.585 | **0.5974** | **65.9% / 45.6%** |
| RoBERTa | 0.549 | 0.580 | 0.5642 | 61.1% / 39.7% |
| PubMedBERT | 0.591 | 0.626 | **0.6082** (best F1) | 61.6% / 34.6% |
| spaCy baseline | — | — | not scored | 4.3% / 2.6% |

SciBERT was selected despite PubMedBERT's +0.011 F1 because it gives the highest typed-relation share. Relation classifier (SciBERT only): F1 **0.689** on 3,248 test pairs. "Other" class = 31.6% NLP / 35.9% COVID entities → noisy entities reach the gap list.

### 12.2 Corpus and extraction totals (SciBERT production, on disk)

| | NLP | COVID |
|---|---|---|
| Papers | 1,400 (200/yr × 7) | 840 (140/yr × 6) |
| Entities extracted | 28,463 | 11,918 |
| Relations extracted | 22,690 | 8,081 |
| Surface forms → canonical IDs | 15,084 → 12,867 | 6,117 → 5,500 |
| Entity types | Method 36.8%, Other 31.6%, Task 17.1%, Material 10.6%, Metric 3.9% | Other 35.9%, Method 30.2%, Material 20.7%, Task 11.1%, Metric 2.2% |
| Papers with zero entities / relations | 0 / 8 | 6 / 92 |

### 12.3 Cumulative graph growth — SUPERSEDED (retained only for the submitted paper)

**Note (2026-11-27):** the table below comes from the submitted 1,400/840 corpus and is kept only as a record of the paper's Table II. It must not be quoted as a current result. Component 4 now builds six **cutoff-local** graphs from the 2,800/1,200 corpus; current counts and leakage-free per-year growth are in `component4/graph_summary.json` (`graphs.*.cumulative_by_year`) and `component4/README.md` §4.

Original table (`paper_with_equations.tex` Table II; old `component4/graph_summary.json`):

| Year | NLP nodes | NLP edges | COVID nodes | COVID edges |
|---|---|---|---|---|
| 2018 | 1,815 | 2,823 | — | — |
| 2019 | 3,336 | 5,648 | 783 | 1,016 |
| 2020 | 4,840 | 8,660 | 1,346 | 1,926 |
| 2021 | 6,299 | 11,572 | 1,881 | 2,950 |
| 2022 | 7,810 | 14,670 | 2,614 | 4,504 |
| 2023 | 9,257 | 17,942 | 3,285 | 6,040 |
| 2024 | 10,611 | 21,413 | 3,968 | 7,509 |

Both graphs are sparse: average total degree ≈ 4.0 (NLP) and 3.8 (COVID) in 2024. Node2Vec fit time: 4.6 s (2018 NLP) → 61.7 s (2024); 4.0 → 20.3 s across COVID slices.

### 12.4 Fusion-weight ablation — HISTORICAL (submitted corpus, lenient hit)

The table below is the **superseded** lenient-hit result. Current strict-hit (primary) rates
from the rebuilt cutoff-local pipeline, with n=75 and Wilson 95% CIs, are in
`component5/output/ablation_{NLP,COVID}.md`; headline α=0 is 2.7%/0.0%/0.0% (NLP 2021–23)
and 13.3%/13.3%/14.7% (COVID 2020–22). Lenient remains ~90%+, which is why the old
numbers must not be quoted as current results. Coverage limit: only 6–21 of each cutoff's
top-75 pairs have both canonical IDs mapped onto holdout papers.

Hit rate %, top-75 per setting, lexical post-cutoff co-mention check:

| Setting | NLP 2021 | NLP 2022 | NLP 2023 | COVID 2020 | COVID 2021 | COVID 2022 |
|---|---|---|---|---|---|---|
| α=0 (semantic only) | **92.0** | **85.3** | **82.7** | **94.7** | **92.0** | **89.3** |
| α=0.25 | 76.0 | 78.7 | 73.3 | 69.3 | 80.0 | 76.0 |
| α=0.5 (default) | 64.0 | 68.0 | 54.7 | 36.0 | 42.7 | 49.3 |
| α=0.75 | 25.3 | 36.0 | 20.0 | 22.7 | 13.3 | 5.3 |
| α=1 (structural only) | 20.0 | 29.3 | 16.0 | 12.0 | 2.7 | 5.3 |
| random baseline | 48.0 | 58.7 | 50.2 | 17.3 | 22.7 | 24.9 |

**Finding:** hit rate does not rise with structural weight; semantic-only is best everywhere; structural-only falls below random in all six cases. The setting ordering is identical in both domains — the one result that holds up across domains, but it disagrees with the expectation that fusion helps.

### 12.5 Velocity re-ranking — CURRENT strict results (2026-11-27); old lenient table HISTORICAL

Current source of truth: `component6/output/ablation_velocity_{NLP,COVID}.md` (and their
JSON counterparts). Migrated to cutoff-local C5 gaps, rolling `W(c)=[c-2,c]` K=3
mean-of-deltas, P95-clamped priority and ≤2 pairs per entity; PRIMARY metric is strict
hit (both mapped canonical IDs extracted from one post-cutoff paper) with Wilson 95% CI,
≥10 seeds, headline α=0, and paired McNemar against fused-only α=0. Legacy 2022–2024
results are reported side by side from `reranked_legacy/`.

Strict hits / 75 per setting (full Wilson CIs in the ablation MD):

| Setting | NLP 2021 | NLP 2022 | NLP 2023 | COVID 2020 | COVID 2021 | COVID 2022 |
|---|---|---|---|---|---|---|
| Fused only α=0 (HEADLINE, C5) | 2/75 | 0/75 | 0/75 | 10/75 | 10/75 | 11/75 |
| Velocity corrected (rolling K=3, clamped) | 1/75 | 0/75 | 1/75 | 6/75 | 3/75 | 3/75 |
| Velocity legacy (2022–2024 endpoint) | 2/75 | 1/75 | 0/75 | 3/75 | 1/75 | 4/75 |
| Random baseline (≥10 seeds, own pool) | 0/750 | 0/750 | 0/750 | 0/750 | 0/750 | 1/750 |

**Finding:** corrected velocity is no better than fused-only α=0 overall (14/450 vs
33/450 strict hits pooled) and is below fused-only at five of six cutoffs; the single
NLP 2023 hit is not a significant McNemar difference (p=1.0 in both domains). The
velocity re-ranker is **not shown to help under strict validation**. Lenient co-mention
rates remain a secondary metric; the leaky legacy path is retained only for before/after
comparison.

HISTORICAL table — submitted 1,400/840 corpus, lenient co-mention hit, fixed
2022–2024 velocity window; retained as a record of the paper's Table III and
superseded by the strict table above (do not quote as current):

| Setting | NLP 2021 | NLP 2022 | NLP 2023 | COVID 2020 | COVID 2021 | COVID 2022 |
|---|---|---|---|---|---|---|
| Fused only (C5 α=0.5) | **64.0** | 68.0 | 54.7 | **36.0** | **42.7** | **49.3** |
| Velocity re-ranked | 48.0 | **72.0** | **61.3** | 28.0 | 22.7 | 37.3 |
| Random from pool | 54.7 | 58.2 | 54.2 | 20.4 | 24.4 | 26.2 |

Historical reading of that superseded table: 4,601 / 12,867 NLP and 2,319 / 5,500 COVID entities receive a velocity; the rest get 0. NLP: 2,193 positive, 2,258 negative; COVID: 1,154 positive, 1,097 negative. **Mixed/negative result:** NLP improves at 2022 (+4.0) and 2023 (+6.6) but loses 16.0 at 2021; COVID loses 8/20/12 points at all three cutoffs. The paper concludes: *"On this evidence the re-ranker as implemented is not shown to help."* Three causes: mention count ≠ citation impact; list collapses (9 of top 10 NLP pairs contain `XLT`); velocity window 2022–2024 overlaps the holdout (which can only flatter the re-ranker). The corrected rolling window removes that overlap yet still does not beat fused-only — see the current strict table above.

### 12.6 Component 3 standalone retrospective validation (`COMPONENT3_REPORT.md`)

| Cutoff | NLP hit rate | COVID hit rate |
|---|---|---|
| 2019 | 66.7% (50/75) | 0.0% (0/75 — only one pre-cutoff year, candidate pool collapses) |
| 2020 | 58.7% (44/75) | 18.7% (14/75) |
| 2021 | 57.3% (43/75) | 17.3% (13/75) |

NLP hit rate *increases* with earlier cutoffs (longer holdout window) — the signal persists over 2–5 years. Run-to-run variance ±2 hits (NLP), ±1–2 (COVID), so report one decimal place only. Note the paper's Table III co-occurrence baseline (57.3% NLP @2021; 18.7%/17.3% COVID @2020/2021) matches these numbers.

### 12.7 Example top gaps (`component5/output/ablation_NLP.md`, α=0.5, 2024)

1. `dialogue summaries [Other]` ↔ `Abstractive Dialogue Summarization [Task]` — fused 0.9777
2. `Machine Learning Papers [Material]` ↔ `automatic machine learning pipeline [Method]` — 0.9770
3. `contrastive learning framework [Method]` ↔ `exemplar-wise contrastive learning [Method]` — 0.9738

Caveat from the paper: some top pairs are one idea under two names or extraction noise (`pla`/`other`, `ER)`/`LCG)`); the near-duplicate filter removes many but not all.

### 12.8 Dashboard bridge (`dashboard/BUILD.md`)

32 real-data CSVs: entities 12,867 / 5,500; edges 22,690 / 8,081; citations 9,202 rows / 4,601 NLP entities and 4,638 / 2,319 COVID; node2vec 7 NLP years (1,815→10,611) and 6 COVID years (783→3,968); specter2 replicated per year (10,611 / 3,968). Max diff vs source `.npy`: 4.98e-07 (float rounding). `sample_n=400` for interactive dashboard ablation scoring. Those numbers describe
the pre-revision bridge; current dashboard counts (24,195/8,688 entities, 41,728/
11,674 citation rows, 30 cutoff-local embedding CSVs) are in `dashboard/BUILD.md`.
Citation CSVs are a display proxy derived from the current per-cutoff C6 velocity,
which is citation-weighted from S2; the proxy is not raw paper citation counts.

---

## 13. Summary (Findings, Limitations, Future Directions)

**Findings**
1. A full 7-component pipeline was implemented and run end-to-end on two domains, producing reproducible artifacts (extractions, graphs, embeddings, ranked gaps, ablations, dashboard).
2. Entity extraction is modest: best F1 ≈ 0.608 (PubMedBERT); SciBERT 0.597 selected for typed-relation share; relation F1 0.689. "Other" entities are ~32–36% of output.
3. **Semantic-only ranking wins at every cutoff in both domains** (82.7–94.7%); fusion at α=0.5 lands between the channels; structural-only is worst and below random. The structural channel adds nothing under the current lexical evaluation.
4. The velocity re-ranker is **not shown to help under strict validation**: corrected velocity (cutoff-local rolling K=3, P95-clamped, ≤2 pairs/entity) is no better than fused-only α=0 overall (14/450 vs 33/450 strict hits) and McNemar shows no significant differences. The old lenient result (mixed in NLP, negative at all COVID cutoffs) is HISTORICAL (§12.5).
5. The setting ordering is the same in both domains — the one cross-domain-consistent result.
6. Component 3's independent check shows a stable NLP signal (57–67%) and a weaker COVID signal (17–19%), collapsing at too-early cutoffs.

**Limitations** (paper §IV "Limitations"; component reports)
- Small sampled corpora (420–600 post-cutoff papers), not the full literature.
- Lexical, lenient hit check: any shared ≥4-char token counts; favors name-similar pairs; semantic advantage is partly an artifact of the check.
- Surface forms taken from the whole corpus → small post-cutoff leakage into semantic vectors and hit check.
- Semantic channel embeds **names only**, not paper text or citation context (SPECTER2 was planned but unavailable).
- No trajectory term in the α-sweep runs; velocity is now citation-weighted from S2 where resolvable, but coverage is incomplete and year-skewed (old-style ACL ids are unresolvable through S2's batch path). The old fixed window overlapped the holdout; the corrected rolling `W(c)=[c-2,c]` K=3 window does not, though the leaky path remains for comparison.
- Best entity F1 ≈ 0.6 → noisy entities reach gap lists; no coreference resolution or external KB linking.
- Component 5 numbers are from one run with fixed seeds and no confidence intervals; Component 6 now reports Wilson 95% CIs and ≥10 random seeds. No human/expert review of gap quality (despite the DOCX proposing expert validation).
- Sweep cutoffs differ between domains; co-occurrence baseline ran at different cutoffs.
- S2 API coverage is partial → citation-weighted velocity is an approximation; unresolved papers contribute zero. Report per-domain/year coverage and do not claim a complete citation-impact evaluation.

**Future directions** (paper §VI; `README.md` §Future Improvements)
1. Add the trajectory (Δsim) term to the main gap-score ranking path.
2. Improve S2 citation coverage (a bounded title-search fill is needed for old-style ACL Anthology ids, which S2's `ACL:` batch path cannot resolve) and re-run the velocity ablation; the cutoff-local rolling window ending at the cutoff year is already implemented (§12.5).
3. Build entity vectors from paper text with SPECTER2/SciRepEval-style representations, not just names.
4. Stricter materialization check (e.g., both entities extracted from the same paper, or same sentence).
5. Expert review of top gaps and a larger corpus (extend past 2024 as citations mature).
6. Consolidate the two Component 2 trees; add unit tests; `pyproject.toml`; Docker containerization; top-level `data/processed/`.
7. Wire real-data validation into the dashboard UI; add embedding-based gap scoring there.

---

## 14. Bibliography

Source of truth: `/Users/anjan/Desktop/content/references.bib` (the LaTeX `\bibliography{references}` resolves here, **not** inside the project — copy it next to the `.tex` before compiling). 38 entries; the works actually cited by the paper are listed first.

**Cited in `paper_with_equations.tex`:**
1. Kinney, R. et al. (2023). *The Semantic Scholar Open Data Platform.* arXiv:2301.10140.
2. Radev, D. R., Muthukrishnan, P., & Qazvinian, V. (2009). *The ACL Anthology Network Corpus.* NLPIR4DL, ACL, pp. 54–61.
3. Wang, L. L. et al. (2020). *CORD-19: The COVID-19 Open Research Dataset.* 1st Workshop on NLP for COVID-19 at ACL 2020.
4. Beltagy, I., Lo, K., & Cohan, A. (2019). *SciBERT: A Pretrained Language Model for Scientific Text.* EMNLP-IJCNLP, pp. 3615–3620.
5. Luan, Y., He, L., Ostendorf, M., & Hajishirzi, H. (2018). *Multi-task Identification of Entities, Relations, and Coreference for Scientific Knowledge Graph Construction (SciERC).* EMNLP, pp. 3219–3232.
6. Liu, Y. et al. (2019). *RoBERTa: A Robustly Optimized BERT Pretraining Approach.* arXiv:1907.11692.
7. Gu, Y. et al. (2021). *Domain-Specific Language Model Pretraining for Biomedical NLP (PubMedBERT).* ACM THI 3(1), 1–23.
8. Hagberg, A. A., Schult, D. A., & Swart, P. J. (2008). *Exploring Network Structure, Dynamics, and Function Using NetworkX.* SciPy 2008, pp. 11–15.
9. Grover, A. & Leskovec, J. (2016). *node2vec: Scalable Feature Learning for Networks.* KDD, pp. 855–864.
10. Cohan, A. et al. (2020). *SPECTER: Document-level Representation Learning using Citation-informed Transformers.* ACL, pp. 2270–2282.
11. Singh, A. et al. (2023). *SciRepEval: A Multi-Format Benchmark for Scientific Document Representations.* EMNLP, pp. 5548–5566.
12. Johnson, J., Douze, M., & Jégou, H. (2019/2021). *Billion-scale Similarity Search with GPUs.* IEEE Trans. Big Data 7(3), 535–547.
13. Douze, M. et al. (2024). *The Faiss Library.* arXiv:2401.08281.
14. Sybrandt, J., Tyagin, I., Shtutman, M., & Safro, I. (2020). *AGATHA: Automatic Graph-mining And Transformer based Hypothesis generation Approach.* arXiv:2002.05635.
15. Choudhury, N., Faisal, F., & Khushi, M. (2019). *Mining Temporal Evolution of Knowledge Graph and Genealogical Features for Literature-based Discovery Prediction.* arXiv:1907.09395.
16. Jung, S. & Segev, A. (2022). *Analyzing the Generalizability of the Network-based Topic Emergence Identification Method.* Semantic Web 13, 1–17.
17. Ghosh, A. (2026). *ResearchRAG: A Knowledge-Graph-Enhanced Hybrid Multi-Agent RAG Framework...* Research Square, doi:10.21203/rs.3.rs-10028443/v1.
18. Xie, R., Yu, W., & Huang, J. (2023). *Temporal Knowledge Graph Embedding Learning Through Multi-Aspect.* MLBDBI, pp. 99–103.
19. Zhang, Y. et al. (2024). *A Survey on Temporal Knowledge Graph Embedding: Models and Applications.* Knowledge-Based Systems 304, 112454.
20. Wang, J. et al. (2023). *A Survey on Temporal Knowledge Graph Completion.* arXiv:2308.02457.
21. Ammar, W. et al. (2018). *Construction of the Literature Graph in Semantic Scholar.* NAACL-HLT (Industry Papers), pp. 84–91.

**Additional entries in `references.bib` (tools/supporting methods):** Honnibal & Montani (2020) spaCy; Bachmann (2021) RapidFuzz; Schönemann (1966) orthogonal Procrustes; Hamilton et al. (2016) diachronic embeddings; Priem et al. (2022) OpenAlex; Europe PMC Consortium (2015); Wheeler et al. (2007) NCBI; Loshchilov & Hutter (2017) AdamW; Wang et al. (2020) MiniLM; Levenshtein (1966); Sever et al. (2019) bioRxiv; Bordes et al. (2013) TransE; Blondel et al. (2008) Louvain; Robertson & Zaragoza (2009) BM25; Zhang et al. (2019) BERTScore; Voorhees et al. (2021) TREC-COVID; Zhang et al. (2024) OAG-Bench; Hochreiter & Schmidhuber (1997) LSTM.

**Known bibliography gaps (from the files, not inferred):** `paper_with_equations.tex` contains a TODO noting `dachepally2026` has **no entry in references.bib** and no stable source was found — it must be added or its citation/paragraph removed before submission. Also, `paper_with_equations.tex` line 476 references a `references` bib file that is not present in the project directory, so the LaTeX build will fail until `references.bib` is copied in from `/Users/anjan/Desktop/content/`.
