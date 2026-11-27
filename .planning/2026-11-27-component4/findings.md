# Findings — Component 4 audit (2026-11-27)

## Files in `component4/`
`README.md` (440 lines), `build_graph.py` (627 lines), `graph_summary.json` (977 B), `graph_viewer.html` (10 KB), `__pycache__/`.

## Evidence: the component contradicts itself
| Source | Claim |
|---|---|
| `component4/README.md:1-6,137-158` | Neo4j property graph, `neo4j` 5.28.5.0 driver, composite `(canonical_id, domain)` constraint, Cypher UNWIND loading |
| root `README.md:64,168-174`; `PROJECT_REPORT_SECTIONS.md:152,212` | "Build directed NetworkX KG per year + interactive HTML viewer" |
| `build_graph.py:194-224,399-408` | Neo4j loader with `--host/--port/--password`, `--dry-run` |
| `graph_viewer.html:50,54-56,144-145` | `fetch('http://localhost:7474/db/neo4j/tx/commit')`, credentials `neo4j`/`neo4j` |
- No script generates `graph_viewer.html`; it is hand-written for Neo4j.
- `neo4j status` → "Neo4j is not running"; HTTP 7474 returns 000. CLI exists at `/opt/homebrew/bin/neo4j`, so the README's "server not yet installed" is also stale.
- No live load ever happened: the pre-existing `graph_summary.json` was `mode: dry_run`, dated 2026-09-16.

## Evidence: hardcoded counts are stale by ~2×
`build_graph.py:56-59` expects NLP 12,867 nodes / 22,690 edges and COVID 5,500 / 8,081 — the old 1,400/840 corpus.
Active C2 outputs measured on disk:

| Domain | Entity records | Canonical IDs | Relations |
|---|---:|---:|---:|
| NLP | 59,862 | 24,195 | 49,563 |
| COVID | 18,602 | 8,688 | 14,295 |

`build_graph.py --dry-run` (run 2026-11-27) printed MISMATCH for all four counts and "Expected graph: 32,883 nodes, 63,858 edges". That run overwrote `graph_summary.json` with `mode: dry_run`, `counts_match_expected: false` — it must be regenerated.

## Evidence: cutoff-local views are the correct input
Six `preprocessing/output/{DOMAIN}_{cutoff}_train/` views exist (τ=85). All four `leak_checks` are true in every manifest; each manifest's three source SHA-256s match the active C2 files exactly (verified by rehashing the active files).

| View | train entities | train relations | train canonical IDs | crosswalk | unresolved endpoints |
|---|---:|---:|---:|---:|---:|
| NLP 2021 | 32,528 | 26,893 | 14,254 | 14,254 | 0 |
| NLP 2022 | 41,248 | 33,953 | 17,556 | 17,556 | 0 |
| NLP 2023 | 50,321 | 41,508 | 20,864 | 20,864 | 0 |
| COVID 2020 | 5,371 | 3,730 | 3,257 | 3,257 | 0 |
| COVID 2021 | 8,312 | 5,729 | 4,515 | 4,515 | 0 |
| COVID 2022 | 11,656 | 8,473 | 5,837 | 5,837 | 0 |

Schemas (train views):
- entities: `entity_id, canonical_id, surface_form, normalized_form, type, char_start, char_end, confidence, paper_id, year, domain`
- relations: `relation_id, source_entity_id, target_entity_id, relation_type, scierc_relation_type, confidence, paper_id, year, domain` (endpoints are per-mention entity_ids, so they need remapping via the train entities file)
- crosswalk: `{canonical_id: {surface_form, type, n_train_mentions, n_train_surface_forms}}`

Self-loops exist (118/152/174 NLP, 16/27/41 COVID) and are genuine typed relations — retain them. Edgeless canonical IDs exist (2,226–3,285 NLP; 972–1,602 COVID) — retain as nodes, since C5's exclusion of them is a separate choice.

## Downstream couplings found
- `component5/01_build_slices.py:53` still has `EXPECTED_CANONICAL = {"NLP": 12867, "COVID": 5500}` (warning only, continues on disk data); its README §"Counts reconciliation" quotes the old `graph_summary.json`.
- `component5/README.md:144-153`, `working_log.md:14,24`, root `README.md:61`, `PROJECT_REPORT_SECTIONS.md:25-35,264-276` all quote old counts.
- `dashboard/BUILD.md` and `dashboard/exports/*.csv` are from 2026-09-26 (old 1,400/840 corpus).
- C3 (2026-11-27) already migrated to the cutoff views — C4 should match it.

## Constraint from prior sessions
- macOS filesystem is case-insensitive: never delete a case-variant of a freshly generated output without rechecking the directory (C3 task plan, error #4).
- Outputs must be verified before superseded ones are deleted (`CONVENTIONS.md`).
