#!/usr/bin/env python3
"""
Component 5 — Step 4: Cutoff-local dual-channel fusion + FAISS gap ranking.

For every (domain, cutoff, alpha) this script ranks entity pairs that have NO
direct edge in the cutoff-local cumulative slice and writes the top-GAP_TOP_N
gaps.  The cutoffs are NLP {2021,2022,2023} and COVID {2020,2021,2022}; the
slices/embeddings are the per-year artifacts *inside* each cutoff view.

FUSION MODES (``--fusion-mode``):
    score       PRIMARY.  For every shortlisted pair::

                    fused_score = alpha * cos_struct(u,v)
                                + (1-alpha) * cos_sem(u,v)

                Cosines are computed from the two L2-normalized channel
                vectors.  A weighted, padded vector is used ONLY as the
                retrieval proxy for the FAISS top-20 shortlist; the reported
                and ranking score is ALWAYS the exact score fusion above.
                No padded-vector addition is used as the primary score.

    padded      Legacy/ablation: fused vector =
                L2(alpha * [struct | 0] + (1-alpha) * sem); score = its cosine.
    concat_proj Ablation: [struct | sem] projected by a fixed seeded Gaussian
                matrix, L2-normalized; score = cosine of projected vectors.

In every mode FAISS IndexFlatIP is built over L2-normalized vectors and used to
retrieve top-20 neighbours per entity; exact scores are recomputed from the two
channel cosines for the shortlisted pairs.  Near-duplicate surface forms are
filtered with the unchanged 0.75 / 0.90 thresholds.  Zero-vector entities are
excluded BEFORE indexing so they cannot occupy neighbour slots.

OUTPUT (all via ``common`` paths, all JSON written atomically):
    gaps/{domain}_{cutoff}_alpha{a}.json          top-500 gap dicts
    gaps/{domain}_{cutoff}_alpha{a}_meta.json     counts + fusion_mode + top-10
    gaps/{domain}_{cutoff}_alpha{a}_traj.json     {pair_key: score at year t-1}
    gaps/{domain}_{cutoff}_candidates.json        valid no-edge non-dup pairs
    gaps/{domain}_{cutoff}_candidates_meta.json   candidate pool metadata

Set COMP5_OUTPUT_DIR to stage output elsewhere; COMP5_CANONICAL_SOURCE (or
--canonical-source) points at preprocessing/output.  Seeded: numpy 42, FAISS
IndexFlatIP deterministic, fixed projection matrix for concat_proj.
"""
from __future__ import annotations

import argparse
import os
import pickle
import sys
import time
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path

import faiss
import networkx as nx
import numpy as np
from rapidfuzz import fuzz

# Make ``import common`` work both when run as a script and when loaded by path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

FAISS_TOP_K = 20
GAP_TOP_N = 500
CANDIDATE_CAP = 10000
DEGENERATE_MIN_NODES = 2
PROJ_DIM = 256
SEED = 42

# Near-duplicate filter constants — UNCHANGED from the original implementation.
NEAR_DUP_LEV_THRESHOLD = 0.75
NEAR_DUP_TSR_THRESHOLD = 0.90


# ── helpers: near-duplicate filter (unchanged) ─────────────────────────────

def normalize_lev(s: str) -> str:
    """Lowercase + strip non-alphanumerics: 'CGF)' -> 'cgf', 'CDA/S' -> 'cdas'."""
    return "".join(c.lower() for c in s if c.isalnum())


def normalize_tsr(s: str) -> str:
    """Lowercase only (preserve word boundaries for token-set): 'CDA/S' -> 'cda/s'."""
    return s.lower()


def is_near_duplicate(sf_a: str, sf_b: str) -> bool:
    """True if two representative surface forms are near-identical (OR rule)."""
    if not sf_a or not sf_b:
        return False
    a_lev, b_lev = normalize_lev(sf_a), normalize_lev(sf_b)
    if a_lev and b_lev:
        if fuzz.ratio(a_lev, b_lev) / 100.0 >= NEAR_DUP_LEV_THRESHOLD:
            return True
    a_tsr, b_tsr = normalize_tsr(sf_a), normalize_tsr(sf_b)
    return fuzz.token_set_ratio(a_tsr, b_tsr) / 100.0 >= NEAR_DUP_TSR_THRESHOLD


# ── helpers: train-view surface forms (same logic as step 03) ──────────────

def representative_surface_forms(entities: list[dict]) -> dict[str, str]:
    """canonical_id -> most frequent surface_form in the TRAIN view (tie: first)."""
    freq: dict[str, Counter] = defaultdict(Counter)
    first: dict[str, dict[str, int]] = defaultdict(dict)
    order = 0
    for e in entities:
        cid, sf = e.get("canonical_id", ""), e.get("surface_form", "")
        if not cid or not sf:
            continue
        freq[cid][sf] += 1
        if sf not in first[cid]:
            first[cid][sf] = order
            order += 1
    return {
        cid: max(f.keys(), key=lambda s: (f[s], -first[cid][s]))
        for cid, f in freq.items()
    }


# ── helpers: loading / normalization ───────────────────────────────────────

def load_slice(domain: str, cutoff: int, year: int) -> nx.DiGraph:
    path = common.slice_path(domain, cutoff, year)
    with open(path, "rb") as fh:
        return pickle.load(fh)


def load_structural(domain: str, cutoff: int, year: int) -> tuple[np.ndarray, dict]:
    npy_path = common.struct_path(domain, cutoff, year)
    idmap_path = common.struct_idmap_path(domain, cutoff, year)
    if not npy_path.exists() or not idmap_path.exists():
        raise FileNotFoundError(
            f"Structural embedding missing for {domain} cutoff={cutoff} "
            f"year={year}: {npy_path} / {idmap_path}")
    return np.load(npy_path).astype(np.float32), common.load_json(idmap_path)


def load_semantic(domain: str, cutoff: int) -> tuple[np.ndarray, dict]:
    npy_path = common.semantic_path(domain, cutoff)
    idmap_path = common.semantic_idmap_path(domain, cutoff)
    if not npy_path.exists() or not idmap_path.exists():
        raise FileNotFoundError(
            f"Semantic embedding missing for {domain} cutoff={cutoff}: "
            f"{npy_path} / {idmap_path}")
    return np.load(npy_path).astype(np.float32), common.load_json(idmap_path)


def l2_normalize(matrix: np.ndarray) -> np.ndarray:
    """L2-normalize each row (zero rows stay zero).  Returns a new array."""
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms


def prepare_channels(struct_norm: np.ndarray, struct_id_map: dict,
                     sem_norm: np.ndarray, sem_id_map: dict
                     ) -> tuple[list[str], np.ndarray, np.ndarray]:
    """Common canonical_ids with NON-ZERO vectors in BOTH channels.

    Zero-vector entities are dropped here — before any FAISS index is built —
    so they cannot rank or waste neighbour slots.
    """
    cids: list[str] = []
    s_rows: list[np.ndarray] = []
    m_rows: list[np.ndarray] = []
    for cid in sorted(set(struct_id_map) & set(sem_id_map)):
        sv = struct_norm[struct_id_map[cid]]
        mv = sem_norm[sem_id_map[cid]]
        if not np.any(sv) or not np.any(mv):
            continue  # zero vector in either channel → unusable
        cids.append(cid)
        s_rows.append(sv)
        m_rows.append(mv)
    if not cids:
        return [], np.zeros((0, struct_norm.shape[1]), np.float32), \
            np.zeros((0, sem_norm.shape[1]), np.float32)
    return cids, np.asarray(s_rows, np.float32), np.asarray(m_rows, np.float32)


def edge_set_of(G: nx.DiGraph) -> set[tuple[str, str]]:
    edges: set[tuple[str, str]] = set()
    for u, v in G.edges():
        edges.add((u, v))
        edges.add((v, u))
    return edges


# ── fusion vectors / scoring ───────────────────────────────────────────────

def projection_matrix(struct_dim: int, sem_dim: int) -> np.ndarray:
    """Fixed seeded Gaussian projection for the concat_proj ablation mode."""
    rng = np.random.default_rng(SEED)
    return rng.standard_normal((struct_dim + sem_dim, PROJ_DIM)).astype(np.float32)


def build_index_vectors(s_rows: np.ndarray, m_rows: np.ndarray, alpha: float,
                        mode: str, proj: np.ndarray) -> np.ndarray:
    """L2-normalized vectors used ONLY for the FAISS top-20 shortlist."""
    n = s_rows.shape[0]
    if mode == "concat_proj":
        combined = np.concatenate([s_rows, m_rows], axis=1)
        return l2_normalize(combined @ proj).astype(np.float32)
    # 'score' and 'padded' share the same weighted padded retrieval proxy.
    sem_dim = m_rows.shape[1]
    padded = np.zeros((n, sem_dim), dtype=np.float32)
    padded[:, :s_rows.shape[1]] = s_rows
    return l2_normalize(alpha * padded + (1.0 - alpha) * m_rows).astype(np.float32)


def index_vector_type(mode: str, alpha: float) -> str:
    if mode == "score":
        return f"score_fusion_retrieval_alpha_{common.alpha_str(alpha)}"
    if mode == "padded":
        return f"padded_alpha_{common.alpha_str(alpha)}"
    return f"concat_proj_alpha_{common.alpha_str(alpha)}"


# ── core: shortlist + exact score + rank ───────────────────────────────────

def rank_pairs(alpha: float, mode: str, cids: list[str],
               s_rows: np.ndarray, m_rows: np.ndarray,
               edge_set: set[tuple[str, str]], surface_map: dict[str, str],
               proj: np.ndarray, top_n: int = GAP_TOP_N
               ) -> tuple[list[dict], dict[str, dict], dict]:
    """FAISS top-20 shortlist → exact fusion scores → ranked pairs.

    Returns (ranked_top_n, all_valid_pairs, stats).
    """
    empty_stats = {"pairs_before_filter": 0, "pairs_filtered": 0,
                   "pairs_after_filter": 0, "gaps_saved": 0}
    if len(cids) < DEGENERATE_MIN_NODES:
        return [], {}, empty_stats

    idx_vecs = build_index_vectors(s_rows, m_rows, alpha, mode, proj)
    index = faiss.IndexFlatIP(idx_vecs.shape[1])
    index.add(np.ascontiguousarray(idx_vecs))
    _, labels = index.search(np.ascontiguousarray(idx_vecs), FAISS_TOP_K)

    iu: list[int] = []
    iv: list[int] = []
    before = 0
    for i, cid in enumerate(cids):
        u = cid
        for j in range(labels.shape[1]):
            k = int(labels[i, j])
            if k < 0 or k >= len(cids) or k == i:
                continue
            v = cids[k]
            if u >= v:  # each unordered pair once
                continue
            if (u, v) in edge_set:  # edge_set is already symmetric
                continue
            before += 1
            sf_u, sf_v = surface_map.get(u, ""), surface_map.get(v, "")
            if sf_u and sf_v and is_near_duplicate(sf_u, sf_v):
                continue
            iu.append(i)
            iv.append(k)

    if not iu:
        return [], {}, {**empty_stats, "pairs_before_filter": before}

    iu_arr = np.asarray(iu, dtype=np.int64)
    iv_arr = np.asarray(iv, dtype=np.int64)
    struct_cos = np.einsum("ij,ij->i", s_rows[iu_arr], s_rows[iv_arr])
    sem_cos = np.einsum("ij,ij->i", m_rows[iu_arr], m_rows[iv_arr])

    # PRIMARY: exact score fusion from the two channel cosines.
    # Legacy modes: cosine of the fused index vector (never used for 'score').
    if mode == "score":
        fused = alpha * struct_cos + (1.0 - alpha) * sem_cos
    else:
        fused = np.einsum("ij,ij->i", idx_vecs[iu_arr], idx_vecs[iv_arr])

    pairs: dict[str, dict] = {}
    for pos, (i, k) in enumerate(zip(iu, iv)):
        u, v = cids[i], cids[k]
        key = common.pair_key(u, v)
        rec = {
            "entity_a": u,
            "entity_b": v,
            "surface_form_a": surface_map.get(u, ""),
            "surface_form_b": surface_map.get(v, ""),
            "structural_score": round(float(struct_cos[pos]), 6),
            "semantic_score": round(float(sem_cos[pos]), 6),
            "fused_score": round(float(fused[pos]), 6),
            "alpha": alpha,
            "year": None,  # filled by the caller with the cutoff year
        }
        if key not in pairs or rec["fused_score"] > pairs[key]["fused_score"]:
            pairs[key] = rec

    ranked = sorted(pairs.values(), key=lambda x: -x["fused_score"])
    stats = {
        "pairs_before_filter": before,
        "pairs_filtered": before - len(pairs),
        "pairs_after_filter": len(pairs),
        "gaps_saved": len(ranked),
    }
    return ranked[:top_n], pairs, stats


# ── trajectory helper ──────────────────────────────────────────────────────

def compute_trajectory(pairs: dict[str, dict], domain: str, cutoff: int,
                       prev_year: int, alpha: float, mode: str,
                       sem_id_map: dict, sem_norm: np.ndarray,
                       proj: np.ndarray) -> dict[str, float]:
    """{pair_key: fused_score at prev_year} for pairs with both endpoints there.

    Applies the SAME alpha fusion (and same fusion mode) to the previous year's
    cutoff-local structural embeddings and this cutoff's semantic embeddings.
    Pairs missing from the previous year's structural map (or zero-vectors) are
    skipped.  No-edge/near-dup validity is inherited from the current view:
    cumulative slices make a no-edge pair at t also a no-edge pair at t-1.
    """
    try:
        prev_struct, prev_smap = load_structural(domain, cutoff, prev_year)
        prev_G = load_slice(domain, cutoff, prev_year)
    except (FileNotFoundError, EOFError, OSError) as exc:
        print(f"    [warn] trajectory skipped: previous-year artifacts "
              f"unavailable ({exc})")
        return {}

    prev_norm = l2_normalize(prev_struct)
    prev_edges = edge_set_of(prev_G)
    traj: dict[str, float] = {}
    for key, rec in pairs.items():
        u, v = rec["entity_a"], rec["entity_b"]
        if (u, v) in prev_edges:
            continue
        iu, iv = prev_smap.get(u), prev_smap.get(v)
        ju, jv = sem_id_map.get(u), sem_id_map.get(v)
        if iu is None or iv is None or ju is None or jv is None:
            continue
        su, sv = prev_norm[iu], prev_norm[iv]
        mu, mv = sem_norm[ju], sem_norm[jv]
        if not np.any(su) or not np.any(sv) or not np.any(mu) or not np.any(mv):
            continue
        struct_cos = float(np.dot(su, sv))
        sem_cos = float(np.dot(mu, mv))
        if mode == "score":
            score = alpha * struct_cos + (1.0 - alpha) * sem_cos
        else:
            # Match the index-vector cosine used for this mode at prev year.
            idx_u = build_index_vectors(su[None, :], mu[None, :], alpha, mode, proj)[0]
            idx_v = build_index_vectors(sv[None, :], mv[None, :], alpha, mode, proj)[0]
            score = float(np.dot(idx_u, idx_v))
        traj[key] = round(score, 6)
    return traj


# ── main per (domain, cutoff) ──────────────────────────────────────────────

def process_view(domain: str, cutoff: int, fusion_mode: str,
                 alpha_arg: float | None, force: bool) -> dict:
    print(f"\n{'=' * 60}\n  {domain} — cutoff {cutoff} "
          f"(fusion_mode={fusion_mode})\n{'=' * 60}")

    view = common.CutoffView(domain, cutoff)
    view.validate()
    surface_map = representative_surface_forms(view.entities)

    G = load_slice(domain, cutoff, cutoff)
    struct, struct_id_map = load_structural(domain, cutoff, cutoff)
    sem, sem_id_map = load_semantic(domain, cutoff)
    struct_norm = l2_normalize(struct)
    sem_norm = l2_normalize(sem)
    cids, s_rows, m_rows = prepare_channels(
        struct_norm, struct_id_map, sem_norm, sem_id_map)
    edge_set = edge_set_of(G)
    proj = projection_matrix(struct.shape[1], sem.shape[1]) \
        if fusion_mode == "concat_proj" else np.zeros((1, 1), np.float32)

    print(f"    slice nodes={G.number_of_nodes()}, edges={G.number_of_edges()}; "
          f"rankable entities={len(cids)} "
          f"(struct={struct.shape[0]}, sem={sem.shape[0]})")

    alphas = [float(alpha_arg)] if alpha_arg is not None else list(common.ALPHAS)

    # Trajectory year: previous year inside the SAME cutoff view.
    years = common.years_for(domain, cutoff)
    prev_year = cutoff - 1
    traj_enabled = prev_year in years
    if not traj_enabled:
        print("    trajectory skipped (cutoff is the first year of the view)")

    candidate_channel: dict[str, tuple[str, str, str, str, float, float]] = {}
    ranked_by_alpha: dict[float, list[dict]] = {}
    stats_by_alpha: dict[float, dict] = {}
    results: dict[str, dict] = {}

    for a in alphas:
        a_str = common.alpha_str(a)
        gp = common.gap_path(domain, cutoff, a)
        mp = common.gap_meta_path(domain, cutoff, a)
        tp = common.traj_path(domain, cutoff, a)

        if not force and gp.exists() and mp.exists() and tp.exists():
            print(f"    alpha={a}: cached (use --force to redo)")
            existing = common.load_json(gp)
            for rec in existing:
                key = common.pair_key(rec["entity_a"], rec["entity_b"])
                candidate_channel.setdefault(key, (
                    rec["entity_a"], rec["entity_b"],
                    rec.get("surface_form_a", ""), rec.get("surface_form_b", ""),
                    float(rec.get("structural_score", 0.0)),
                    float(rec.get("semantic_score", 0.0))))
            results[f"alpha{a_str}"] = {
                "gap_file": str(gp), "meta_file": str(mp), "traj_file": str(tp),
                "gap_count": len(existing), "status": "cached",
            }
            continue

        t0 = time.time()
        ranked, all_pairs, stats = rank_pairs(
            a, fusion_mode, cids, s_rows, m_rows, edge_set, surface_map, proj)
        # Stamp the cutoff year on every gap record (rank_pairs leaves it None).
        for rec in ranked:
            rec["year"] = cutoff
        for rec in all_pairs.values():
            rec["year"] = cutoff
            key = common.pair_key(rec["entity_a"], rec["entity_b"])
            candidate_channel.setdefault(key, (
                rec["entity_a"], rec["entity_b"],
                rec["surface_form_a"], rec["surface_form_b"],
                float(rec["structural_score"]), float(rec["semantic_score"])))

        ranked_by_alpha[a] = ranked
        stats_by_alpha[a] = stats

        common.write_json_atomic(gp, ranked)
        meta = {
            "domain": domain,
            "cutoff": cutoff,
            "year": cutoff,
            "alpha": a,
            "fusion_mode": fusion_mode,
            "index_vector_type": index_vector_type(fusion_mode, a),
            "total_entities_in_slice": G.number_of_nodes(),
            "total_edges_in_slice": G.number_of_edges(),
            "total_structural_entities": int(struct.shape[0]),
            "total_semantic_entities": int(sem.shape[0]),
            "total_rankable_entities": int(len(cids)),
            "near_duplicate_filter": {
                "threshold_lev": NEAR_DUP_LEV_THRESHOLD,
                "threshold_token_set": NEAR_DUP_TSR_THRESHOLD,
                "normalization_lev": "lowercase + strip non-alphanumerics",
                "normalization_tsr": "lowercase only (preserve word boundaries)",
                "pairs_before_filter": stats["pairs_before_filter"],
                "pairs_filtered": stats["pairs_filtered"],
                "pairs_after_filter": stats["pairs_after_filter"],
            },
            "total_candidate_pairs_considered": stats["pairs_after_filter"],
            "top_10_gaps": ranked[:10],
            "elapsed_seconds": round(time.time() - t0, 3),
        }
        common.write_json_atomic(mp, meta)

        if traj_enabled:
            traj = compute_trajectory(
                all_pairs, domain, cutoff, prev_year, a, fusion_mode,
                sem_id_map, sem_norm, proj)
        else:
            traj = {}
        common.write_json_atomic(tp, traj)

        print(f"    alpha={a}: {len(ranked)} gaps, "
              f"{stats['pairs_filtered']} near-dupes filtered "
              f"(of {stats['pairs_before_filter']} shortlisted), "
              f"traj pairs={len(traj)} → {gp.name}")

        results[f"alpha{a_str}"] = {
            "gap_file": str(gp), "meta_file": str(mp), "traj_file": str(tp),
            "gap_count": len(ranked), "status": "built",
            "pairs_filtered": stats["pairs_filtered"],
        }

    # ── candidate pool for baselines (one pool per (domain, cutoff)) ──────
    cp = common.candidate_path(domain, cutoff)
    cp_meta = cp.with_name(cp.stem + "_meta.json")
    ref_alpha = float(alpha_arg) if alpha_arg is not None else 0.5
    if force or not cp.exists() or not cp_meta.exists():
        pool: list[dict] = []
        for (u, v, sf_u, sf_v, sc, mc) in candidate_channel.values():
            pool.append({
                "entity_a": u,
                "entity_b": v,
                "surface_form_a": sf_u,
                "surface_form_b": sf_v,
                "structural_score": round(sc, 6),
                "semantic_score": round(mc, 6),
                # Reference score uses the PRIMARY score fusion at ref_alpha.
                "fused_score": round(
                    ref_alpha * sc + (1.0 - ref_alpha) * mc, 6),
            })
        pool.sort(key=lambda x: -x["fused_score"])
        capped = pool[:CANDIDATE_CAP]
        common.write_json_atomic(cp, capped)
        common.write_json_atomic(cp_meta, {
            "domain": domain,
            "cutoff": cutoff,
            "reference_alpha": ref_alpha,
            "reference_fusion": "score",
            "fusion_mode_of_run": fusion_mode,
            "total_valid_pairs": len(pool),
            "cap": CANDIDATE_CAP,
            "capped": len(pool) > CANDIDATE_CAP,
            "written_pairs": len(capped),
            "note": "all valid no-edge, non-duplicate shortlisted pairs; "
                    "fused_score is the primary score-fusion value at "
                    "reference_alpha",
        })
        print(f"    candidate pool: {len(pool)} valid → {len(capped)} written "
              f"(cap={CANDIDATE_CAP}) → {cp.name}")
    else:
        print(f"    candidate pool cached: {cp.name}")

    return results


# ── main ───────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Component 5 Step 4 — cutoff-local fusion + FAISS gap ranking")
    parser.add_argument("--canonical-source", type=str, default=None,
                        help="root of cutoff views (preprocessing/output). "
                             "Sets COMP5_CANONICAL_SOURCE before any path helper.")
    parser.add_argument("--domain", type=str, choices=sorted(common.CUTOFFS),
                        help="restrict to one domain (default: both)")
    parser.add_argument("--cutoff", type=int,
                        help="restrict to one cutoff year (default: all cutoffs "
                             "for the domain; NOT an arbitrary year)")
    parser.add_argument("--force", action="store_true",
                        help="redo gaps even if JSON artifacts exist")
    parser.add_argument("--fusion-mode", type=str,
                        choices=["score", "padded", "concat_proj"],
                        default="score",
                        help="primary 'score' fusion (default), or legacy "
                             "'padded' / 'concat_proj' ablations")
    parser.add_argument("--alpha", type=float, default=None,
                        help="single alpha (default: all "
                             f"{list(common.ALPHAS)})")
    args = parser.parse_args()

    # Set the cutoff-source env BEFORE any common path helper is called.
    if args.canonical_source:
        os.environ["COMP5_CANONICAL_SOURCE"] = args.canonical_source
    src = common.require_cutoff_mode()
    print(f"  Cutoff source: {src}")
    print(f"  Fusion mode: {args.fusion_mode}")

    tracemalloc.start()
    t_start = time.time()
    np.random.seed(SEED)
    (common.output_dir() / "gaps").mkdir(parents=True, exist_ok=True)

    domains = [args.domain] if args.domain else sorted(common.CUTOFFS)
    total_gaps = 0
    for domain in domains:
        cutoffs = ([args.cutoff] if args.cutoff is not None
                   else list(common.CUTOFFS[domain]))
        for cutoff in cutoffs:
            results = process_view(
                domain, int(cutoff), args.fusion_mode, args.alpha, args.force)
            for v in results.values():
                total_gaps += v.get("gap_count", 0)

    elapsed = time.time() - t_start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"\n{'=' * 60}\n  Done. total gaps={total_gaps:,}, "
          f"time={elapsed:.1f}s, peak={peak / 1024 / 1024:.1f} MiB, "
          f"fusion_mode={args.fusion_mode}")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
