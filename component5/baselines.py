#!/usr/bin/env python3
"""Shared baseline rankers and the strict-hit scorer for Component 5.

Design rules (reviewer C5):

* Every ranker here draws from its OWN no-edge + near-duplicate-filtered
  candidate pool produced by ``04_fuse_and_rank.py`` (``common.candidate_path``).
  No ranker and no comparator cell is ever taken from another setting's top-75.
* Each public baseline takes ``(domain, cutoff, candidate_pairs, view)`` and
  returns its own top-``common.TOP_K_EVAL`` list of pair dicts.
* Hit definitions live ONLY in ``evaluation.validation_common``.  This module
  hosts the single ``score_pairs`` implementation shared by ``05_evaluate.py``
  and ``eval_all.py`` so the reported strict/lenient rates are comparable.

No model code lives here.  Runtime is CPU-only; no torch/transformers needed.
"""
from __future__ import annotations

import pickle
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping

# ── imports ─────────────────────────────────────────────────────────────────
# Work both as ``python3 component5/<script>.py`` (script dir on sys.path) and
# as a package import from the project root.
HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
for _p in (str(PROJECT_ROOT), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import common  # noqa: E402
from evaluation import validation_common as vc  # noqa: E402

TOP_K = common.TOP_K_EVAL
MIN_COOC_PAPERS = 3          # reviewer C5: prune entities with <3 pre-cutoff papers


# ── pool loading ────────────────────────────────────────────────────────────

def load_candidate_pool(domain: str, cutoff: int) -> list[dict]:
    """Load the single shared no-edge + near-duplicate-filtered candidate pool."""
    path = common.candidate_path(domain, cutoff)
    if not path.exists():
        raise FileNotFoundError(
            f"Candidate pool missing: {path}\n"
            "Run 04_fuse_and_rank.py --canonical-source ... first.")
    data = common.load_json(path)
    if not isinstance(data, list):
        raise ValueError(f"Candidate pool must be a JSON list: {path}")
    return data


def load_gap_pool(domain: str, cutoff: int, alpha: float) -> list[dict]:
    """Load one setting's own ranked gap file (already sorted by 04)."""
    path = common.gap_path(domain, cutoff, alpha)
    if not path.exists():
        raise FileNotFoundError(
            f"Gap file missing: {path}\n"
            "Run 04_fuse_and_rank.py --canonical-source ... first.")
    data = common.load_json(path)
    if not isinstance(data, list):
        raise ValueError(f"Gap file must be a JSON list: {path}")
    return data


def trajectory_pairs(domain: str, cutoff: int, alpha: float = 0.0,
                     top_k: int = TOP_K) -> list[dict]:
    """Trajectory ablation row (kept separate from the alpha sweep).

    score = fused_score * max(0, fused_score - score_at_cutoff_minus_1),
    re-ranked to top_k using the previous-cutoff scores in ``traj_path``.
    """
    gaps = load_gap_pool(domain, cutoff, alpha)
    tpath = common.traj_path(domain, cutoff, alpha)
    if not tpath.exists():
        raise FileNotFoundError(
            f"Trajectory scores missing: {tpath}\n"
            "Run 04_fuse_and_rank.py --canonical-source ... first.")
    prev = common.load_json(tpath)
    if not isinstance(prev, dict):
        raise ValueError(f"Trajectory file must be a JSON object: {tpath}")

    scored: list[dict] = []
    dropped = 0
    for g in gaps:
        u, v = _pair(g)
        fused = float(g.get("fused_score", 0.0))
        key = common.pair_key(u, v)
        if key not in prev:
            dropped += 1
            continue
        row = dict(g)
        row["prev_score"] = float(prev[key])
        row["trajectory_score"] = fused * max(0.0, fused - row["prev_score"])
        row["setting"] = "trajectory"
        scored.append(row)
    if not scored:
        raise ValueError(
            f"No trajectory pairs with a previous score for {domain} {cutoff} "
            f"alpha={alpha} (dropped {dropped} of {len(gaps)}); check {tpath}")
    scored.sort(key=lambda r: (-r["trajectory_score"],
                               common.pair_key(*_pair(r))))
    return scored[:top_k]


# ── small internal helpers ──────────────────────────────────────────────────

def _pair(g: Mapping[str, Any]) -> tuple[str, str]:
    return str(g.get("entity_a", "")), str(g.get("entity_b", ""))


def _ranked(pairs: Iterable[Mapping[str, Any]], score_key: str,
            top_k: int, name: str) -> list[dict]:
    """Deterministic descending rank by ``score_key`` (pair_key tie-break)."""
    items: list[dict] = []
    for g in pairs:
        row = dict(g)
        row["rank_score"] = float(row.get(score_key, 0.0))
        row["setting"] = name
        items.append(row)
    items.sort(key=lambda r: (-r["rank_score"], common.pair_key(*_pair(r))))
    return items[:top_k]


# ── baseline rankers (all draw from the shared candidate pool) ──────────────

def token_overlap_baseline(domain: str, cutoff: int,
                           candidate_pairs: Iterable[Mapping[str, Any]],
                           view: Any, top_k: int = TOP_K) -> list[dict]:
    """Lexical control: Jaccard of >=4-char surface tokens of the two entities."""
    surface = vc.build_surface_map(view.entities)
    scored: list[dict] = []
    for g in candidate_pairs:
        u, v = _pair(g)
        a, b = surface.get(u, set()), surface.get(v, set())
        union = a | b
        jac = len(a & b) / len(union) if union else 0.0
        row = dict(g)
        row["token_jaccard"] = round(jac, 6)
        scored.append(row)
    return _ranked(scored, "token_jaccard", top_k, "token_overlap")


def cooccurrence_baseline(domain: str, cutoff: int,
                          candidate_pairs: Iterable[Mapping[str, Any]],
                          view: Any, top_k: int = TOP_K,
                          min_papers: int = MIN_COOC_PAPERS) -> list[dict]:
    """Count pre-cutoff TRAIN papers from which both canonical IDs were
    extracted; entities with fewer than ``min_papers`` train papers are pruned.
    """
    # build_paper_entity_index expects ENTITY records (each carries
    # canonical_id + paper_id), not paper/text records from extracted.json.
    paper_entities = vc.build_paper_entity_index(view.entities)
    papers_by_cid: dict[str, set[str]] = {}
    for pid, ents in paper_entities.items():
        for cid in ents:
            papers_by_cid.setdefault(cid, set()).add(pid)

    scored: list[dict] = []
    for g in candidate_pairs:
        u, v = _pair(g)
        if len(papers_by_cid.get(u, ())) < min_papers:
            continue
        if len(papers_by_cid.get(v, ())) < min_papers:
            continue
        n = len(papers_by_cid[u] & papers_by_cid[v])
        row = dict(g)
        row["cooccurrence_score"] = n
        scored.append(row)
    return _ranked(scored, "cooccurrence_score", top_k, "cooccurrence")


def embedding_only_baseline(domain: str, cutoff: int,
                            candidate_pairs: Iterable[Mapping[str, Any]],
                            view: Any, top_k: int = TOP_K) -> list[dict]:
    """Named ranker for the semantic (alpha=0) channel, drawn from the shared
    candidate pool.  ``fused_score`` in that pool is the alpha=0 score written
    by 04; using the pool (not the alpha=0 gap list) keeps its provenance clean.
    """
    return _ranked(candidate_pairs, "fused_score", top_k, "embedding_only")


def temporal_link_prediction_baseline(
    domain: str, cutoff: int,
    candidate_pairs: Iterable[Mapping[str, Any]],
    view: Any, top_k: int = TOP_K,
) -> list[dict]:
    """Jaccard of neighbours in the cutoff's cumulative graph slice G(cutoff)."""
    path = common.slice_path(domain, cutoff, cutoff)
    if not path.exists():
        raise FileNotFoundError(
            f"Cumulative slice for temporal link prediction missing: {path}\n"
            "Run 01_build_slices.py --canonical-source ... first.")
    with open(path, "rb") as fh:
        graph = pickle.load(fh)

    cache: dict[str, set[str]] = {}

    def neighbours(cid: str) -> set[str]:
        if cid not in cache:
            if graph.has_node(cid):
                out = set(graph.neighbors(cid))  # successors (DiGraph/MultiDiGraph)
                if hasattr(graph, "predecessors"):
                    out |= set(graph.predecessors(cid))  # incoming edges too
                cache[cid] = out
            else:
                cache[cid] = set()
        return cache[cid]

    scored: list[dict] = []
    for g in candidate_pairs:
        u, v = _pair(g)
        a, b = neighbours(u), neighbours(v)
        union = a | b
        jac = len(a & b) / len(union) if union else 0.0
        row = dict(g)
        row["tlp_score"] = round(jac, 6)
        scored.append(row)
    return _ranked(scored, "tlp_score", top_k, "temporal_link_prediction")


def random_baseline(domain: str, cutoff: int,
                    candidate_pairs: Iterable[Mapping[str, Any]],
                    view: Any, seeds: Iterable[int] | None = None,
                    top_k: int = TOP_K) -> dict[int, list[dict]]:
    """One independent top-k random draw per seed from the shared pool.

    Returns ``{seed: top_k_pairs}``.  Default seeds are the >=10 frozen seeds
    in ``common.RANDOM_SEEDS``; passing fewer than 10 is rejected so the
    reviewer's seed-count requirement cannot be silently weakened.
    """
    seeds_tuple = tuple(seeds) if seeds is not None else common.RANDOM_SEEDS
    if len(seeds_tuple) < 10:
        raise ValueError(
            f"random_baseline requires >=10 seeds (reviewer C5), got {len(seeds_tuple)}")
    base = list(candidate_pairs)
    pools: dict[int, list[dict]] = {}
    for seed in seeds_tuple:
        draw = [dict(g) for g in base]
        random.Random(seed).shuffle(draw)
        for row in draw[:top_k]:
            row["setting"] = "random_baseline"
            row["seed"] = seed
        pools[seed] = draw[:top_k]
    return pools


# Friendly aliases used in earlier planning notes.
lexical_baseline = token_overlap_baseline
cooc_baseline = cooccurrence_baseline
embedding_baseline = embedding_only_baseline
tlp_baseline = temporal_link_prediction_baseline
random_baseline_pools = random_baseline


# ── holdout indices + single scorer (shared by 05 and eval_all) ─────────────

def build_indices(view: Any) -> dict[str, Any]:
    """Build the post-cutoff holdout indices once per (domain, cutoff) view.

    Train entities supply surface tokens; test records supply the mapped
    canonical IDs / typed relations for strict hits.  All index construction is
    delegated to ``validation_common``.
    """
    test_entities = view.test_records("entities")
    test_extracted = view.test_records("extracted")
    try:
        test_relations = view.test_records("relations")
    except FileNotFoundError:
        test_relations = []
    return {
        "surface_map": vc.build_surface_map(view.entities),
        "paper_tokens": vc.build_paper_token_index(test_extracted),
        "paper_entities": vc.build_paper_entity_index(test_entities),
        "paper_relations": (vc.build_paper_relation_index(test_relations, test_entities)
                            if test_relations else {}),
        "has_relations": bool(test_relations),
    }


def score_pairs(pairs: Iterable[Mapping[str, Any]],
                indices: Mapping[str, Any]) -> dict[str, Any]:
    """Score one setting's pairs with strict as PRIMARY and Wilson 95% CIs.

    ``pairs`` must already be that setting's own top-75; this function never
    reaches into another setting's pool.  Hit definitions come solely from
    ``validation_common`` (no inline copies).
    """
    rows: list[dict] = []
    for g in pairs:
        u, v = _pair(g)
        row = dict(g)
        row["entity_a"], row["entity_b"] = u, v
        row["hit_lenient"] = bool(vc.lenient_hit(
            u, v, indices["paper_tokens"], indices["surface_map"]))
        row["hit_strict"] = bool(vc.strict_hit(u, v, indices["paper_entities"]))
        row["hit_strict_rel"] = (
            bool(vc.strict_rel_hit(u, v, indices["paper_relations"]))
            if indices.get("has_relations") else None
        )
        # Backward-compatible alias: the old evaluator's "materialized" flag
        # meant lenient token co-mention, not strict extraction.
        row["materialized_post_cutoff"] = row["hit_lenient"]
        rows.append(row)

    n = len(rows)
    ns = sum(r["hit_strict"] for r in rows)
    nl = sum(r["hit_lenient"] for r in rows)
    s_lo, s_hi = vc.wilson_ci(ns, n)
    l_lo, l_hi = vc.wilson_ci(nl, n)
    has_rel = bool(indices.get("has_relations"))
    nr = (sum(1 for r in rows if r["hit_strict_rel"]) if has_rel else None)
    r_lo, r_hi = 0.0, 0.0
    if nr is not None:
        r_lo, r_hi = vc.wilson_ci(nr, n)

    rel_rate: float | None = None
    rel_ci: list[float] | None = None
    if nr is not None:
        rel_rate = round(nr / n, 4) if n else 0.0
        rel_ci = [round(r_lo, 4), round(r_hi, 4)]

    return {
        "n": n,
        "candidate_gaps_scored": n,
        "hits": ns,
        "misses": n - ns,
        "hit_rate": round(ns / n, 4) if n else 0.0,
        "ci95": [round(s_lo, 4), round(s_hi, 4)],
        "lenient_hits": nl,
        "lenient_hit_rate": round(nl / n, 4) if n else 0.0,
        "ci95_lenient": [round(l_lo, 4), round(l_hi, 4)],
        "strict_rel_hits": nr,
        "strict_rel_hit_rate": rel_rate,
        "ci95_strict_rel": rel_ci,
        "scored_pairs": rows,
    }


def aggregate_random(per_seed_scores: Mapping[int, Mapping[str, Any]]) -> dict[str, Any]:
    """Pool the >=10 independent random draws into one reported row.

    Per-seed rates are preserved.  The pooled Wilson CI treats the draws as
    independent binomial observations (an approximation, noted in the report).
    """
    scores = list(per_seed_scores.values())
    if not scores:
        raise ValueError("aggregate_random needs at least one seed score")
    n_total = sum(int(r["n"]) for r in scores)
    hits_total = sum(int(r["hits"]) for r in scores)
    lenient_total = sum(int(r["lenient_hits"]) for r in scores)
    lo, hi = vc.wilson_ci(hits_total, n_total)
    l_lo, l_hi = vc.wilson_ci(lenient_total, n_total)
    return {
        "n": n_total,
        "candidate_gaps_scored": n_total,
        "hits": hits_total,
        "misses": n_total - hits_total,
        "hit_rate": round(hits_total / n_total, 4) if n_total else 0.0,
        "ci95": [round(lo, 4), round(hi, 4)],
        "lenient_hits": lenient_total,
        "lenient_hit_rate": round(lenient_total / n_total, 4) if n_total else 0.0,
        "ci95_lenient": [round(l_lo, 4), round(l_hi, 4)],
        "strict_rel_hits": None,
        "strict_rel_hit_rate": None,
        "ci95_strict_rel": None,
        "per_seed_hit_rates": [float(r["hit_rate"]) for r in scores],
        "seeds": list(per_seed_scores.keys()),
        "scored_pairs": [],  # randomized pools are not a single matched top-75
    }
