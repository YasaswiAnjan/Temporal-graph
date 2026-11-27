"""Contribution 3 — leakage-free retrospective gap validation.

Scores candidate research gaps using ONLY papers with year <= cutoff
(cutoff-local Component 2 train views), then checks how many of them
reappear in the untouched post-cutoff holdout (test views).

Primary hit definition is STRICT: both canonical IDs were extracted from the
same post-cutoff paper. Lenient token overlap (paper Eq. 18) and strict-rel
(a typed relation in a later paper) are reported as secondary metrics.

Two explicit scoring modes:
  cooccurrence (default)  candidate pairs = pre-cutoff co-occurrences that are
                          unconnected in the cumulative graph G(cutoff)
  embedding (opt-in)      rank_gaps() on SPECTER2/Node2Vec CSVs; requires a
                          provenance check against the active corpus

Legacy whole-corpus mode is available via --source whole for before/after
comparison, and is explicitly flagged as leaky in its report.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

COMPONENT3_DIR = Path(__file__).resolve().parent
SCAM_ROOT = COMPONENT3_DIR.parent
sys.path.insert(0, str(SCAM_ROOT))                 # evaluation/
sys.path.insert(0, str(SCAM_ROOT / "dashboard"))  # config, data_loader, gap_engine

import config  # noqa: E402
from evaluation.validation_common import (  # noqa: E402
    build_paper_entity_index, build_paper_relation_index, build_paper_token_index,
    build_surface_map, lenient_hit, strict_hit, strict_rel_hit, wilson_ci,
)

COMP2_OUT = SCAM_ROOT / "component2_entity_relation_extraction" / "output"
CUTOFF_VIEWS = SCAM_ROOT / "preprocessing" / "output"
COMP3_OUT = COMPONENT3_DIR / "output"
COMP3_OUT.mkdir(parents=True, exist_ok=True)

CUTOFFS = {"NLP": (2021, 2022, 2023), "COVID": (2020, 2021, 2022)}
DEFAULT_TOP_K = 75  # TOP_K_EVAL in the paper; n for the Wilson interval


def short_name(domain_key: str) -> str:
    return "COVID" if domain_key.split()[0].lower().startswith("covid") else "NLP"


def _read_json(path: Path):
    return json.loads(path.read_text())


def _safe_int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


# ── data loading ─────────────────────────────────────────────────────────

def load_data(domain_key: str, cutoff: int, source: str = "cutoff") -> dict:
    """Return train/test entity, relation and paper records for one cutoff.

    source='cutoff'  : C1 cutoff-local views (leak-free, train-derived IDs)
    source='whole'   : whole-corpus C2 output, split by year (legacy, leaky)
    """
    short = short_name(domain_key)
    if source == "cutoff":
        if cutoff not in CUTOFFS[short]:
            raise ValueError(f"{short} cutoff must be one of {CUTOFFS[short]}, got {cutoff}")
        base = CUTOFF_VIEWS / f"{short}_{cutoff}"
        train_dir, test_dir = Path(str(base) + "_train"), Path(str(base) + "_test")
        required = [train_dir / f"{short}_{name}.json" for name in
                    ("entities", "relations", "extracted")] + [
                    test_dir / f"{short}_{name}.json" for name in
                    ("entities", "relations", "extracted")]
        missing = [str(p) for p in required if not p.exists()]
        if missing:
            raise FileNotFoundError("Missing cutoff view files: " + ", ".join(missing))
        crosswalk_path = train_dir / f"{short}_canonical_crosswalk.json"
        manifest_path = train_dir / "manifest.json"
        return {
            "train_entities": _read_json(train_dir / f"{short}_entities.json"),
            "train_relations": _read_json(train_dir / f"{short}_relations.json"),
            "train_extracted": _read_json(train_dir / f"{short}_extracted.json"),
            "test_entities": _read_json(test_dir / f"{short}_entities.json"),
            "test_relations": _read_json(test_dir / f"{short}_relations.json"),
            "test_extracted": _read_json(test_dir / f"{short}_extracted.json"),
            "crosswalk": _read_json(crosswalk_path) if crosswalk_path.exists() else {},
            "manifest": _read_json(manifest_path) if manifest_path.exists() else {},
            "source": "cutoff_local_views",
            "leakage_free": True,
            "source_mtime": max(p.stat().st_mtime for p in required + [crosswalk_path]),
        }

    paths = {name: COMP2_OUT / f"{short}_{name}.json" for name in
             ("entities", "relations", "extracted")}
    missing = [str(p) for p in paths.values() if not p.exists()]
    if missing:
        raise FileNotFoundError("Missing Component 2 files: " + ", ".join(missing))
    split = {}
    for name, path in paths.items():
        records = _read_json(path)
        split[f"train_{name}"] = [r for r in records if _safe_int(r.get("year")) <= cutoff]
        split[f"test_{name}"] = [r for r in records if _safe_int(r.get("year")) > cutoff]
    split.update({"crosswalk": {}, "manifest": {}, "source": "whole_corpus_legacy",
                  "leakage_free": False,
                  "source_mtime": max(p.stat().st_mtime for p in paths.values())})
    return split


def _relation_edges(relations, eid_to_canon, cutoff, keep):
    """Canonical pairs linked by a typed relation in G(cutoff)."""
    edges = set()
    for rel in relations:
        if _safe_int(rel.get("year")) > cutoff:
            continue
        u = eid_to_canon.get(rel.get("source_entity_id", ""))
        v = eid_to_canon.get(rel.get("target_entity_id", ""))
        if u and v and u != v and u in keep and v in keep:
            edges.add((u, v) if u < v else (v, u))
    return edges


def _cooccurrence_candidates(data: dict, cutoff: int, top_k: int, min_papers: int) -> list[dict]:
    train_ents = data["train_entities"]
    eid_to_canon = {e.get("entity_id", ""): e.get("canonical_id", "")
                    for e in train_ents if e.get("canonical_id")}
    counts = defaultdict(set)
    for e in train_ents:
        canon = e.get("canonical_id")
        if canon:
            counts[canon].add(str(e.get("paper_id", "")))
    keep = {c for c, papers in counts.items() if len(papers) >= min_papers}
    edges = _relation_edges(data["train_relations"], eid_to_canon, cutoff, keep)

    # Co-mention comes from extracted entities in a paper, NOT from typed
    # relations: a gap is a pair mentioned together but never connected by a
    # relation in the cumulative graph G(cutoff).
    paper_ents = defaultdict(set)
    paper_year = {}
    for e in train_ents:
        canon = e.get("canonical_id")
        if canon not in keep:
            continue
        pid = str(e.get("paper_id", ""))
        paper_ents[pid].add(canon)
        y = _safe_int(e.get("year"))
        if pid not in paper_year or y < paper_year[pid]:
            paper_year[pid] = y

    pair_papers = defaultdict(list)
    first_year = {}
    for pid, ents in paper_ents.items():
        ents_sorted = sorted(ents)
        for i, u in enumerate(ents_sorted):
            for v in ents_sorted[i + 1:]:
                pair = (u, v)
                pair_papers[pair].append(pid)
                y = paper_year.get(pid, 0)
                if pair not in first_year or y < first_year[pair]:
                    first_year[pair] = y

    crosswalk = data["crosswalk"]

    def label(node):
        info = crosswalk.get(node, {})
        return info.get("surface_form", node) if isinstance(info, dict) else node

    candidates = []
    for pair, papers in pair_papers.items():
        if pair in edges:
            continue  # already linked by a typed relation before/at cutoff
        candidates.append({
            "u": pair[0], "v": pair[1], "u_label": label(pair[0]), "v_label": label(pair[1]),
            "pre_cutoff_cooccurrences": len(papers),
            "year_first_seen": first_year.get(pair, 0),
            "rank_score": len(papers),
        })
    candidates.sort(key=lambda c: (-c["rank_score"], c["year_first_seen"], c["u"], c["v"]))
    return candidates[:top_k]


def _embedding_candidates(domain_key: str, data: dict, cutoff: int, top_k: int,
                          alpha: float, allow_stale: bool) -> tuple[list[dict], dict]:
    """Ranked gaps from SPECTER2/Node2Vec CSVs, with a provenance guard."""
    import datetime
    import pandas as pd
    import networkx as nx
    from gap_engine import rank_gaps as ge_rank_gaps
    import data_loader as dl

    # Use the C5 artifacts for THIS cutoff: their canonical IDs are the exact
    # namespace of the cutoff-local train view (the whole-corpus CSVs are not).
    emb = dl.load_entity_embeddings(domain_key, cutoff=cutoff)
    years = (cutoff, cutoff - 1)
    if any(y not in emb.get(ch, {}) for ch in ("node2vec", "specter2") for y in years):
        raise RuntimeError(
            f"Embedding mode needs node2vec+specter2 CSVs for {years[0]} and {years[1]}; "
            "regenerate dashboard/exports first.")

    short = domain_key.split()[0].lower()
    files = ([config.EXPORT_DIR / f"node2vec_{short}_cutoff{cutoff}_{y}.csv"
              for y in years]
             + [config.EXPORT_DIR / f"specter2_{short}_cutoff{cutoff}.csv"])
    csv_mtimes = [p.stat().st_mtime for p in files]
    newest_csv = max(csv_mtimes)
    source_mtime = data["source_mtime"]
    stamp = lambda t: datetime.datetime.fromtimestamp(t).isoformat(timespec="seconds")

    train_canon = {e.get("canonical_id") for e in data["train_entities"] if e.get("canonical_id")}
    csv_ids = set(emb["node2vec"][cutoff].index) | set(emb["specter2"][cutoff].index)
    overlap = len(csv_ids & train_canon) / len(csv_ids) if csv_ids else 0.0
    mtime_ok = newest_csv >= source_mtime
    provenance = {
        "embedding_ids": len(csv_ids), "cutoff_train_ids": len(train_canon),
        "id_overlap_fraction": round(overlap, 4),
        "newest_csv_mtime": stamp(newest_csv),
        "active_view_mtime": stamp(source_mtime),
        "mtime_check_passed": mtime_ok,
        "note": "Canonical ID namespaces are reused across corpora, so ID overlap alone "
                "cannot detect stale exports; file timestamps are the provenance check.",
    }
    if not mtime_ok and not allow_stale:
        raise RuntimeError(
            f"Embedding CSVs are older ({provenance['newest_csv_mtime']}) than the active "
            f"C2/cutoff views ({provenance['active_view_mtime']}) — stale corpus. "
            "Regenerate dashboard exports, or pass --allow-stale-embeddings to score "
            "explicitly as legacy.")
    if overlap < 0.5 and not allow_stale:
        raise RuntimeError(
            f"Embedding CSVs overlap only {overlap:.1%} of cutoff-train IDs; "
            "regenerate exports or pass --allow-stale-embeddings.")

    eid_to_canon = {e.get("entity_id", ""): e.get("canonical_id", "")
                    for e in data["train_entities"] if e.get("canonical_id")}
    graph = nx.Graph()
    graph.add_nodes_from(train_canon)
    for rel in data["train_relations"]:
        if _safe_int(rel.get("year")) > cutoff:
            continue
        u = eid_to_canon.get(rel.get("source_entity_id", ""))
        v = eid_to_canon.get(rel.get("target_entity_id", ""))
        if u and v:
            graph.add_edge(u, v)

    ranked, checked = ge_rank_gaps(
        emb, {cutoff: graph}, pd.DataFrame(),
        alpha=alpha, t=cutoff, t1=cutoff - 1, top_k=top_k * 6,
        sample_n=400, seed=42)
    if ranked.empty:
        return [], {**provenance, "candidates_checked": checked}

    crosswalk = data["crosswalk"]

    def label(node):
        info = crosswalk.get(node, {})
        return info.get("surface_form", node) if isinstance(info, dict) else node

    per_entity = defaultdict(int)
    out = []
    for row in ranked.to_dict("records"):
        if per_entity[row["u"]] >= 2 or per_entity[row["v"]] >= 2:
            continue  # diversity cap: at most 2 pairs per entity (reviewer C2)
        per_entity[row["u"]] += 1
        per_entity[row["v"]] += 1
        out.append({
            "u": row["u"], "v": row["v"],
            "u_label": label(row["u"]), "v_label": label(row["v"]),
            "pre_cutoff_cooccurrences": 0, "year_first_seen": 0,
            "gap_score": row.get("gap_score", 0), "sim_t": row.get("sim_t", 0),
            "delta_sim": row.get("delta_sim", 0), "rank_score": row.get("priority", 0),
            "ranking_path": "dashboard_gap_engine_trajectory_score",
        })
        if len(out) >= top_k:
            break
    return out, {**provenance, "candidates_checked": checked}


# ── validation ───────────────────────────────────────────────────────────

def validate_with_real_data(domain_key: str, cutoff: int = config.VALIDATION_CUTOFF,
                            top_k: int = DEFAULT_TOP_K, alpha: float = 0.0,
                            min_papers_per_entity: int = 3,
                            out_dir: Path = COMP3_OUT,
                            source: str = "cutoff", scoring: str = "cooccurrence",
                            allow_stale_embeddings: bool = False) -> dict:
    """Run one (domain, cutoff) validation and write JSON + Markdown reports."""
    t0 = time.time()
    if scoring not in ("cooccurrence", "embedding"):
        raise ValueError("scoring must be 'cooccurrence' or 'embedding'")
    if source not in ("cutoff", "whole"):
        raise ValueError("source must be 'cutoff' or 'whole'")

    data = load_data(domain_key, cutoff, source)
    if scoring == "cooccurrence":
        candidates = _cooccurrence_candidates(data, cutoff, top_k, min_papers_per_entity)
        provenance = {"candidate_pool_relations": len(data["train_relations"])}
    else:
        candidates, provenance = _embedding_candidates(
            domain_key, data, cutoff, top_k, alpha, allow_stale_embeddings)
    if not candidates:
        return {"status": "skipped", "provenance": provenance,
                "reason": f"No candidate gaps at cutoff {cutoff} ({domain_key})."}

    # Holdout indices — only post-cutoff papers, mapped to train canonical IDs.
    paper_tokens = build_paper_token_index(data["test_extracted"])
    paper_entities = build_paper_entity_index(data["test_entities"])
    paper_relations = build_paper_relation_index(data["test_relations"], data["test_entities"])
    surface_map = build_surface_map(data["train_entities"])

    records = []
    for cand in candidates:
        u, v = cand["u"], cand["v"]
        rec = dict(cand)
        rec["hit_strict"] = strict_hit(u, v, paper_entities)
        rec["hit_strict_rel"] = strict_rel_hit(u, v, paper_relations)
        rec["hit_lenient"] = lenient_hit(u, v, paper_tokens, surface_map)
        rec["materialized_post_cutoff"] = rec["hit_strict"]
        records.append(rec)

    def rate(flag):
        hits = [r for r in records if r[flag]]
        lo, hi = wilson_ci(len(hits), len(records))
        return hits, {"hits": len(hits), "misses": len(records) - len(hits),
                      "hit_rate": round(len(hits) / len(records), 4),
                      "ci95": [round(lo, 4), round(hi, 4)]}

    strict, stats_strict = rate("hit_strict")
    _, stats_rel = rate("hit_strict_rel")
    _, stats_lenient = rate("hit_lenient")

    train_papers = data["train_extracted"]
    test_papers = data["test_extracted"]
    mapped = sum(1 for e in data["test_entities"]
                 if e.get("canonical_id") and e.get("mapped_in_train") is not False)
    coverage = round(mapped / len(data["test_entities"]), 4) if data["test_entities"] else 0.0

    report = {
        "domain": domain_key,
        "cutoff_year": cutoff,
        "post_cutoff_range": f"{cutoff + 1}–{config.T_LATEST}",
        "data_source": data["source"],
        "leakage_free": data["leakage_free"],
        "scoring_method": scoring,
        "hit_definition_primary": "strict (both canonical IDs extracted from one post-cutoff paper)",
        "secondary_hit_definitions": ["strict_rel (typed relation)", "lenient (Eq. 18 token overlap)"],
        "lenient_text_source": "title only (cutoff views omit abstracts)",
        "alpha": alpha,
        "alpha_note": "reserved; used only by embedding scoring",
        "top_k_requested": top_k,
        "n_evaluated": len(records),
        "entities_considered": len({e.get("canonical_id") for e in data["train_entities"] if e.get("canonical_id")}),
        "relations_considered": len(data["train_relations"]),
        "papers_total": len(train_papers) + len(test_papers),
        "papers_pre_cutoff": len(train_papers),
        "papers_post_cutoff": len(test_papers),
        "test_entity_mapping_coverage": coverage,
        "provenance": provenance,
        "candidate_gaps_scored": len(records),
        "hits": stats_strict["hits"],
        "misses": stats_strict["misses"],
        "hit_rate": stats_strict["hit_rate"],
        "ci95": stats_strict["ci95"],
        "strict": stats_strict,
        "strict_rel": stats_rel,
        "lenient": stats_lenient,
        "elapsed_seconds": round(time.time() - t0, 2),
        "top_hits": strict[:top_k],
        "top_misses": [r for r in records if not r["hit_strict"]][:top_k],
        "status": "ok",
    }
    if data.get("manifest"):
        report["source_manifest_leak_checks"] = data["manifest"].get("leak_checks", {})

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    short = short_name(domain_key)
    stem = f"validation_{short}_cutoff{cutoff}"
    (out_dir / f"{stem}.json").write_text(json.dumps(report, indent=2, default=str))
    _write_summary(report, out_dir / f"{stem}.md")
    return report


def _write_summary(report: dict, path: Path) -> None:
    def pct(block):
        return f"{block['hit_rate']:.2%} [{block['ci95'][0]:.2%}, {block['ci95'][1]:.2%}]"
    lines = [
        f"# Component 3 — Retrospective Validation: {report['domain']}",
        "",
        f"**Cutoff year:** {report['cutoff_year']}  ",
        f"**Post-cutoff window:** {report['post_cutoff_range']}  ",
        f"**Data source:** `{report['data_source']}` "
        f"({'leakage-free' if report['leakage_free'] else 'LEGACY / leaky'})  ",
        f"**Scoring:** `{report['scoring_method']}`  ",
        "",
        "## Dataset",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Entities considered (cutoff train) | {report['entities_considered']:,} |",
        f"| Relations considered (cutoff train) | {report['relations_considered']:,} |",
        f"| Papers total | {report['papers_total']:,} |",
        f"| Papers pre-cutoff (≤{report['cutoff_year']}) | {report['papers_pre_cutoff']:,} |",
        f"| Papers post-cutoff (>{report['cutoff_year']}) | {report['papers_post_cutoff']:,} |",
        f"| Test entities mapped to train IDs | {report['test_entity_mapping_coverage']:.2%} |",
        "",
        f"## Results (n = {report['n_evaluated']}, Wilson 95% CI)",
        "",
        "| Hit definition | Hits / n | Hit rate [95% CI] |",
        "|---|---:|---|",
        f"| **Strict (primary)** | {report['strict']['hits']}/{report['n_evaluated']} | "
        f"**{pct(report['strict'])}** |",
        f"| Strict-rel (typed relation) | {report['strict_rel']['hits']}/{report['n_evaluated']} | "
        f"{pct(report['strict_rel'])} |",
        f"| Lenient (Eq. 18 tokens) | {report['lenient']['hits']}/{report['n_evaluated']} | "
        f"{pct(report['lenient'])} |",
        "",
        f"Wall-clock: {report['elapsed_seconds']} s  ",
        f"Note: {report['lenient_text_source']}.",
        "",
    ]
    for heading, key in (("Top strict hits (reappeared post-cutoff)", "top_hits"),
                         ("Top strict misses", "top_misses")):
        lines += [f"## {heading}", ""]
        items = report[key]
        if not items:
            lines += ["_None._", ""]
        for i, h in enumerate(items[:10], 1):
            score = h.get("gap_score", h.get("rank_score", 0))
            lines += [
                f"{i}. **{h.get('u_label', h['u'])}** ⟷ **{h.get('v_label', h['v'])}** "
                f"(`{h['u']}` / `{h['v']}`) · score={score:.4f}",
                f"   - strict={h['hit_strict']} · strict_rel={h['hit_strict_rel']} · "
                f"lenient={h['hit_lenient']} · pre-cutoff co-occurrences="
                f"{h.get('pre_cutoff_cooccurrences', 0)}",
                "",
            ]
    path.write_text("\n".join(lines))


# ── CLI ──────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Component 3 — retrospective gap validation.")
    parser.add_argument("--domain", choices=list(config.DOMAINS),
                        default=list(config.DOMAINS)[0])
    parser.add_argument("--cutoff", type=int, default=config.VALIDATION_CUTOFF,
                        help="Cutoff year; NLP {2021,2022,2023}, COVID {2020,2021,2022}.")
    parser.add_argument("--top_k", type=int, default=DEFAULT_TOP_K,
                        help="Number of gaps evaluated (n for the Wilson CI).")
    parser.add_argument("--alpha", type=float, default=0.0,
                        help="Fusion weight; only used in embedding mode.")
    parser.add_argument("--min_papers", type=int, default=3)
    parser.add_argument("--output", type=Path, default=COMP3_OUT)
    parser.add_argument("--source", choices=("cutoff", "whole"), default="cutoff",
                        help="cutoff = C1 train/test views (default); whole = legacy whole-corpus.")
    parser.add_argument("--scoring", choices=("cooccurrence", "embedding"),
                        default="cooccurrence")
    parser.add_argument("--allow-stale-embeddings", action="store_true",
                        help="Override the embedding provenance guard (legacy comparison only).")
    args = parser.parse_args()

    print(f"[{args.domain}] cutoff={args.cutoff} source={args.source} "
          f"scoring={args.scoring} top_k={args.top_k}")
    report = validate_with_real_data(
        args.domain, cutoff=args.cutoff, top_k=args.top_k, alpha=args.alpha,
        min_papers_per_entity=args.min_papers, out_dir=args.output,
        source=args.source, scoring=args.scoring,
        allow_stale_embeddings=args.allow_stale_embeddings)
    if report["status"] == "ok":
        print(f"  strict {report['strict']['hits']}/{report['n_evaluated']} = "
              f"{report['strict']['hit_rate']:.2%}, CI {report['ci95']}; "
              f"lenient {report['lenient']['hit_rate']:.2%}")
        print(f"  Reports: {args.output}/validation_{short_name(args.domain)}_cutoff{args.cutoff}.{{json,md}}")
    else:
        print(f"  skipped: {report['reason']}")


if __name__ == "__main__":
    main()
