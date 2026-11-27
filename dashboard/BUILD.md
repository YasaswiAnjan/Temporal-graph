# Component 7 — Dashboard

**Status:** current with the 2026-11-27 pipeline revision · **Last verified:** 2026-11-27

The dashboard is a **frozen-snapshot viewer**: it makes no live API calls. It reads
CSV exports generated from Components 2, 5 and 6 plus the ranked JSON files written
by Components 5 and 6. All data on disk is from the active 2,800 NLP / 1,200 COVID
corpus and the cutoff-local, strict-hit, citation-weighted pipeline.

> Earlier versions of this document described the pre-revision 1,400/840 corpus,
> whole-corpus embeddings and mention-velocity fallback citations. Those numbers
> are superseded. See `REVIEWER_CHANGES_CODEWISE.md` and `component5/6/README.md`.

---

## What is on disk in `exports/`

36 CSVs, all regenerated from current pipeline outputs:

| File | Rows | Source |
|------|------|--------|
| `entities_nlp.csv` | 24,195 | `component2_entity_relation_extraction/output/NLP_entities.json` (59,862 mentions) |
| `entities_covid-19.csv` | 8,688 | `component2_entity_relation_extraction/output/COVID_entities.json` (18,602 mentions) |
| `edges_nlp.csv` | 49,563 | `component2_entity_relation_extraction/output/NLP_relations.json` |
| `edges_covid-19.csv` | 14,295 | `component2_entity_relation_extraction/output/COVID_relations.json` |
| `citations_nlp.csv` | 41,728 (20,864 entities) | `component6/output/entity_velocity_NLP_cutoff2023.json` |
| `citations_covid-19.csv` | 11,674 (5,837 entities) | `component6/output/entity_velocity_COVID_cutoff2022.json` |
| `node2vec_{nlp,covid-19}_cutoff{c}_{y}.csv` | 24 files | C5 cutoff-local structural `.npy` + `id_map.json` |
| `specter2_{nlp,covid-19}_cutoff{c}.csv` | 6 files | C5 cutoff-local semantic `.npy` + `id_map.json` |

Cutoffs: NLP 2021/2022/2023, COVID 2020/2021/2022. For each cutoff the structural
files cover every year from the domain's first year through the cutoff. Semantic
vectors are time-independent, so one file per cutoff is replicated across that
cutoff's structural years by `data_loader.load_entity_embeddings()`.

The old whole-corpus files (`node2vec_{domain}_{year}.csv`, `specter2_{domain}_{year}.csv`,
26 files) were verified against the new exports and then deleted with
`export_real_embeddings.py --prune-legacy`.

---

## Export scripts

| Script | Reads | Writes |
|--------|-------|--------|
| `export_real_entities_edges.py` | C2 entities/relations JSON | `entities_*.csv`, `edges_*.csv` |
| `export_real_embeddings.py` | C5 cutoff-local `.npy` + `id_map.json` | `node2vec_*_cutoff*.csv`, `specter2_*_cutoff*.csv` |
| `export_real_citations.py` | C6 per-cutoff `entity_velocity_*.json` | `citations_*.csv` |

All three accept `--domain NLP|COVID`; the embeddings and citations exporters also
accept `--force`. `export_real_embeddings.py --prune-legacy` removes superseded
whole-corpus CSVs, but only after every new file passes its round-trip check.
Re-run an exporter after re-running its upstream component.

`make_demo_embeddings.py` is retained for historical reference only. It generates
random `np.random.randn` vectors and is **not** used by any tab.

---

## Code

- `config.py` — paths and constants. `velocity_window(cutoff, k=3)` implements the
  reviewer C2 rolling window `W(c) = [c-k+1, c]`; `REAL_ALPHAS` is the pipeline set
  with α=0 as headline; `ALPHA_CHOICES` is retained for legacy/demo callers.
- `data_loader.py` — corpus CSVs, real C5/C6 gap JSONs, per-cutoff C5 embeddings,
  per-cutoff C6 velocity and C1 cutoff-view labels.
- `gap_engine.py` — graph snapshots and the demo ablation scorer
  (`fused_sim`, `rank_gaps`, `retrospective_validate`). Its gap score includes the
  trajectory Δ term; per reviewer C4 that term is **not** part of the evaluated
  C5 pipeline and must not be reported as such.
- `app.py` — four Streamlit tabs, described below.

### The four tabs

1. **Corpus Overview** — paper counts, entity/relation growth from the current
   entities/edges CSVs.
2. **Top Gaps** — reads the authoritative ranked JSON from
   `component5/output/gaps/` (FAISS fused ranking) or `component6/output/reranked/`
   (clamped, diversity-capped velocity re-ranking). Selector is a **cutoff year**,
   not a snapshot year. The velocity caption reports which C6 signal was used.
3. **Graph Timeline** — PyVis view of the current whole-corpus entities/edges CSVs,
   with year range, focus concept and a node cap for responsiveness.
4. **Validation** — two modes:
   - C5 cutoff-local embeddings + post-cutoff abstract co-mention (dashboard
     ablation, not the paper's headline ranking);
   - Component 3's `validate_with_real_data()` on C1 cutoff-local train/test views,
     strict canonical-ID co-extraction as primary, Wilson 95% CI, plus strict-rel
     and lenient as secondary. This is the co-occurrence baseline.

---

## Verification record (2026-11-27)

- Corpus overview: **2,800** NLP / **1,200** COVID papers from the authoritative
  `*_corpus_sampled.json` files (the loader previously reported the 25,834-paper
  harvesting pool).
- Entities/edges: 24,195 / 8,688 entities and 49,563 / 14,295 edges, matching the
  current C2 JSON on disk; 0 unresolved relation endpoints.
- C5 gap loaders: NLP 2023 α=0.5 → 500 rows; C6 → 355 rows with `priority`,
  `fusion_mode='score'`, `citation_path='Semantic Scholar API (citation-weighted)'`,
  `vel_window=[2021, 2023]`. COVID 2022 → 500 / 333 rows.
- C5 gap IDs present in the refreshed entities CSV: NLP 2023 567/601; cutoff-local
  IDs by design exclude some whole-corpus IDs.
- C1 cutoff views cover 100% of the C5 per-cutoff `id_map` keys (verified for NLP
  2021/2023 and COVID 2020), so demo-mode labels are exact.
- Embeddings: 30 CSVs written, max CSV round-trip diff 1.19e-07 vs source `.npy`.
- Citation CSV IDs match C6 velocity IDs 20,864/20,864 (NLP).
- `component3_retrospective_validation.validate_with_real_data` signature matches
  the arguments passed by `app.py` (`scoring`, `source`, `out_dir`, `top_k`);
  embedding mode (`--scoring embedding`) also runs against the per-cutoff CSVs.
- `streamlit.testing.v1.AppTest` executed all four tabs for both domains with
  **0 exceptions**; clicking "Run demo validation" produced 15/15 (NLP) and
  12/15 (COVID) hits at top-15. A live headless server returned HTTP 200 on
  `/_stcore/health` with no errors in its log.

---

## Known limitations

1. **Citation CSV is a display proxy.** C6 stores only the net per-year velocity,
   so the exporter emits a start-year and end-year value consistent with the
   window; those numbers are not raw per-paper citation counts. The C6 metadata
   declares the signal citation-weighted from S2. Coverage must be quoted with
   any velocity result: NLP 1,806/2,800 papers (64.5%), COVID 931/1,194 (78.0%).
2. **Demo scoring is O(n²) and needs α > 0.** `rank_gaps` samples entities
   (`sample_n=400` in the UI). The semantic channel is time-independent, so at
   α=0 its Δsim is always zero and the scorer produces no gaps; the demo tab
   therefore defaults its own ablation α to 0.5. This is a dashboard ablation,
   not the paper's headline α=0 strict evaluation.
3. **Validation tabs use real data but different graphs.** The demo mode pairs
   C5 cutoff-local embeddings with graph edges from the whole-corpus CSV
   (about 94–95% of cutoff-local IDs are present there); Component 3 mode is the
   strict holdout baseline.
4. **No live API calls.** Everything is precomputed; re-run the pipeline and the
   exporters to refresh.

---

## Running

```bash
cd /Users/anjan/Desktop/sdp/dashboard

/opt/anaconda3/bin/python3 export_real_entities_edges.py --force
/opt/anaconda3/bin/python3 export_real_embeddings.py --force --prune-legacy
/opt/anaconda3/bin/python3 export_real_citations.py --force

# Open http://localhost:8501
./run.command
# or: /opt/anaconda3/bin/python3 -m streamlit run app.py --server.port=8501
```

`requirements.txt` lists the dashboard dependencies. Use the Anaconda Python;
Homebrew Python 3.14 has no project dependencies installed.
