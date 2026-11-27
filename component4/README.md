# Component 4 — Cutoff-local Temporal Knowledge Graph Builder

**Status:** Implemented and verified (2026-11-27)
**Implementation:** `build_graph.py` — NetworkX 3.3 (`MultiDiGraph`), no external database
**Input:** C1 cutoff-local train views in `preprocessing/output/{DOMAIN}_{cutoff}_train/`
**Outputs:** six graph snapshots, viewer data, `graph_summary.json`, `graph_viewer.html`

---

## 1. Purpose

Build one cumulative, directed knowledge graph per **(domain, reviewer cutoff)** from papers that were available *at that cutoff*. The graphs are consumed by downstream gap detection (Component 5) and are explorable through a static HTML viewer.

The previous implementation in this directory used Neo4j and whole-corpus Component 2 outputs. It was replaced because:

1. The IEEE Access manuscript (§III and the component table) and the root `README.md` describe **NetworkX cumulative DiGraphs** — Neo4j was never discussed in the paper.
2. Whole-corpus canonical IDs and surface forms are derived from papers published *after* every cutoff. Reviewer item **C1** forbids this; C3 already consumes the cutoff-local views.
3. The corpus grew from 1,400/840 to 2,800/1,200 papers, and the old hardcoded counts (12,867/5,500 nodes, 22,690/8,081 edges) were stale by ~2×.
4. The old viewer fetched `http://localhost:7474` with hardcoded `neo4j`/`neo4j` credentials from a server that is not running.

See `.planning/2026-11-27-component4/findings.md` for the on-disk evidence behind each point.

---

## 2. Inputs and validation

For each of the six cutoffs — NLP {2021, 2022, 2023}, COVID {2020, 2021, 2022} — the builder reads the corresponding `preprocessing/output/{DOMAIN}_{cutoff}_train/` view:

| File | Content |
|---|---|
| `{DOMAIN}_entities.json` | per-mention records with `entity_id`, cutoff-local `canonical_id`, `type`, `surface_form`, `paper_id`, `year`, `domain` |
| `{DOMAIN}_relations.json` | typed relations with `source_entity_id`, `target_entity_id`, `relation_type`, `year`, `paper_id`, `confidence`, `scierc_relation_type` |
| `{DOMAIN}_canonical_crosswalk.json` | `{canonical_id: {surface_form, type, n_train_mentions, n_train_surface_forms}}`, train-only |
| `manifest.json` | counts, year ranges, source SHA-256s, four leak checks |

`build_graph.py` **aborts** on any of these failures:

- a `leak_checks` flag that is not `true`;
- a source SHA-256 that does not match the currently active Component 2 file;
- a manifest count that disagrees with the records actually read;
- any entity or relation with `year > cutoff`;
- any record whose `domain` disagrees with the view;
- a crosswalk whose canonical-ID set differs from the entities file;
- any relation endpoint that cannot be resolved to a train entity.

All six views pass every check (verified 2026-11-27).

---

## 3. Graph model

```python
G = nx.MultiDiGraph()

# Node — one per canonical_id in the train view
G.nodes[canonical_id] = {
    "canonical_id": canonical_id,
    "domain": "NLP" | "COVID",
    "surface_form": <train-only crosswalk label>,
    "type": <crosswalk type>,
    "first_seen": <min train year>,
    "last_seen": <max train year>,
    "paper_count": <distinct train paper_ids>,
    "mention_count": <train mention records>,
}

# Edge — one per typed relation record, keyed by relation_id
G.add_edge(src_canonical, tgt_canonical, key=relation_id, {
    "relation_id": ..., "relation_type": ..., "year": ...,
    "paper_id": ..., "domain": ..., "confidence": ...,
    "scierc_relation_type": ...,
})
```

Design decisions:

- **`MultiDiGraph`, not `DiGraph`.** Parallel typed relations between the same pair are real; a plain `DiGraph` would discard 1,830–2,838 of them per cutoff. Component 5's own slices remain simple `DiGraph`s — that is a separate, downstream choice.
- **Year is an edge property**, never a physical per-year graph. Cumulative views for year `t` are obtained by filtering on `year <= t`; the builder records leakage-free per-year counts in `graph_summary.json`.
- **Domains are stored as separate graphs**, so cross-domain edges are impossible by construction. Both node and edge records still carry a `domain` property.
- **Labels come from the train-only crosswalk**, never from the whole-corpus normalization map. This is the C1 fix.
- **Edgeless canonical IDs are kept as nodes** (they are part of the cutoff's concept space). Component 5 excludes them from embeddings; that is its own decision.
- **Self-loops are kept** — they are genuine typed relations in the extraction.

---

## 4. Verified results

Run: `/opt/anaconda3/bin/python3 component4/build_graph.py` (2.9–3.4 s, exit 0, `PASS`).

| Graph | Nodes | Edges | Train papers | Years | Edgeless | Self-loops |
|---|---:|---:|---:|---|---:|---:|
| NLP 2021 | 14,254 | 26,893 | 1,600 | 2018–2021 | 2,226 | 211 |
| NLP 2022 | 17,556 | 33,953 | 2,000 | 2018–2022 | 2,755 | 263 |
| NLP 2023 | 20,864 | 41,508 | 2,400 | 2018–2023 | 3,285 | 311 |
| COVID 2020 | 3,257 | 3,730 | 400 | 2019–2020 | 972 | 21 |
| COVID 2021 | 4,515 | 5,729 | 600 | 2019–2021 | 1,300 | 44 |
| COVID 2022 | 5,837 | 8,473 | 800 | 2019–2022 | 1,602 | 65 |
| **Total** | **66,283** | **120,286** | — | — | — | — |

Relation-type counts (largest cutoff of each domain):

| Domain / cutoff | USED_FOR | ENTITY_ASSOCIATED_WITH_ENTITY | METHOD_APPLIED_TO | METHOD_EVALUATED_BY |
|---|---:|---:|---:|---:|
| NLP 2023 | 17,946 | 15,097 | 3,992 | 4,473 |
| COVID 2022 | 2,391 | 4,971 | 775 | 336 |

Cumulative growth within a cutoff (nodes/edges with `year <= t`, from `graph_summary.json`):

| Year | NLP 2021 view | NLP 2023 view | COVID 2021 view | COVID 2022 view |
|---|---:|---:|---:|---:|
| 2018 | 3,508 / 6,329 | 3,507 / 6,329 | — | — |
| 2019 | 6,415 / 13,003 | 6,412 / 13,003 | 1,354 / 1,889 | 1,353 / 1,889 |
| 2020 | 9,277 / 19,891 | 9,267 / 19,891 | 2,289 / 3,730 | 2,284 / 3,730 |
| 2021 | 12,028 / 26,893 | 12,015 / 26,893 | 3,215 / 5,729 | 3,211 / 5,729 |
| 2022 | — | 14,785 / 33,953 | — | 4,235 / 8,473 |
| 2023 | — | 17,579 / 41,508 | — | — |

Small node differences for the same year across cutoffs are **expected**: canonical IDs are cutoff-local, so clustering assigns slightly different IDs at each cutoff. Never compare raw canonical IDs across cutoffs — use the per-cutoff crosswalk's `surface_form`.

---

## 5. Running it

```bash
cd /Users/anjan/Desktop/sdp/component4
/opt/anaconda3/bin/python3 build_graph.py                     # all six graphs
/opt/anaconda3/bin/python3 build_graph.py --domain NLP --cutoff 2021
```

The rerun is deterministic: graph snapshots, viewer payloads and `graph_summary.json` are rewritten atomically from the same inputs.

Open `graph_viewer.html` in a browser. It loads `output/graph_data_{NLP,COVID}.js` with `<script>` tags (so `file://` works without a server or `fetch`), and offers domain, cutoff, year, relation-type, edge-cap and concept-search controls. The vis-network library itself is still fetched from unpkg, so the first open needs internet access.

---

## 6. Output files

```text
component4/
├── build_graph.py              # this implementation
├── graph_summary.json          # validation checkpoint (no Neo4j fields)
├── graph_viewer.html           # static, local-data viewer
├── working_log.md              # change log
└── output/
    ├── graphs/
    │   ├── NLP_2021.gpickle ... NLP_2023.gpickle
    │   └── COVID_2020.gpickle ... COVID_2022.gpickle
    ├── graph_data.json         # compact viewer payload, all cutoffs
    ├── graph_data_NLP.js       # script-tag payload (file:// compatible)
    └── graph_data_COVID.js
```

`graph_summary.json` contains `generated_at`, NetworkX version, source SHA-256s, `cutoff_local: true`, per-graph counts/years/relation types/`cumulative_by_year`, totals, zero cross-domain edges, and the four validation flags.

---

## 7. Quality gates (all verified 2026-11-27)

- [x] `build_graph.py` runs end-to-end, exit 0, `PASS`
- [x] Six graphs, one per reviewer cutoff; no whole-corpus graph built
- [x] All four leak checks true in all six manifests
- [x] Manifest SHA-256s match the active Component 2 files
- [x] Zero entity/relation records with `year > cutoff`
- [x] Zero unresolved relation endpoints
- [x] Node counts equal `train_canonical_entities`; edge counts equal `train_relations`
- [x] Cross-domain edges impossible (separate graphs) and reported as 0
- [x] No Neo4j fields in code, summary or viewer; no credentials in the viewer
- [x] Viewer smoke-tested headlessly: correct counts, no runtime error
- [x] Superseded dry-run summary replaced by a real generated one

---

## 8. Out of scope / follow-ups

These are downstream changes, recorded here so the next phase does not silently use stale data:

- `component5/01_build_slices.py:53` — `EXPECTED_CANONICAL = {"NLP": 12867, "COVID": 5500}` (warning only); add `--canonical-source` to steps 01–04 so C5 consumes these cutoff-local graphs (reviewer C1, consumer side).
- `component5/README.md` §"Counts reconciliation" — still quotes the old `graph_summary.json`.
- `component6/02_entity_velocity.py` — fixed `(2022, 2024)` window, needs the rolling cutoff-local window (reviewer C2).
- `dashboard/export_real_*.py` and `dashboard/exports/*.csv` — regenerated from the
  active 2,800/1,200 corpus on 2026-11-27; see `dashboard/BUILD.md`.
- `PROJECT_REPORT_SECTIONS.md` §12.3 and the paper's Table II — the whole-corpus 2018–2024 growth numbers are from the superseded corpus. Use the leakage-free `cumulative_by_year` fields for the reviewer cutoffs instead.
