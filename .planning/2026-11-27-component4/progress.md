# Progress — Component 4 rewrite

**Started:** 2026-11-27
**Scope:** `component4/`

| Phase | Status | Evidence |
|---|---|---|
| 1 — planning record | complete | `.planning/2026-11-27-component4/{task_plan,findings,progress}.md` written |
| 2 — rewrite `build_graph.py` | complete | 6 graphs built; `py_compile` clean; full run exit 0, PASS |
| 3 — rewrite `graph_viewer.html` | complete | local JS payloads; headless Node smoke test passed |
| 4 — docs | complete | new component4 README + working_log; root README, PROJECT_REPORT_SECTIONS §12.3 and C5 reconciliation note updated |
| 5 — verify + clean up | complete | pickle/summary counts match; viewer payload counts match; no stale outputs remain |

## Log
- 2026-11-27: read component4 files and all relevant markdown docs. Confirmed Neo4j/NetworkX contradiction, stale counts, dead viewer endpoint.
- 2026-11-27: verified all six cutoff manifests: leak checks true, source SHA-256s equal active C2 SHA-256s, 0 unresolved relation endpoints, crosswalk size equals train canonical count.
- 2026-11-27: ran `build_graph.py --dry-run` to confirm the count mismatch. This overwrote `graph_summary.json` with a dry-run summary; it is not a valid final output.
- 2026-11-27: user confirmed both Phase 0 decisions — NetworkX + static local viewer, and cutoff-local train views as the only graph input.
- 2026-11-27: `build_graph.py` rewritten and run; 6 MultiDiGraphs, 66,283 nodes / 120,286 edges, all assertions pass. Viewer rewritten and headlessly smoke-tested. Docs updated. Final pickle/summary/viewer-payload counts all match.

## Decisions / notes
- Graphs will be `networkx.MultiDiGraph` (parallel typed relations between the same pair are real; 1,830–2,838 unique pairs are lost if collapsed to DiGraph). Document this versus C5's simple DiGraph slices.
- Viewer data will be written as local JS/JSON, loaded via `<script>` rather than `fetch()` so opening `graph_viewer.html` from `file://` works (fetch on file:// is blocked by browsers).
- No Neo4j fields in any new output.
