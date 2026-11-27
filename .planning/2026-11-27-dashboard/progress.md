# Progress — Component 7 dashboard

## 2026-11-27 — analysis session
- Loaded `planning-with-files` skill; checked existing `.planning/` plans (component 3/4/5/6, C1 cutoff views, data collection) and left them untouched.
- Read all 47 markdown files under `/Users/anjan/Desktop/sdp` and extracted every dashboard/component-7 requirement (see `findings.md`).
- Read all dashboard source files and the exact uncommitted diff against `8fc7be7`.
- Verified runtime facts with `/opt/anaconda3/bin/python3`: gap loaders, C6 metadata, ID overlap, C2 JSON counts, C3 signature, on-disk embedding filenames.
- No project code was modified in this session. Created only this isolated plan directory.
- User decision: rewrite the embedding exporter for cutoff-local C5 files so every tab is corpus-current.

## 2026-11-27 — implementation session
- `export_real_entities_edges.py --force`: 24,195/8,688 entities and 49,563/14,295 edges, 0 unresolved.
- Rewrote `export_real_embeddings.py` (per-cutoff inputs/outputs, round-trip verification, `--prune-legacy`); 30 CSVs written, max diff 1.19e-07; 26 old CSVs pruned.
- Added `VALIDATION_CUTOFFS` and `C1_VIEWS_DIR` to `config.py`.
- `data_loader.py`: per-cutoff `load_entity_embeddings(domain, cutoff)`, new `load_cutoff_entities()`, authoritative sampled-corpus `load_papers()`, `anthology_id` fallback, removed dead `citation_path_for()`.
- `app.py`: no synthetic embeddings; per-cutoff demo loader/labels/α; Tab 3 render guard; cutoff-year and proxy-caption honesty; corrected help text.
- Component 3 embedding mode updated to per-cutoff CSV names (was broken by the format change).
- Docs: dashboard `BUILD.md` rewritten, `Readme.md` filled, root `README.md` and component 3/4/5 stale flags corrected.
- Verification: py_compile OK; AppTest 0 exceptions for both domains and all four tabs; demo button 15/15 NLP and 12/15 COVID; live headless server HTTP 200; C3 cooccurrence and embedding modes both `status=ok`.
- Errors encountered: (1) `write_file` refused a partial-read overwrite of `export_real_embeddings.py` — fixed by reading the remaining lines first; (2) `AppTest` revealed 25,834 papers from the raw pool — fixed by loading the sampled corpus; (3) demo α=0 produced 0 candidates (time-independent semantic vectors) — fixed with a demo-specific α defaulting to 0.5 plus an explanatory warning.
- Git: changes remain uncommitted in the dashboard repo (separate repository); nothing pushed.
