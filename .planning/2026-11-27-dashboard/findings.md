# Findings — Component 7 / dashboard (all verified on disk 2026-11-27)

## Requirement sources
- `README.md`: C7 = Streamlit explorer, reads real C2/5/6 data via 3 export scripts; note 5 says Graph Timeline uses synthetic data (stale), note 7 says re-run exports after pipeline changes.
- `PROJECT_REPORT_SECTIONS.md`: revision note line 13 — "Dashboard exports remain on the old inputs"; §12.8 repeats that citation CSVs were exported from pre-migration C6.
- `REVIEWER_CHANGES_CODEWISE.md`: C2 (replace scalar VEL_WINDOW with `velocity_window(cutoff,k=3)`), C4 (do not port Δ term into evaluated pipeline), C9 (align alpha sets, headline α=0), §13 future item 7 (wire real validation into dashboard).
- `component3/README.md`, `component4/README.md`, `component5/README.md`, `component6/README.md`: all explicitly flag dashboard CSVs as dated 2026-09-26 / 1,400/840 corpus.
- `CONVENTIONS.md`: when regenerating outputs, verify new then delete old, do not keep both.

## Already changed, but UNCOMMITTED in the dashboard git repo
`git status`: M BUILD.md, app.py, config.py, data_loader.py, export_real_citations.py, requirements.txt, 2 citation CSVs; ?? run.command, __pycache__/. Only one commit exists (`8fc7be7 Add project files`); remote `Arshiask07/temporal-gap-detection.git`.
- `config.py`: `velocity_window(cutoff,k=3)` added, `REAL_ALPHAS`, `C6_LATEST_CUTOFF={NLP:2023, COVID:2022}`, real C5/C6 output paths.
- `app.py`: sidebar default α=0.0 (headline), real C5/C6 gap ranking tab, C3 real validation with cutoff selector + strict/CI display.
- `data_loader.py`: `load_real_gaps`, `available_gap_years`, cutoff-aware `load_entity_velocity`, `citation_path_for`.
- `export_real_citations.py`: rewritten to export a **proxy** from per-cutoff C6 velocity (2 rows per entity: window start and end), refuses legacy files.
- `requirements.txt`: removed unused `neo4j`.

## Verified working
- `component5/output/gaps` has 102 JSONs (gaps/meta/traj for 6 cutoffs × 5 alphas); `component6/output/reranked` has 60.
- `available_gap_years`: NLP [2021,2022,2023], COVID [2020,2021,2022].
- `load_real_gaps` NLP 2023 α=0.5: C5 500 rows / 9 cols; C6 355 rows / 17 cols with `priority`, `fusion_mode='score'`, `citation_path='Semantic Scholar API (citation-weighted)'`, `vel_window=[2021,2023]`.
- `entity_velocity_NLP_cutoff2023.json`: metadata `citation_path` = Semantic Scholar API (citation-weighted), 20,864 velocities, `legacy=False`.
- Citation CSV IDs match C6 velocity IDs 100% (20,864/20,864 NLP). Rows: NLP 41,728, COVID 11,674.
- `component3_retrospective_validation` imports; `CUTOFFS` NLP (2021,2022,2023) / COVID (2020,2021,2022); signature accepts `scoring`, `source`, `out_dir`, matching `app.py`.

## Verified broken / stale
1. **Entities/edges CSVs are pre-revision.** `entities_nlp.csv` 12,867 rows, `edges_nlp.csv` 22,690; current `NLP_entities.json` has 59,862 mentions / 24,195 canonical IDs, `NLP_relations.json` 49,563. Only 310/601 C5 gap IDs and 12,104/20,864 C6 velocity IDs appear in `entities_nlp.csv`.
2. **Embedding exporter cannot be re-run.** `export_real_embeddings.py` reads `component5/output/embeddings/structural/{DOMAIN}_{YEAR}.npy` and `semantic/{DOMAIN}_semantic_id_map.json`; on disk only cutoff-local `NLP_2023_struct_2021.npy`, `NLP_2023_sem.npy`, etc. CSVs on disk (node2vec 10,611 NLP ids for 2024, specter2 replicated) are stale. Tab 4 demo validation uses these.
3. **Tab 3 crash path.** `app.py` ~256–267: if `merged is None`, `len(merged.nodes)` → AttributeError; if empty ego graph, `_render` is unbound.
4. **Docs wrong.** `BUILD.md` status "Complete 2026-09-26", path `capstone_sep_15`, old counts, "citation data is mention-velocity fallback", `sample_n=400` performance notes, 32 CSVs — all superseded. `dashboard/Readme.md` is 0 bytes.
5. **UI honesty.** Caption uses `vel_path` from C6 metadata ("Semantic Scholar citation counts") while the CSV holds a reconstructed proxy from net velocity. `available_gap_years` checks only the α=0.5 file and labels cutoffs "Snapshot year". `citation_path_for()` is unused.
6. `pic2/` is a directory; `__pycache__/` untracked; `requirements.txt` no longer pins neo4j (fine).
