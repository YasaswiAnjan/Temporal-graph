#!/usr/bin/env python3
"""
Component 5 — Step 2: Structural embeddings (Node2Vec + orthogonal Procrustes).

For each validated (domain, cutoff) view and each year t in
``common.years_for(domain, cutoff)``, runs the unchanged Node2Vec 128-dim fit on
the cumulative slice from 01, then aligns within that view via orthogonal
Procrustes so the same cutoff-local canonical_id is comparable across years of
that view.  The FIRST year of each view is the anchor; alignment state is reset
per view — IDs are cutoff-local and are NEVER aligned across cutoffs.

Input (paths from common.py, from 01):
    <output>/slices/{DOMAIN}_{CUTOFF}_slice_{YEAR}.gpickle

Output (paths from common.py, override root with COMP5_OUTPUT_DIR):
    <output>/embeddings/structural/{DOMAIN}_{CUTOFF}_struct_{YEAR}.npy   [n, 128]
    <output>/embeddings/structural/{DOMAIN}_{CUTOFF}_struct_{YEAR}_id_map.json
    <output>/embeddings/structural/structural_build_log.json

Runtime: CPU only.  Seeded: numpy.random, random, Node2Vec(seed=42, workers=1).
Node2Vec hyperparameters are unchanged from the original pipeline.
"""
from __future__ import annotations

import argparse
import os
import pickle
import random
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

import numpy as np
import networkx as nx
from node2vec import Node2Vec
from scipy.linalg import orthogonal_procrustes

# Run standalone (python3 component5/02_structural_embeddings.py) from any cwd.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
from common import require_cutoff_mode  # noqa: E402

# Node2Vec hyperparameters (fixed, per spec — unchanged from original).
NV_ARGS = dict(
    dimensions=128,
    walk_length=80,
    num_walks=10,
    p=1,
    q=1,
    workers=1,
    seed=42,
    quiet=True,
)

DEGENERATE_THRESHOLD = 10   # < this many nodes → placeholder, not Node2Vec


# ── IO helpers ─────────────────────────────────────────────────────────────

def load_slice(path: Path) -> nx.DiGraph:
    with open(path, "rb") as fh:
        return pickle.load(fh)


def write_npy_atomic(path: Path, matrix: np.ndarray) -> None:
    """Save *matrix* to a temp file beside *path*, then os.replace into place."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            np.save(fh, matrix)   # file handle → no automatic .npy suffix append
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


# ── helpers ────────────────────────────────────────────────────────────────

def fit_node2vec(G: nx.DiGraph) -> dict[str, np.ndarray]:
    """Run Node2Vec on G, return {node: 128-dim numpy array}.

    Node2Vec.__init__ builds random walks; .fit(**kwargs) passes kwargs
    through to gensim.models.Word2Vec.  We pass window/epochs/min_count
    as fit kwargs (not Node2Vec constructor kwargs).
    """
    n2v = Node2Vec(G, **NV_ARGS)
    model = n2v.fit(window=10, epochs=10, min_count=1)
    embeddings: dict[str, np.ndarray] = {}
    for node in G.nodes:
        embeddings[node] = np.asarray(model.wv[str(node)], dtype=np.float32)
    return embeddings


def align_embeddings(prev_embs: dict[str, np.ndarray],
                     curr_embs: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Orthogonal Procrustes: align curr_embs into prev_embs's coordinate frame.

    Only shared canonical_ids participate in rotation estimation.  Non-shared
    IDs in curr_embs are rotated using the same R.  Callers only pass embeddings
    from the SAME cutoff view (IDs are cutoff-local).
    """
    shared = sorted(set(prev_embs) & set(curr_embs))
    if len(shared) < 3:
        # Too few shared points for a stable rotation; return curr unaligned
        return dict(curr_embs)

    # Build matrices: rows = shared entities, cols = 128 dims
    A = np.stack([prev_embs[s] for s in shared], dtype=np.float64)  # [S, 128]
    B = np.stack([curr_embs[s] for s in shared], dtype=np.float64)  # [S, 128]

    # orthogonal_procrustes returns (R, scale) where B_aligned = scale * B @ R
    R, scale = orthogonal_procrustes(A, B)
    # scale ~ 1.0 for unit-normed embeddings; apply R only
    aligned: dict[str, np.ndarray] = {}
    for node, vec in curr_embs.items():
        aligned[node] = np.asarray(vec, dtype=np.float64) @ R
    return aligned


def save_embeddings(emb_dict: dict[str, np.ndarray], domain: str, cutoff: int,
                    year: int, log_entry: dict) -> None:
    """Save aligned embeddings + id map for one (domain, cutoff, year)."""
    nodes = sorted(emb_dict.keys())
    idx_map = {n: i for i, n in enumerate(nodes)}
    matrix = np.stack([emb_dict[n] for n in nodes], dtype=np.float32)

    npy_path = common.struct_path(domain, cutoff, year)
    idmap_path = common.struct_idmap_path(domain, cutoff, year)
    write_npy_atomic(npy_path, matrix)
    common.write_json_atomic(idmap_path, idx_map)

    log_entry.update({
        "nodes": len(nodes),
        "embedding_shape": list(matrix.shape),
        "id_map_path": str(idmap_path),
        "npy_path": str(npy_path),
    })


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


def validate_slices_exist(pairs: list[tuple[str, int]]) -> None:
    """Check every required gpickle slice exists; abort listing the first missing."""
    missing = [
        str(common.slice_path(d, c, y))
        for d, c in pairs
        for y in common.years_for(d, c)
        if not common.slice_path(d, c, y).exists()
    ]
    if missing:
        raise FileNotFoundError(
            "Missing slice gpickle files. Run 01_build_slices.py first. "
            f"Missing: {missing[0]}"
            + (f" (+{len(missing) - 1} more)" if len(missing) > 1 else ""))
    print(f"[validate] All slice gpickle files found for {len(pairs)} view(s).")


# ── main ───────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Component 5 Step 2 — Node2Vec + Procrustes (cutoff-local)")
    parser.add_argument("--canonical-source", type=Path, default=None,
                        help="Root of C1 cutoff views (preprocessing/output). Required.")
    parser.add_argument("--domain", choices=tuple(common.CUTOFFS), default=None,
                        help="Restrict to NLP or COVID (default: all domains)")
    parser.add_argument("--cutoff", type=int, default=None,
                        help="Restrict to one cutoff year (default: all cutoffs)")
    parser.add_argument("--force", action="store_true",
                        help="redo embeddings even if .npy exists")
    args = parser.parse_args()

    # Must be set before any path helper is called.
    if args.canonical_source is not None:
        os.environ["COMP5_CANONICAL_SOURCE"] = str(args.canonical_source)
    source = require_cutoff_mode()  # clear error when --canonical-source is omitted

    tracemalloc.start()
    t_start = time.time()
    np.random.seed(42)
    random.seed(42)

    struct_dir = common.output_dir() / "embeddings" / "structural"
    struct_dir.mkdir(parents=True, exist_ok=True)

    pairs = selected_views(args.domain, args.cutoff)
    print(f"[config] canonical source: {source}")
    validate_slices_exist(pairs)

    build_log: list[dict] = []

    for domain, cutoff in pairs:
        years = common.years_for(domain, cutoff)
        print(f"\n{'='*60}")
        print(f"  Domain: {domain}  cutoff={cutoff}  years {years[0]}–{years[-1]}")
        print(f"{'='*60}")

        domain_log: list[dict] = []
        # Anchor is the FIRST year of THIS view; reset per view so no alignment
        # ever crosses cutoffs (canonical IDs are cutoff-local).
        prev_embs: dict[str, np.ndarray] | None = None

        for year in years:
            slice_path = common.slice_path(domain, cutoff, year)
            npy_path = common.struct_path(domain, cutoff, year)
            idmap_path = common.struct_idmap_path(domain, cutoff, year)

            if npy_path.exists() and not args.force:
                print(f"  [{cutoff}/{year}] embeddings exist, skipping (--force to redo)")
                G = load_slice(slice_path)
                entry = {
                    "domain": domain, "cutoff": cutoff, "year": year,
                    "status": "cached",
                    "slice_nodes": G.number_of_nodes(),
                    "slice_edges": G.number_of_edges(),
                }
                if npy_path.exists():
                    entry["embedding_shape"] = list(np.load(npy_path).shape)
                domain_log.append(entry)
                continue

            t0 = time.time()
            G = load_slice(slice_path)
            n_nodes = G.number_of_nodes()
            n_edges = G.number_of_edges()

            log_entry = {
                "domain": domain, "cutoff": cutoff, "year": year,
                "slice_nodes": n_nodes, "slice_edges": n_edges,
                "status": "built",
            }

            if n_nodes < DEGENERATE_THRESHOLD:
                print(f"  [WARNING] [{cutoff}/{year}] only {n_nodes} nodes — "
                      f"writing placeholder, skipping Node2Vec")
                placeholder = np.zeros((1, 128), dtype=np.float32)
                write_npy_atomic(npy_path, placeholder)
                common.write_json_atomic(
                    idmap_path,
                    {"_warning": f"degenerate slice: only {n_nodes} nodes"})
                log_entry["degenerate"] = True
                log_entry["embedding_shape"] = [1, 128]
                domain_log.append(log_entry)
                prev_embs = None  # cannot align from degenerate → next usable year anchors
                continue

            # Fit Node2Vec (unchanged hyperparameters)
            fit_t0 = time.time()
            raw_embs = fit_node2vec(G)
            fit_elapsed = time.time() - fit_t0
            log_entry["node2vec_fit_time_s"] = round(fit_elapsed, 3)
            log_entry["build_time_s"] = round(time.time() - t0, 3)
            print(f"  [{cutoff}/{year}] Node2Vec done: {n_nodes} nodes, "
                  f"{n_edges} edges, fit={fit_elapsed:.1f}s")

            # Align to previous year within the SAME cutoff view, if possible
            if prev_embs is not None:
                n_shared = len(set(prev_embs) & set(raw_embs))
                log_entry["shared_with_prev_year"] = n_shared
                aligned = align_embeddings(prev_embs, raw_embs)
                log_entry["alignment_applied"] = True
                print(f"    → aligned to prev year in view: {n_shared} shared IDs")
            else:
                aligned = raw_embs
                log_entry["alignment_applied"] = False
                log_entry["shared_with_prev_year"] = 0
                print("    → first year of cutoff view, no alignment (anchor)")

            save_embeddings(aligned, domain, cutoff, year, log_entry)
            prev_embs = aligned  # next year of this view aligns to this one
            domain_log.append(log_entry)

        # Domain view summary
        print(f"\n  {domain} {cutoff} summary:")
        for e in domain_log:
            align = "aligned" if e.get("alignment_applied") else "anchor"
            deg = " [DEGENERATE]" if e.get("degenerate") else ""
            print(f"    {e['year']}: {e.get('slice_nodes', 0):>5} nodes, "
                  f"{e.get('slice_edges', 0):>5} edges, "
                  f"fit={e.get('node2vec_fit_time_s', 0):.1f}s, "
                  f"{align}{deg}")

        build_log.extend(domain_log)

    # Write log atomically
    log_path = struct_dir / "structural_build_log.json"
    common.write_json_atomic(log_path, build_log)
    print(f"\n  Build log: {log_path}")

    elapsed_total = time.time() - t_start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"\n{'='*60}")
    print(f"  Done.  Total time: {elapsed_total:.1f}s")
    print(f"  Peak memory: {peak / 1024 / 1024:.1f} MiB")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
