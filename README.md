# Temporal Knowledge Graph Embedding for Emerging Research Gap Detection

A 7-component ML/NLP pipeline that discovers emerging research gaps in scientific literature by building temporal knowledge graphs from paper corpora, extracting entities and relations with SciBERT, computing structural + semantic embeddings, and ranking candidate gaps by fused similarity.

**Domains:** NLP (ACL Anthology + arXiv, 2018–2024, 2,800 papers) · COVID-19 (multi-source, 2019–2024, 1,200 papers) — active revised corpus; submitted paper used 1,400/840.

**Paper:** `paper_with_equations.tex` (IEEE Access format) · [DOCX version](Temporal%20Knowledge%20Graph%20Embedding%20for%20Emerging%20Research%20Gap%20Detection%20in%20Scientific%20Literature%20(1).docx)

---

## Architecture

```
capstone_sep_15/
├── data_collection/        # Component 1 — data ingestion (6 collector scripts)
│   ├── data/
│   │   ├── nlp/            # Raw + sampled NLP corpus JSONs
│   │   └── covid/          # Raw + sampled COVID corpus JSONs
│   └── scripts/            # 01–06 collector scripts
│
├── component2_entity_relation_extraction/   # Component 2 (original SciBERT pipeline) — CANONICAL
│   ├── scripts/            # NER + relation extraction, baseline, validation
│   ├── output/             # Consolidated {NLP,COVID}_entities.json, _relations.json
│   ├── reports/            # Component 2 report
│   └── logs/
│
├── com2_using_3models/     # Component 2 (multi-model evolution: SciBERT + RoBERTa + PubMedBERT) — reference only
│   ├── scripts/            # Multi-model extraction pipeline + extra eval scripts
│   ├── output/             # Per-model subdirectories + consolidated outputs (identical to canonical tree)
│   ├── reports/            # Model comparison report
│   └── logs/
│
├── component3/             # Component 3 — retrospective validation
├── component4/             # Component 4 — cutoff-local NetworkX graphs + static HTML viewer
├── component5/             # Component 5 — structural + semantic embeddings, gap ranking, evaluation
├── component6/             # Component 6 — cutoff-local citation-weighted velocity (S2; mention fallback) + reranking
│
├── dashboard/              # Component 7 — Streamlit interactive explorer
│   ├── app.py              # Main Streamlit app
│   ├── config.py           # Shared paths & constants
│   ├── data_loader.py      # Data loading utilities
│   ├── gap_engine.py       # Gap ranking logic
│   ├── make_demo_embeddings.py
│   ├── export_real_entities_edges.py   # C2 JSON → dashboard CSV (entities + edges)
│   ├── export_real_embeddings.py       # C5 .npy → dashboard CSV (node2vec + specter2)
│   ├── export_real_citations.py        # C6 velocity JSON → dashboard CSV (citations)
│   ├── exports/            # Generated CSV exports (gitignored)
│   └── BUILD.md            # Real-data bridge documentation
│
├── paper_with_equations.tex              # Journal paper (LaTeX, IEEE Access format)
├── equations_mapping.md                  # Equation-to-code line mapping for the paper
├── DATASET_SOURCES_AND_LINKS.md          # Centralized catalog of all dataset sources & download links
└── docs/                   # (future — currently top-level .md files serve this role)
```

## Components

| # | Directory | Purpose | Key outputs |
|---|-----------|---------|-------------|
| 1 | `data_collection/` | Collect papers from ACL Anthology, Semantic Scholar, arXiv, CORD-19, PubMed, Europe PMC, OpenAlex | `data/nlp/*.json`, `data/covid/*.json` (1400 NLP + 840 COVID) |
| 2 | `component2_entity_relation_extraction/` | SciBERT NER + relation extraction over sampled corpus | `{domain}_entities.json` (59,862 NLP / 18,602 COVID mention records; 24,195 / 8,688 canonical IDs), `{domain}_relations.json` (49,563 / 14,295) |
| 2b | `com2_using_3models/` | Same task with 3 transformer backbones for comparison | Per-model outputs + comparison report |
| 3 | `component3/` | Retrospective validation: predict gaps pre-cutoff, check post-cutoff co-occurrence | `output/validation_*.json/.md` |
| 4 | `component4/` | Build six cutoff-local NetworkX DiGraphs (domain × reviewer cutoff) from C1 train views + static HTML viewer | `output/graphs/*.gpickle`, `graph_viewer.html`, `graph_summary.json` |
| 5 | `component5/` | Cutoff-local Node2Vec + SPECTER → score fusion → FAISS rank → strict validation | `output/gaps/` (30 gap/meta/traj), 24 slices, 6 semantic matrices, `ablation_*.md/json`, `statistics.md`, `top_gaps_*_latest.json` |
| 6 | `component6/` | Cutoff-local C5 gaps → rolling citation-weighted velocity `W(c)=[c-2,c]` (K=3, S2 API) → clamped priority re-rank → strict-hit evaluation | `output/reranked/` (60 JSON), `output/reranked_legacy/` (60 JSON), 8 per-cutoff velocity + 8 legacy/build logs, 2 citation caches + 2 coverage sidecars, 2 ablation JSON + 2 MD, 2 `top_velocity_gaps_*_latest.json` (146 files total) |
| 7 | `dashboard/` | Streamlit app to explore gaps, graph timeline, validation results. Reads **real** Component 2/5/6 data via export scripts | `app.py` + supporting modules + `exports/` CSVs |

## Technologies

- **Python 3.12** (Anaconda distribution recommended; see Setup)
- **PyTorch + Transformers** (SciBERT, RoBERTa, PubMedBERT for NER/relation extraction)
- **NetworkX** (temporal graph slicing)
- **Node2Vec** (structural embeddings)
- **Sentence Transformers / SPECTER** (semantic embeddings)
- **FAISS** (gap ranking via cosine similarity)
- **rapidfuzz** (entity normalization, near-duplicate filtering)
- **Streamlit + Pyvis + Plotly** (interactive dashboard)
- **Pandas + NumPy + SciPy** (data processing)

## Setup

### Prerequisites

- Python 3.12 with Conda/Anaconda (the project was developed with `/opt/anaconda3/bin/python3`)
- Internet access for: HuggingFace model downloads, Semantic Scholar API, ACL Anthology XML, arXiv API

### Environment

```bash
# Recommended: use the Anaconda Python 3.12 that the project was developed with
# On macOS with Homebrew Python 3.14, install deps into a venv:
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Dependencies

See `requirements.txt` (root) for the core pipeline. Component 2's `com2_using_3models/requirements.txt` has additional model-training dependencies.

### Environment Variables

```bash
# Optional but recommended — raises Semantic Scholar API rate limit from
# 100 req/5min to 1 req/sec sustained. Get a free key at:
# https://www.semanticscholar.org/product/api
export S2_API_KEY=your_key_here
```

Without `S2_API_KEY`, the pipeline uses a slower rate-limited fallback (3.5s between requests).

## Running the Pipeline

All scripts use relative paths derived from their own location. Run from the project root or from within each component directory.

### Component 1 — Data Collection

```bash
cd data_collection/scripts

# 1/4: ACL Anthology (NLP primary corpus)
python 01_collect_acl_anthology.py --years 2018 2019 2020 2021 2022 2023 2024

# 2/4: Semantic Scholar enrichment + COVID search
python 02_collect_semantic_scholar.py enrich --year 2023
python 02_collect_semantic_scholar.py covid-search --years 2023 2024

# 3/4: arXiv NLP preprints
python 03_collect_arxiv.py --years 2018 2019 2020 2021 2022 2023 2024

# 4/4: CORD-19 filtering + COVID harvesting + preprocessing
python 04_filter_cord19.py
python 05_collect_covid_papers.py
python 06_preprocess_and_sample.py   # produces nlp_corpus_sampled.json, covid_corpus_sampled.json
```

### Component 2 — Entity & Relation Extraction

```bash
cd component2_entity_relation_extraction/scripts

# Tier 1 baseline (no model downloads needed)
python extract_entities_relations_baseline.py

# Tier 2 SciBERT NER + relation extraction (requires internet for SciERC + model download)
python extract_entities_relations_scibert.py --train   # one-time: fine-tune the NER head on SciERC
python extract_entities_relations_scibert.py --run     # inference over the sampled corpora
python extract_relations_scibert.py --train            # one-time: fine-tune the relation classifier
python extract_relations_scibert.py --run              # classify relations over the extracted entity spans

# Multi-model comparison (SciBERT + RoBERTa + PubMedBERT)
cd ../../com2_using_3models/scripts
python extract_entities_relations_multimodel.py --model all --step full
```

### Component 3 — Retrospective Validation

```bash
cd component3
# NLP cutoffs 2021/2022/2023; COVID cutoffs 2020/2021/2022
/opt/anaconda3/bin/python3 component3_retrospective_validation.py \
  --domain "NLP (ACL/arXiv)" --cutoff 2021
/opt/anaconda3/bin/python3 component3_retrospective_validation.py \
  --domain "COVID-19 (CS-adjacent)" --cutoff 2021
```

### Component 4 — Knowledge Graph

```bash
cd component4
# Six cutoff-local MultiDiGraphs from preprocessing/output/{DOMAIN}_{cutoff}_train/
# (NLP 2021/2022/2023, COVID 2020/2021/2022). No database or server needed.
/opt/anaconda3/bin/python3 build_graph.py

# Optional: one graph only
/opt/anaconda3/bin/python3 build_graph.py --domain NLP --cutoff 2021

# Open graph_viewer.html in a browser (local data, no server needed).
# vis-network itself is loaded from unpkg, so the first open needs internet.
```

Details, counts and validation gates: `component4/README.md`.

### Component 5 — Embeddings + Gap Ranking + Evaluation (cutoff-local)

```bash
cd /Users/anjan/Desktop/sdp
export SRC=/Users/anjan/Desktop/sdp/preprocessing/output
# Optional staging: export COMP5_OUTPUT_DIR=/Users/anjan/Desktop/sdp/component5/output_stage

/opt/anaconda3/bin/python3 component5/01_build_slices.py         --canonical-source "$SRC" --force
/opt/anaconda3/bin/python3 component5/02_structural_embeddings.py --canonical-source "$SRC" --force
/opt/anaconda3/bin/python3 component5/03_semantic_embeddings.py   --canonical-source "$SRC" --batch-size 32 --force
/opt/anaconda3/bin/python3 component5/04_fuse_and_rank.py        --canonical-source "$SRC" --force
/opt/anaconda3/bin/python3 component5/05_evaluate.py             --canonical-source "$SRC" --force
/opt/anaconda3/bin/python3 component5/eval_all.py                --canonical-source "$SRC" --force
```

No model substitution: SPECTER v1, Node2Vec 128-d and SciBERT are unchanged. See
`component5/README.md` for the strict-hit results and verification record.

### Component 6 — Citation-Weighted Velocity + Rerank (migrated 2026-11-27)

Rebuilt on cutoff-local Component 5 gaps (`component5/output/gaps/`) and the matching
`preprocessing/output/{DOMAIN}_{CUTOFF}_train/` entity views. Velocity is a rolling
cutoff-local window `W(c) = [c-2, c]` (K=3, mean-of-deltas), not the old fixed
2022–2024 endpoint. With an `S2_API_KEY`, `01` resolves paper citation counts through
Semantic Scholar's batch endpoint (`ACL:` for NLP, `DOI:` for COVID) and velocity is
**citation-weighted**; if the API is unreachable it writes `FALLBACK.txt` flags and
uses mention velocity instead. Coverage is recorded in
`output/citations/{DOMAIN}_citation_coverage.json` and must be reported alongside any
velocity result. Current numbers: `component6/output/ablation_velocity_{NLP,COVID}.md`.

```bash
cd component6

# Step 1: Resolve S2 citation counts (batch by external id). Use --title-fallback only
#         when /paper/search is not rate-limited; no key → FALLBACK.txt + mention velocity.
python 01_fetch_citations.py --force --max-requests 0

# Step 2: Per-cutoff entity velocity, W(c)=[c-2,c] K=3 (legacy 2022–2024 path retained for comparison)
python 02_entity_velocity.py

# Step 3: Rerank C5 gaps: clamp to [0, P95], vbar=mean, priority=fused_score*vbar if vbar>0 else fused_score;
#         diversity cap <=2 pairs per entity in the top-75
python 03_rerank.py

# Step 4: Strict-hit evaluation (Wilson 95% CI, >=10 seeds, McNemar); legacy reranked_legacy/ side by side
python 04_evaluate.py
```

### Component 7 — Dashboard

```bash
cd dashboard

# Export real pipeline data to dashboard CSV format (run after Components 2, 5, 6)
python export_real_entities_edges.py          # C2 JSON → entities + edges CSVs
python export_real_embeddings.py --force --prune-legacy   # C5 cutoff-local .npy → node2vec + specter2 CSVs
python export_real_citations.py               # C6 per-cutoff velocity JSON → citations CSVs

# Launch the dashboard
streamlit run app.py
```

## Datasets

| File | Description | Size |
|------|-------------|------|
| `data_collection/data/nlp/acl_anthology_{year}.json` | ACL Anthology papers per year (raw) | ~2.3–9 MB/year |
| `data_collection/data/nlp/arxiv_cscl_{year}.json` | arXiv CS-CL preprints per year | varies |
| `data_collection/data/nlp/nlp_corpus_sampled.json` | Consolidated 1400-paper NLP corpus | ~2 MB |
| `data_collection/data/nlp.zip` | Bundled NLP data archive | 11 MB |
| `data_collection/data/covid/covid_harvested_{year}.json` | COVID papers per year (raw) | ~1–2 MB/year |
| `data_collection/data/covid/covid_corpus_sampled.json` | Consolidated 840-paper COVID corpus | ~2 MB |
| `data_collection/data/covid/cord19_filtered_{year}.json` | CORD-19 filtered subset | varies |

## Documentation

| File | Description |
|------|-------------|
| `paper_with_equations.tex` | Full journal paper in LaTeX (IEEE Access format) with numbered equations |
| `equations_mapping.md` | Maps every equation in the paper to its source code location |
| `DATASET_SOURCES_AND_LINKS.md` | Centralized catalog of all dataset sources, portals, and download links |
| `dashboard/BUILD.md` | Documents the real-data export bridge (Component 7) |
| `component5/working_log.md` | Component 5 development log |
| `component6/working_log.md` | Component 6 development log |
| `component3/COMPONENT3_REPORT.md` | Component 3 detailed report |
| `data_collection/SAMPLING_REPORT.md` | Data collection and sampling report |

## Important Notes

1. **Two Component 2 trees:** `component2_entity_relation_extraction/` is the original SciBERT-only pipeline. `com2_using_3models/` is the multi-model evolution (SciBERT + RoBERTa + PubMedBERT). Both are preserved as separate trees — check both when modifying Component 2 code.

2. **Absolute paths were fixed:** Scripts in `component5/` and `com2_using_3models/scripts/eval_scierc_relation_f1.py` originally contained hard-coded `/Users/anjan/Desktop/capstone_sep_15` paths. These have been converted to relative paths derived from `__file__`. If you add new scripts, use the `Path(__file__).resolve().parents[N]` pattern.

3. **Large model checkpoints are NOT in this repo:** The fine-tuned NER/relation model weights (~2.5 GB total across both Component 2 trees) are `gitignore`d. They must be re-downloaded/fine-tuned on clone — run the `--train` steps under Component 2 above, or see the Component 2 report for details.

4. **Regenerable outputs are NOT in this repo:** Embeddings (.npy), graph slices (.gpickle), and the full sweep of intermediate gap/rerank files are `gitignore`d. Only the final research-result artifacts (ablation reports, top-gap summaries, validation results) are tracked.

5. **Dashboard exports are NOT in this repo:** The CSV files in `dashboard/exports/` are generated by the export scripts and are `gitignore`d. All of them come from real pipeline outputs: `export_real_entities_edges.py` (C2), `export_real_embeddings.py` (C5, cutoff-local) and `export_real_citations.py` (C6, per-cutoff velocity). The Top Gaps tab reads the ranked JSON directly from `component5/output/gaps/` and `component6/output/reranked/`. `make_demo_embeddings.py` is legacy (random `np.random.randn` vectors) and is not used by any tab — see `dashboard/BUILD.md`.

6. **Semantic Scholar API:** Components 1 and 6 can call the S2 API. A key is now configured; `01_fetch_citations.py` resolves citation counts in batches (`ACL:<paper_id>` for NLP, `DOI:<doi>` for COVID) with bounded 429 retry. Caches and per-domain coverage sidecars live in `component6/output/citations/`. **Report coverage with every velocity result** — unresolved papers contribute zero, so partial coverage can skew per-year counts. If the key is absent or the API unreachable, `FALLBACK.txt` flags are written and velocity falls back to mention counts (publication volume, not citation impact). The batch endpoint is far more reliable than `/paper/search` on this key; `--title-fallback` is only for when search is usable.

7. **Dashboard data flow:** The dashboard reads real pipeline data through three export scripts (`export_real_entities_edges.py`, `export_real_embeddings.py`, `export_real_citations.py`). These convert C2 JSON, C5 .npy, and C6 velocity JSON into the CSV format `data_loader.py` expects. Run them after re-running any pipeline component to refresh the dashboard.

8. **Components 5 and 6 regenerated (2026-11-27):** C5 now consumes C1 cutoff-local views and reports **strict** hits as primary; its old lenient-only ablation numbers are superseded. C6 was migrated the same day: it reads cutoff-local C5 gaps from `component5/output/gaps/` with cutoff-local canonical IDs, uses rolling `W(c)=[c-2,c]` K=3 velocity, and evaluates with **strict hits as primary**, Wilson 95% CIs and ≥10 seeds; headline α=0. A second pass populated the S2 citation caches via batch external-id lookup, so velocity is **citation-weighted** (NLP 64.5% coverage, COVID 78.0% — both must be quoted with any velocity result; NLP 2018–2019 are unresolved). Corrected velocity does not beat fused-only α=0 overall (24/450 vs 33/450 strict hits pooled; no significant McNemar differences), so the velocity re-ranker is **not shown to help**. Current results: `component6/output/ablation_velocity_{NLP,COVID}.md`; the leaky 2022–2024 path is retained in `reranked_legacy/` for before/after comparison.

## Future Improvements

- Add a top-level `data/processed/` directory for large generated artifacts (currently scattered across component outputs)
- Consolidate the two Component 2 trees into a single parameterized pipeline
- Add unit tests for core data-loading and validation functions
- Add a `pyproject.toml` with proper package structure
- Containerize the pipeline (Docker) for reproducible runs
- Extend the corpus past 2024 once those years have accumulated enough papers
- Add the trajectory term to the gap score for the main ranking path
- Report and, if possible, improve S2 citation coverage (old-style ACL Anthology ids are not resolvable through S2's `ACL:` external-id path; a title-search fill is needed to close that gap)
- Build entity vectors from paper text with SPECTER2 for richer semantic signals
- Conduct expert review of top-ranked gaps

## License

MIT License — see `LICENSE` file.
