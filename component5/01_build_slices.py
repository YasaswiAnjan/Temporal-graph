#!/usr/bin/env python3
"""
Component 5 — Step 1: Build per-(domain, cutoff) cumulative NetworkX slices.

Consumes the C1 cutoff-local *train* views produced by preprocessing.  For each
validated view (domain, cutoff) we build ONE cumulative nx.DiGraph for every
year in ``common.years_for(domain, cutoff)`` (needed by the trajectory
ablation).  A relation contributes an edge (u→v) to the year-t slice iff its
year <= t.  Nodes are the cutoff-local train canonical_ids reached from the
relation's source/target entity_ids (remapped through the train entity list).

Domain/cutoff isolation: canonical_ids are cutoff-local.  Slices are keyed by
(domain, cutoff, year) via ``common.slice_path`` and are NEVER merged across
cutoffs.  Every view is passed through ``CutoffView.validate()`` first (leak
flags, source SHA-256, counts, year bounds, crosswalk, endpoint resolution).

Input (read-only, C1 cutoff views):
    <canonical-source>/{DOMAIN}_{CUTOFF}_train/{entities,relations,
                                               extracted,canonical_crosswalk}.json

Output (paths from common.py, override root with COMP5_OUTPUT_DIR):
    <output>/slices/{DOMAIN}_{CUTOFF}_slice_{YEAR}.gpickle
    <output>/slices_build_log.json

Runtime: CPU only, no torch/transformers/faiss/node2vec needed.
Seed: numpy.random.seed(42) (script is deterministic — no randomness used).
"""
from __future__ import annotations

import argparse
import os
import pickle
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

import numpy as np
import networkx as nx

# Run standalone (python3 component5/01_build_slices.py) from any cwd.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
from common import CutoffView, require_cutoff_mode  # noqa: E402

DEGENERATE_WARN_NODES = 10   # warn if a slice has fewer than this many nodes


# ── IO helpers ─────────────────────────────────────────────────────────────

def write_gpickle_atomic(path: Path, graph: nx.DiGraph) -> None:
    """Pickle *graph* to a temp file beside *path*, then os.replace into place."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            pickle.dump(graph, fh, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


# ── helpers ────────────────────────────────────────────────────────────────

def entity_id_map(view: CutoffView) -> dict[str, str]:
    """Return the train view's entity_id → (cutoff-local) canonical_id map."""
    return {
        r["entity_id"]: r["canonical_id"]
        for r in view.entities
        if r.get("entity_id") and r.get("canonical_id")
    }


def build_slice(view: CutoffView, domain: str, cutoff: int, year: int,
                eid_to_canon: dict[str, str], canonical_source: str) -> nx.DiGraph:
    """Cumulative directed train graph for *domain/cutoff* up to *year* inclusive.

    Nodes are canonical_ids reached via relation endpoints; an edge exists for
    each relation with year <= year.  Edge attributes: relation_type, year,
    paper_id, confidence, scierc_relation_type, domain.  Graph metadata records
    domain / cutoff / year / canonical_source for provenance.
    """
    G = nx.DiGraph()
    G.graph["domain"] = domain
    G.graph["cutoff"] = cutoff
    G.graph["year"] = year
    G.graph["canonical_source"] = canonical_source

    for r in view.relations:
        r_year = int(r.get("year", 0))
        if r_year > year:
            continue
        src = eid_to_canon.get(r.get("source_entity_id", ""))
        tgt = eid_to_canon.get(r.get("target_entity_id", ""))
        if src is None or tgt is None:
            continue  # defensive: validate() already checks endpoint resolution
        G.add_node(src)
        G.add_node(tgt)
        if not G.has_edge(src, tgt):
            G.add_edge(src, tgt,
                       relation_type=r.get("relation_type", ""),
                       year=r_year,
                       paper_id=r.get("paper_id", ""),
                       confidence=r.get("confidence", 0.0),
                       scierc_relation_type=r.get("scierc_relation_type", ""),
                       domain=domain)
    return G


def selected_views(domain: str | None, cutoff: int | None) -> list[tuple[str, int]]:
    """Resolve --domain/--cutoff filters into valid (domain, cutoff) pairs."""
    pairs = [
        (d, c)
        for d in common.CUTOFFS
        for c in common.CUTOFFS[d]
        if (domain is None or d == domain) and (cutoff is None or c == cutoff)
    ]
    if not pairs:
        valid = ", ".join(f"{d}:{sorted(common.CUTOFFS[d])}" for d in common.CUTOFFS)
        raise ValueError(
            f"No valid (domain, cutoff) for domain={domain!r}, cutoff={cutoff!r}. "
            f"Valid values: {valid}")
    return pairs


# ── main ───────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Component 5 Step 1 — cutoff-local cumulative per-year slices")
    parser.add_argument("--canonical-source", type=Path, default=None,
                        help="Root of C1 cutoff views (preprocessing/output). Required.")
    parser.add_argument("--domain", choices=tuple(common.CUTOFFS), default=None,
                        help="Restrict to NLP or COVID (default: all domains)")
    parser.add_argument("--cutoff", type=int, default=None,
                        help="Restrict to one cutoff year (default: all cutoffs)")
    parser.add_argument("--force", action="store_true",
                        help="redo slices even if gpickle exists")
    args = parser.parse_args()

    # Must be set before any path helper / CutoffView is constructed.
    if args.canonical_source is not None:
        os.environ["COMP5_CANONICAL_SOURCE"] = str(args.canonical_source)
    source = require_cutoff_mode()  # clear error when --canonical-source is omitted

    tracemalloc.start()
    t_start = time.time()
    np.random.seed(42)

    out = common.output_dir()
    out.mkdir(parents=True, exist_ok=True)
    (out / "slices").mkdir(parents=True, exist_ok=True)

    pairs = selected_views(args.domain, args.cutoff)
    print(f"[config] canonical source: {source}")
    print(f"[config] views to build: {', '.join(f'{d} {c}' for d, c in pairs)}")

    build_log: list[dict] = []

    for domain, cutoff in pairs:
        view = CutoffView(domain, cutoff)
        view.validate()

        eid_to_canon = entity_id_map(view)
        years = common.years_for(domain, cutoff)
        print(f"\n{'='*60}")
        print(f"  Domain: {domain}  cutoff={cutoff}  years {years[0]}–{years[-1]}")
        print(f"{'='*60}")
        print(f"  Entity ID map: {len(eid_to_canon):,} entity_ids → canonical_ids")

        for year in years:
            slice_path = common.slice_path(domain, cutoff, year)

            if slice_path.exists() and not args.force:
                with open(slice_path, "rb") as fh:
                    G = pickle.load(fh)  # load to log counts even when skipping
                build_log.append({
                    "domain": domain, "cutoff": cutoff, "year": year,
                    "nodes": G.number_of_nodes(), "edges": G.number_of_edges(),
                    "status": "cached",
                })
                print(f"  [{cutoff}/{year}] slice exists, skipping (--force to redo)")
                continue

            t0 = time.time()
            G = build_slice(view, domain, cutoff, year, eid_to_canon, str(source))
            elapsed = time.time() - t0

            n_nodes = G.number_of_nodes()
            n_edges = G.number_of_edges()
            if n_nodes == 0:
                print(f"  [WARNING] [{cutoff}/{year}] empty slice — "
                      f"no relations with year <= {year}")
            elif n_nodes < DEGENERATE_WARN_NODES:
                print(f"  [WARNING] [{cutoff}/{year}] only {n_nodes} nodes — "
                      f"fewer than {DEGENERATE_WARN_NODES}; graph may be degenerate")
            else:
                print(f"  [{cutoff}/{year}] nodes={n_nodes:,}  edges={n_edges:,}  "
                      f"time={elapsed:.2f}s")

            write_gpickle_atomic(slice_path, G)
            build_log.append({
                "domain": domain, "cutoff": cutoff, "year": year,
                "nodes": n_nodes, "edges": n_edges,
                "build_time_s": round(elapsed, 3),
                "status": "built",
            })

    log_path = out / "slices_build_log.json"
    common.write_json_atomic(log_path, build_log)
    print(f"\n  Build log: {log_path}")

    elapsed_total = time.time() - t_start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"\n{'='*60}")
    print(f"  Done.  Total time: {elapsed_total:.2f}s")
    print(f"  Peak memory: {peak / 1024 / 1024:.1f} MiB")
    print(f"{'='*60}")

    print("\n  Slice summary:")
    print(f"  {'Domain':<8} {'Cutoff':<7} {'Year':<6} {'Nodes':>8} {'Edges':>8}")
    print(f"  {'-'*8} {'-'*7} {'-'*6} {'-'*8} {'-'*8}")
    for e in build_log:
        print(f"  {e['domain']:<8} {e['cutoff']:<7} {e['year']:<6} "
              f"{e['nodes']:>8,} {e['edges']:>8,}")


if __name__ == "__main__":
    main()
