# Progress log — Component 3 revision

## 2026-11-27 — audit session
- Created isolated plan `.planning/2026-11-27-component3/` (task_plan, findings, progress). Other plans in `.planning/` left untouched.
- Read `component3/README.md`, `component3/COMPONENT3_REPORT.md`, `component3/component3_retrospective_validation.py` (all 570 lines), all 6 output JSONs and the NLP-2021 Markdown report.
- Read project docs: `README.md`, `CONVENTIONS.md`, `REVIEWER_CHANGES_CODEWISE.md`, `CHANGES_MADE_COMPONENT2.md`, `CHANGES_MADE_C1_CUTOFF_VIEWS.md`, `CHANGES_MADE_DATA_COLLECTION.md`, `data_collection/SAMPLING_REVISION_NOTE.md`, `PROJECT_REPORT_SECTIONS.md` (targeted), `.planning/*` plans/findings, C2 reports' "What Component 3 should consume" sections, C5/C6 README methodology sections.
- Verified on disk: active C2 corpus 2,800/1,200 papers; cutoff views exist for all 6 cutoffs and SHA-match active C2 outputs; dashboard embedding CSVs are 2 months older than the C2 outputs; `evaluation/` and `component5/baselines.py` do not exist yet.
- No files outside `.planning/2026-11-27-component3/` were modified. No pipeline code changed. No validation runs executed.
- Next action: phase 1 (shared eval module) — pending user go-ahead.

## 2026-11-27 — implementation (all 5 phases complete)
- Phase 1: created `evaluation/__init__.py`, `validation_common.py` (strict/strict-rel/lenient hits, Wilson CI, McNemar, bootstrap CI, annotated examples) and `test_validation_common.py`. 7 unittest tests pass with `/opt/anaconda3/bin/python3`.
- Phase 2: rewrote `component3/component3_retrospective_validation.py` — cutoff-local train/test loader, six reviewer cutoffs, strict primary + two secondary hit rates with CIs, crosswalk labels, explicit `--source`/`--scoring`, stale-embedding mtime guard, diversity cap in embedding mode, legacy whole-corpus comparison. `py_compile` passes; stale-embedding guard refuses with dated RuntimeError; legacy mode smoke-tested.
- Phase 3: regenerated 6 runs into `component3/output/`, verified n=75 / leak-free manifests / CI bounds / hit flags / paper counts, then removed superseded 2019 and lowercase-nlp-2021 outputs; caught and removed stale NLP-2020 and re-ran NLP-2021 after a case-insensitive deletion. Final dir = 12 files, all new schema.
- Phase 4: rewrote `component3/README.md` and `COMPONENT3_REPORT.md` from the JSONs; fixed the invalid domain strings in root `README.md` and the Tab 4 description in `dashboard/BUILD.md`. Docs numbers verified row-by-row against all six JSONs.
- Phase 5: dashboard Tab 4 real-data button now selects a reviewer cutoff, calls C3 with `top_k=75` and `scoring="cooccurrence"`, and displays strict rate + Wilson CI + secondary metrics with crosswalk labels. Verified headlessly with Streamlit `AppTest`: 0 exceptions, button click produced "93.3% (70/75), 95% CI [85.3%, 97.1%]". Test artifact removed afterward.
- Final checks: `py_compile` on 4 modules OK; 7 unit tests OK; 6/6 docs-vs-JSON rows match. No C2/C5/C6 script or paper files changed.
