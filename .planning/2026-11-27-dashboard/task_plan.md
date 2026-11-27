# Component 7 (Dashboard) — real-data alignment with revised pipeline

**Goal:** make `dashboard/` a truthful viewer of the current (2,800/1,200 corpus, cutoff-local, strict-hit, citation-weighted S2) pipeline instead of a mix of pre-revision CSVs and newly wired loaders.

**Scope:** `dashboard/` code, `exports/` CSVs, `BUILD.md`, `Readme.md`, `run.command`, plus the Component 3 consumer of dashboard embeddings. No changes to Components 1–6 otherwise.

## Phase 0 — Baseline & evidence (COMPLETE)
- [x] Read all 47 `.md` files; extract dashboard/component-7 requirements
- [x] Read `app.py`, `data_loader.py`, `gap_engine.py`, `config.py`, all 3 export scripts, `requirements.txt`, `run.command`
- [x] Inspect git state of the dashboard repo (separate repo, all core files modified)
- [x] Verify real gap loaders, C6 velocity metadata, ID overlap on disk

## Phase 1 — Fix the data bridge (COMPLETE)
- [x] Re-exported `entities_*.csv` / `edges_*.csv` from the current C2 JSON: 24,195/8,688 entities, 49,563/14,295 edges, 0 unresolved.
- [x] Rewrote `export_real_embeddings.py` for C5 cutoff-local artifacts; 30 per-cutoff CSVs written, max round-trip diff 1.19e-07; 26 superseded whole-corpus CSVs pruned after verification.
- [x] Citation CSVs already regenerated from per-cutoff C6 velocity; re-verified ID match (20,864/20,864 NLP).

## Phase 2 — Fix code and honesty (COMPLETE)
- [x] Guarded Tab 3 rendering (`_render` initialized; `merged is None` handled).
- [x] Rewrote the export script and docs to state that citation CSVs are a display proxy from net C6 velocity, not raw paper counts.
- [x] Relabelled Tab 2 "Cutoff year"; corrected the velocity caption and `min_vel` help.
- [x] Removed dead `citation_path_for()`; `load_domain` no longer reads unused data.
- [x] Replaced synthetic demo embeddings with C5 cutoff-local vectors; added cutoff selector and a demo α selector (α=0 yields no Δsim gaps), exact C1-view labels.
- [x] Fixed `load_papers` to use the authoritative sampled corpus (2,800/1,200 instead of the 25,834-paper pool).
- [x] Updated Component 3's opt-in embedding mode to the new per-cutoff filenames/loader.

## Phase 3 — Documentation (COMPLETE)
- [x] Rewrote `BUILD.md`; wrote the empty `Readme.md`; fixed root `README.md` §5 and the C7 commands.
- [x] Updated stale "dashboard exports" flags in `PROJECT_REPORT_SECTIONS.md` and component 3/4/5 READMEs/reports.

## Phase 4 — Verify (COMPLETE)
- [x] `py_compile` on all dashboard modules: OK.
- [x] Loader/count/ID assertions for both domains and all six cutoffs.
- [x] C3 `validate_with_real_data` (cooccurrence + embedding) runs with the current schema.
- [x] Headless Streamlit server HTTP 200; AppTest executed all four tabs for both domains with 0 exceptions; demo button clicked successfully (15/15 NLP, 12/15 COVID at top-15).

## Not done (user decision required)
- [ ] Commit: the dashboard is a separate git repo; all changes remain uncommitted. Do NOT push without asking.

## Out of scope
- Changing Components 1–6 beyond the Component 3 embedding consumer.
- Porting the dashboard trajectory Δ term into the evaluated C5 pipeline (reviewer C4 says not to).
