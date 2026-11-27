# Task Plan: Component 4 (`component4/`) rewrite — NetworkX, cutoff-local graphs

**Project:** `/Users/anjan/Desktop/sdp`
**Scope:** `component4/` only. Related downstream edits are listed as follow-ups, not done here.
**Reference:** `REVIEWER_CHANGES_CODEWISE.md` §C1; `CONVENTIONS.md`; `CHANGES_MADE_C1_CUTOFF_VIEWS.md`; `CHANGES_MADE_COMPONENT2.md`; `.planning/2026-11-27-component3/{task_plan,findings}.md`.
**Status:** IN PROGRESS (2026-11-27).

**Naming note:** reviewer work-package "C4" is the trajectory-score ablation in `component5/`; this plan is for the directory `component4/`.

## Decisions (confirmed by user 2026-11-27)
1. **NetworkX, not Neo4j.** Matches the IEEE Access manuscript (§III, component table) and the root README; C5 already runs Node2Vec on NetworkX DiGraphs. Neo4j installed but not running; the old viewer fetched `localhost:7474` with hardcoded credentials.
2. **Build from the six cutoff-local `*_train/` views** under `preprocessing/output/`, not from whole-corpus C2 outputs. Reviewer C1 requires no post-cutoff canonical ID or surface form in a cutoff's graph; C3 already follows this path.
3. Output lifecycle: verify new artifacts, then delete superseded ones — no side-by-side `output_v2/` copy (`CONVENTIONS.md`, standing rule 25 Nov 2026).

## Phases
- [x] **Phase 1 — planning record** (this file + `findings.md` + `progress.md`).
- [ ] **Phase 2 — rewrite `build_graph.py`**: one generic builder over (domain, cutoff); assert manifest leak flags, SHA-256 provenance, year bounds, endpoint resolution, crosswalk completeness; build cumulative `MultiDiGraph`; export gpickle + compact viewer data + new `graph_summary.json`.
- [ ] **Phase 3 — rewrite `graph_viewer.html`**: local JSON/JS data, domain/cutoff/year/relation-type filters, no Neo4j endpoint or credentials.
- [ ] **Phase 4 — docs**: rewrite `component4/README.md`, add `component4/working_log.md`, update root `README.md` and `PROJECT_REPORT_SECTIONS.md` §12.3 after real numbers exist.
- [ ] **Phase 5 — verify + clean up**: `py_compile`, end-to-end run, manifest/count/schema checks, graph pair spot-check, viewer smoke check, delete superseded outputs.

## Explicitly out of scope (follow-ups to list after C4 is verified)
- `component5/01_build_slices.py:53` `EXPECTED_CANONICAL = {NLP: 12867, COVID: 5500}` and the missing `--canonical-source` flags in C5 steps 01–04 (reviewer C1 consumer side).
- `component6/02_entity_velocity.py` rolling cutoff-local velocity window (reviewer C2).
- `dashboard/export_real_*.py` CSVs — dated 2026-09-26, still the 1,400/840 corpus.
- Paper tables / `equations_mapping.md` numbers.

## Acceptance criteria
- 6 graphs built, one per (domain, reviewer cutoff), from train views only; 0 future-year records; 0 unresolved relation endpoints; 0 cross-domain edges.
- Node counts equal each view's `train_canonical_entities` (14,254 / 17,556 / 20,864 NLP; 3,257 / 4,515 / 5,837 COVID).
- Edge counts equal each view's `train_relations` (26,893 / 33,953 / 41,508 NLP; 3,730 / 5,729 / 8,473 COVID).
- `graph_summary.json` reports `cutoff_local: true`, source SHA-256s, per-cutoff counts; no Neo4j fields.
- Viewer loads local data with no network service and no credentials.
- Docs numbers == JSON numbers; no stale C4 artifacts remain.
