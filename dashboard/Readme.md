# Dashboard (Component 7)

Interactive Streamlit explorer for the Temporal Knowledge Graph gap-detection
pipeline. It reads frozen pipeline outputs — no live API calls.

**Full details, export instructions and verification record:** [`BUILD.md`](BUILD.md).

## Quick start

```bash
cd /Users/anjan/Desktop/sdp/dashboard
./run.command          # opens http://localhost:8501
```

If the exports are missing or the upstream components were re-run:

```bash
/opt/anaconda3/bin/python3 export_real_entities_edges.py --force
/opt/anaconda3/bin/python3 export_real_embeddings.py --force --prune-legacy
/opt/anaconda3/bin/python3 export_real_citations.py --force
```

Use `/opt/anaconda3/bin/python3` — the Homebrew Python has no dependencies.

## Tabs

| Tab | Data source |
|-----|-------------|
| Corpus Overview | `exports/entities_*.csv`, `exports/edges_*.csv` (current C2) |
| Top Gaps | `component5/output/gaps/` and `component6/output/reranked/` JSON |
| Graph Timeline | current entities/edges CSVs, rendered with PyVis |
| Validation | C5 cutoff-local embeddings (dashboard ablation) or Component 3 strict-hit baseline |

`config.py` holds paths and constants; `data_loader.py` reads the exports and
pipeline JSON; `gap_engine.py` implements the demo scorer; `app.py` is the UI.

`make_demo_embeddings.py` is legacy (random vectors) and is not used by the app.
