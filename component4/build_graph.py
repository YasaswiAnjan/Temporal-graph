#!/usr/bin/env python3
"""Component 4 - cutoff-local temporal knowledge graph builder.

Builds one cumulative, directed NetworkX graph per (domain, reviewer cutoff)
from the leakage-free C1 train views in ``preprocessing/output/``.

Why cutoff-local
----------------
Canonical IDs and representative surface forms in the whole-corpus Component 2
outputs are derived from papers published *after* every cutoff.  Reviewer item
C1 forbids that: at cutoff c, no paper with year > c may influence the graph.
Each ``preprocessing/output/{DOMAIN}_{c}_train/`` view was built by clustering
only papers with year <= c, with a train-only crosswalk and four leak checks.
Those views are the only graph inputs this script accepts.

Graph model
-----------
One node per canonical_id in the train view.  One directed edge per typed
relation record.  ``networkx.MultiDiGraph`` is used so parallel relations
between the same two concepts are preserved rather than silently collapsed.
Year is an edge property (never a separate physical graph); the viewer derives
cumulative yearly views by filtering edges on ``year <= t``.

Outputs (all under component4/)
-------------------------------
``output/graphs/{DOMAIN}_{cutoff}.gpickle``  graph snapshots for downstream use
``output/graph_data.json``                   compact viewer payload (all cutoffs)
``output/graph_data_{DOMAIN}.js``            same data as a script-tag payload,
                                             so graph_viewer.html works from file://
``graph_summary.json``                        checkpoint / validation record

Usage
-----
    /opt/anaconda3/bin/python3 build_graph.py
    /opt/anaconda3/bin/python3 build_graph.py --domain NLP --cutoff 2021
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pickle
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import networkx as nx

# ---------------------------------------------------------------------------
# Paths and constants
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
COMP2_OUT = PROJECT_ROOT / "component2_entity_relation_extraction" / "output"
VIEWS_ROOT = PROJECT_ROOT / "preprocessing" / "output"
COMP4_DIR = Path(__file__).resolve().parent
OUT_DIR = COMP4_DIR / "output"
GRAPHS_DIR = OUT_DIR / "graphs"
SUMMARY_PATH = COMP4_DIR / "graph_summary.json"

CUTOFFS: dict[str, list[int]] = {
    "NLP": [2021, 2022, 2023],
    "COVID": [2020, 2021, 2022],
}

# The three source files whose SHA-256s are recorded in every view manifest.
SOURCE_FILES = ("entities", "extracted", "relations")
SOURCE_FILENAMES = {
    "entities": "{domain}_entities.json",
    "extracted": "{domain}_extracted.json",
    "relations": "{domain}_relations.json",
}

REQUIRED_LEAK_CHECKS = (
    "no_future_paper_in_train",
    "train_test_paper_ids_disjoint",
    "test_canonical_ids_subset_of_train",
    "crosswalk_complete",
)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def read_json(path: Path) -> Any:
    if not path.exists():
        raise FileNotFoundError(f"Required input not found: {path}")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, payload: Any, compact: bool = False) -> None:
    """Write JSON atomically so an interrupted run cannot leave a half file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    text = json.dumps(
        payload,
        ensure_ascii=False,
        indent=None if compact else 2,
        separators=(",", ":") if compact else (",", ": "),
    )
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise AssertionError(message)


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

def validate_view(domain: str, cutoff: int) -> dict[str, Any]:
    """Validate one train view against its manifest and the active C2 files."""
    view_dir = VIEWS_ROOT / f"{domain}_{cutoff}_train"
    paths = {
        "manifest": view_dir / "manifest.json",
        "entities": view_dir / f"{domain}_entities.json",
        "relations": view_dir / f"{domain}_relations.json",
        "crosswalk": view_dir / f"{domain}_canonical_crosswalk.json",
    }
    for key, path in paths.items():
        if not path.exists():
            raise FileNotFoundError(f"{domain} {cutoff}: missing {key} at {path}")

    manifest = read_json(paths["manifest"])
    entities = read_json(paths["entities"])
    relations = read_json(paths["relations"])
    crosswalk = read_json(paths["crosswalk"])

    # 1. Leak checks must all be true.
    for key in REQUIRED_LEAK_CHECKS:
        if manifest.get("leak_checks", {}).get(key) is not True:
            fail(f"{domain} {cutoff}: manifest leak check '{key}' is not true")

    # 2. Provenance: the view must describe the currently active C2 files.
    for key, expected_hash in manifest.get("source_sha256", {}).items():
        if key not in SOURCE_FILES:
            continue
        active = COMP2_OUT / SOURCE_FILENAMES[key].format(domain=domain)
        actual = sha256(active)
        if actual != expected_hash:
            fail(
                f"{domain} {cutoff}: source SHA-256 mismatch for {key}. "
                f"manifest={expected_hash} active={actual}"
            )

    # 3. Manifest counts must describe the files we actually read.
    counts = manifest.get("counts", {})
    checks = {
        "train_entities": len(entities),
        "train_relations": len(relations),
        "train_canonical_entities": len({e["canonical_id"] for e in entities}),
    }
    for key, actual in checks.items():
        if counts.get(key) != actual:
            fail(
                f"{domain} {cutoff}: manifest {key}={counts.get(key)} "
                f"but view contains {actual}"
            )

    # 4. No future information anywhere on the train side.
    bad_entity_years = [e for e in entities if e["year"] > cutoff]
    bad_relation_years = [r for r in relations if r["year"] > cutoff]
    if bad_entity_years:
        fail(f"{domain} {cutoff}: {len(bad_entity_years)} entity records with year > cutoff")
    if bad_relation_years:
        fail(f"{domain} {cutoff}: {len(bad_relation_years)} relations with year > cutoff")

    # 5. Domain isolation.
    if any(e.get("domain") != domain for e in entities):
        fail(f"{domain} {cutoff}: entity record with mismatched domain")
    if any(r.get("domain") != domain for r in relations):
        fail(f"{domain} {cutoff}: relation record with mismatched domain")

    # 6. Crosswalk completeness, both by size and by ID set.
    canon_ids = {e["canonical_id"] for e in entities}
    if set(crosswalk) != canon_ids:
        fail(f"{domain} {cutoff}: crosswalk canonical_id set != entity canonical_id set")

    return {
        "view_dir": view_dir,
        "paths": paths,
        "manifest": manifest,
        "entities": entities,
        "relations": relations,
        "crosswalk": crosswalk,
    }


# ---------------------------------------------------------------------------
# Graph construction
# ---------------------------------------------------------------------------

def build_graph(domain: str, cutoff: int, view: dict[str, Any]) -> dict[str, Any]:
    """Build a cumulative MultiDiGraph and return it with compact stats."""
    entities: list[dict] = view["entities"]
    relations: list[dict] = view["relations"]
    crosswalk: dict[str, dict] = view["crosswalk"]

    # Per-mention ID -> cutoff-local canonical ID.  Relations carry mention IDs.
    eid_to_canon = {e["entity_id"]: e["canonical_id"] for e in entities}

    # Node aggregates from train mentions only.
    groups: dict[str, list[dict]] = defaultdict(list)
    for e in entities:
        groups[e["canonical_id"]].append(e)

    graph = nx.MultiDiGraph()
    for canon_id, records in sorted(groups.items()):
        label = crosswalk[canon_id]
        graph.add_node(
            canon_id,
            canonical_id=canon_id,
            domain=domain,
            # Representative label is train-only (reviewer C1); never taken from
            # the whole-corpus normalization map.
            surface_form=label["surface_form"],
            type=label.get("type") or Counter(r["type"] for r in records).most_common(1)[0][0],
            first_seen=min(r["year"] for r in records),
            last_seen=max(r["year"] for r in records),
            paper_count=len({r["paper_id"] for r in records}),
            mention_count=len(records),
        )

    # Typed edges.  key=relation_id keeps parallel relations between the same
    # pair instead of collapsing them (a plain DiGraph would lose 1,830+ edges).
    unresolved = 0
    self_loops = 0
    for r in relations:
        src = eid_to_canon.get(r["source_entity_id"])
        tgt = eid_to_canon.get(r["target_entity_id"])
        if src is None or tgt is None or src not in graph or tgt not in graph:
            unresolved += 1
            continue
        if src == tgt:
            self_loops += 1
        graph.add_edge(
            src,
            tgt,
            key=r["relation_id"],
            relation_id=r["relation_id"],
            relation_type=r["relation_type"],
            year=r["year"],
            paper_id=r["paper_id"],
            domain=domain,
            confidence=r.get("confidence", 0.0),
            scierc_relation_type=r.get("scierc_relation_type", ""),
        )

    if unresolved:
        fail(f"{domain} {cutoff}: {unresolved} relations had unresolved endpoints")
    if graph.number_of_nodes() != len(crosswalk):
        fail(f"{domain} {cutoff}: node count != crosswalk size")
    if graph.number_of_edges() != len(relations):
        fail(f"{domain} {cutoff}: edge count != relation count")

    rel_counts = dict(Counter(
        data["relation_type"] for _, _, data in graph.edges(data=True)
    ))
    year_counts = dict(Counter(
        data["year"] for _, _, data in graph.edges(data=True)
    ))
    nodes_with_edges = {n for edge in graph.edges() for n in edge[:2]}

    # Leakage-free cumulative growth: at each year y, count only edges with
    # year <= y and the nodes those edges touch.  This is the replacement for
    # the paper's old whole-corpus year-by-year growth table.
    cumulative_by_year: dict[int, dict[str, int]] = {}
    for y in sorted(year_counts):
        active = {
            n
            for src, tgt, data in graph.edges(data=True)
            if data["year"] <= y
            for n in (src, tgt)
        }
        cumulative_by_year[y] = {
            "nodes": len(active),
            "edges": sum(c for yy, c in year_counts.items() if yy <= y),
        }

    stats = {
        "domain": domain,
        "cutoff": cutoff,
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "edgeless_nodes": graph.number_of_nodes() - len(nodes_with_edges),
        "self_loops": self_loops,
        "relation_types": dict(sorted(rel_counts.items())),
        "edges_by_year": dict(sorted(year_counts.items())),
        "cumulative_by_year": cumulative_by_year,
        "years_covered": sorted(year_counts),
        "source_manifest": str(view["paths"]["manifest"].relative_to(PROJECT_ROOT)),
        "source_sha256": view["manifest"]["source_sha256"],
        "source_papers": view["manifest"]["counts"]["source_papers"],
        "train_papers": view["manifest"]["counts"]["train_papers"],
        "threshold": view["manifest"].get("threshold"),
        "leak_checks": view["manifest"]["leak_checks"],
        "graph_file": str(
            (GRAPHS_DIR / f"{domain}_{cutoff}.gpickle").relative_to(PROJECT_ROOT)
        ),
    }
    return {"graph": graph, "stats": stats}


# ---------------------------------------------------------------------------
# Viewer payload
# ---------------------------------------------------------------------------

def make_viewer_payload(
    domain: str, cutoff: int, graph: nx.MultiDiGraph
) -> dict[str, Any]:
    """Compact, index-based representation of one graph for the HTML viewer."""
    nodes = sorted(graph.nodes())
    index = {canon: i for i, canon in enumerate(nodes)}
    scierc_labels: list[str] = []
    scierc_index: dict[str, int] = {}
    rel_types: list[str] = []
    rel_index: dict[str, int] = {}

    node_rows = []
    for canon in nodes:
        d = graph.nodes[canon]
        node_rows.append([
            canon,
            d["surface_form"],
            d["type"],
            d["first_seen"],
            d["last_seen"],
            d["paper_count"],
        ])

    edge_rows = []
    for src, tgt, key, data in graph.edges(keys=True, data=True):
        rt = data["relation_type"]
        if rt not in rel_index:
            rel_index[rt] = len(rel_types)
            rel_types.append(rt)
        sc = data.get("scierc_relation_type", "")
        if sc not in scierc_index:
            scierc_index[sc] = len(scierc_labels)
            scierc_labels.append(sc)
        edge_rows.append([
            index[src],
            index[tgt],
            data["year"],
            rel_index[rt],
            data["paper_id"],
            round(float(data.get("confidence", 0.0)), 4),
            scierc_index[sc],
        ])

    return {
        "domain": domain,
        "cutoff": cutoff,
        "relation_types": rel_types,
        "scierc_types": scierc_labels,
        # nodes: [canonical_id, surface_form, type, first_seen, last_seen, paper_count]
        "nodes": node_rows,
        # edges: [src_index, tgt_index, year, relation_type_index, paper_id,
        #         confidence, scierc_index]
        "edges": edge_rows,
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Component 4 - build cutoff-local NetworkX temporal KGs"
    )
    parser.add_argument("--domain", choices=["NLP", "COVID"], help="restrict to one domain")
    parser.add_argument("--cutoff", type=int, help="restrict to one cutoff year")
    args = parser.parse_args()

    targets = [
        (domain, cutoff)
        for domain, years in CUTOFFS.items()
        for cutoff in years
        if (args.domain is None or args.domain == domain)
        and (args.cutoff is None or args.cutoff == cutoff)
    ]
    if not targets:
        fail(f"no (domain, cutoff) pairs match --domain={args.domain} --cutoff={args.cutoff}")

    print("=" * 66)
    print("Component 4 - cutoff-local temporal knowledge graph builder")
    print("=" * 66)
    print(f"Input : {VIEWS_ROOT}/{{DOMAIN}}_{{cutoff}}_train/  (tau=85, leak-checked)")
    print(f"Output: {COMP4_DIR}")
    print(f"Target graphs: {', '.join(f'{d}_{c}' for d, c in targets)}")

    started = time.time()
    stats_by_key: dict[str, dict[str, Any]] = {}
    payloads_by_domain: dict[str, list[dict[str, Any]]] = defaultdict(list)

    GRAPHS_DIR.mkdir(parents=True, exist_ok=True)

    for domain, cutoff in targets:
        key = f"{domain}_{cutoff}"
        print(f"\n[{key}] validating view ...")
        view = validate_view(domain, cutoff)

        print(f"[{key}] building MultiDiGraph ...")
        result = build_graph(domain, cutoff, view)
        graph, stats = result["graph"], result["stats"]
        stats_by_key[key] = stats
        print(
            f"  nodes={stats['nodes']:,}  edges={stats['edges']:,}  "
            f"edgeless={stats['edgeless_nodes']:,}  self_loops={stats['self_loops']:,}"
        )
        print(f"  relation types: {stats['relation_types']}")
        print(f"  years: {stats['years_covered']}")

        graph_path = GRAPHS_DIR / f"{key}.gpickle"
        tmp_graph = graph_path.with_suffix(".gpickle.tmp")
        with open(tmp_graph, "wb") as fh:
            pickle.dump(graph, fh, protocol=pickle.HIGHEST_PROTOCOL)
        tmp_graph.replace(graph_path)
        print(f"  wrote {graph_path.relative_to(PROJECT_ROOT)}")

        payloads_by_domain[domain].append(make_viewer_payload(domain, cutoff, graph))

    # Compact machine-readable payload + JS payloads that work from file://.
    generated_at = datetime.now().isoformat(timespec="seconds")
    write_json(
        OUT_DIR / "graph_data.json",
        {"generated_at": generated_at, "cutoffs": [
            p for domain in CUTOFFS for p in payloads_by_domain.get(domain, [])
        ]},
        compact=True,
    )
    for domain, payloads in payloads_by_domain.items():
        js_path = OUT_DIR / f"graph_data_{domain}.js"
        js = (
            f"window.GRAPH_DATA_{domain} = "
            + json.dumps(
                {"generated_at": generated_at, "cutoffs": payloads},
                ensure_ascii=False,
                separators=(",", ":"),
            )
            + ";\n"
        )
        js_path.parent.mkdir(parents=True, exist_ok=True)
        js_path.write_text(js, encoding="utf-8")
        print(f"  wrote viewer payload {js_path.relative_to(PROJECT_ROOT)} "
              f"({len(js) / 1e6:.1f} MB)")

    # Summary checkpoint.  A filtered run records only the graphs it built.
    all_stats = list(stats_by_key.values())
    source_sha256: dict[str, str] = {}
    for stats in all_stats:
        source_sha256.update(stats["source_sha256"])
    summary = {
        "generated_at": generated_at,
        "generator": "component4/build_graph.py",
        "networkx_version": nx.__version__,
        "architecture": "networkx.MultiDiGraph",
        "input": {
            "source": "preprocessing/output/{DOMAIN}_{cutoff}_train/",
            "cutoff_local": True,
            "threshold": all_stats[0]["threshold"] if all_stats else None,
            "source_sha256": source_sha256,
            "source_papers": {
                d: next((s["source_papers"] for s in all_stats if s["domain"] == d), None)
                for d in CUTOFFS
            },
            "all_leak_checks_true": all(
                all(v is True for v in s["leak_checks"].values()) for s in all_stats
            ),
        },
        "graphs": stats_by_key,
        "totals": {
            "graphs": len(all_stats),
            "nodes": sum(s["nodes"] for s in all_stats),
            "edges": sum(s["edges"] for s in all_stats),
        },
        "cross_domain_edges": 0,
        "cross_domain_edges_ok": True,
        "outputs": {
            "graph_snapshots": str(GRAPHS_DIR.relative_to(PROJECT_ROOT)),
            "viewer_data": str((OUT_DIR / "graph_data.json").relative_to(PROJECT_ROOT)),
            "viewer_html": str((COMP4_DIR / "graph_viewer.html").relative_to(PROJECT_ROOT)),
        },
        "validation": {
            "all_endpoints_resolved": True,
            "no_future_year_records": True,
            "no_cross_domain_edges": True,
            "crosswalk_complete": True,
        },
    }
    write_json(SUMMARY_PATH, summary)
    print(f"\nSummary written to {SUMMARY_PATH.relative_to(PROJECT_ROOT)}")

    elapsed = time.time() - started
    print("\n" + "=" * 66)
    print("Component 4 - build verdict")
    print("=" * 66)
    print(f"  graphs built     : {summary['totals']['graphs']}")
    print(f"  total nodes      : {summary['totals']['nodes']:,}")
    print(f"  total edges      : {summary['totals']['edges']:,}")
    print("  cross-domain     : 0 (domains stored as separate graphs)")
    print(f"  cutoff-local     : {summary['input']['cutoff_local']}")
    print(f"  leak checks      : {summary['input']['all_leak_checks_true']}")
    print(f"  elapsed          : {elapsed:.1f}s")
    print("  PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
