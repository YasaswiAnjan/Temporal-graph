#!/usr/bin/env python3
"""Component 5 — Step 5: strict retrospective validation of ranked gaps.

Rewritten for reviewer C5.  The old evaluator used the lenient token
co-mention check as its only metric, drew its random baseline from the
alpha=0.5 *top-75*, reported no confidence intervals, and called alpha=0.5 the
headline.  This version:

  * uses ``evaluation.validation_common`` for ALL hit definitions (lenient is
    SECONDARY, strict is PRIMARY, strict-rel reported where test relations
    allow) and for Wilson 95% CIs — no inline copies;
  * loads the train view for surface tokens and the TEST view for mapped
    canonical IDs / typed relations (``--canonical-source``);
  * evaluates the five alpha gaps PLUS a separate trajectory-ablation row
    (score = fused * max(0, fused - previous), re-ranked top-75);
  * reports structural_only (alpha=1), semantic_only (alpha=0) and a random
    baseline with >=10 seeds drawn from its OWN candidate pool via
    ``baselines.py`` — never from another setting's top-75;
  * writes ``ablation_{domain}.json/.md`` and ``top_gaps_{domain}_latest.json``
    atomically, with the strict hit rate + CI in every table cell.

Runtime: CPU only, no torch/transformers/faiss needed (post-ranking eval).
"""
from __future__ import annotations

import argparse
import os
import random
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
for _p in (str(PROJECT_ROOT), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import common  # noqa: E402
import baselines  # noqa: E402

HEADLINE = "0.0"          # C9: alpha=0 is the headline setting
FUSION_CONTROL = "0.5"    # stays in the sweep as the fusion control
SETTING_ORDER = ([str(a) for a in common.ALPHAS]
                 + ["trajectory", "structural_only", "semantic_only",
                    "random_baseline"])

DISPLAY = {
    "0.0": "alpha=0 (semantic-only, HEADLINE)",
    "0.25": "alpha=0.25",
    "0.5": "alpha=0.5 (fusion control)",
    "0.75": "alpha=0.75",
    "1.0": "alpha=1 (structural-only)",
    "trajectory": "trajectory ablation (separate row)",
    "structural_only": "structural_only (alpha=1)",
    "semantic_only": "semantic_only (alpha=0)",
    "random_baseline": "random_baseline (>=10 seeds, own pool)",
}


# ── one (domain, cutoff) evaluation ─────────────────────────────────────────

def evaluate_domain_cutoff(domain: str, cutoff: int, view: Any) -> dict[str, dict]:
    """Return ``{setting_name: result}`` for one cutoff, strict hit primary."""
    t0 = time.time()
    indices = baselines.build_indices(view)
    n_papers = len(indices["paper_entities"])
    print(f"    Holdout: {n_papers} post-cutoff papers with mapped entities; "
          f"typed relations {'available' if indices['has_relations'] else 'unavailable'}")

    results: dict[str, dict] = {}

    # 1) the five alpha settings — each from its own gap file
    for alpha in common.ALPHAS:
        pairs = baselines.load_gap_pool(domain, cutoff, alpha)[:common.TOP_K_EVAL]
        if len(pairs) < common.TOP_K_EVAL:
            print(f"    [WARNING] alpha={alpha}: only {len(pairs)} pairs "
                  f"at cutoff {cutoff} (expected {common.TOP_K_EVAL})")
        r = baselines.score_pairs(pairs, indices)
        r["setting"] = str(alpha)
        r["alpha"] = alpha
        r["pool"] = str(common.gap_path(domain, cutoff, alpha))
        results[str(alpha)] = r
        print(f"    alpha={alpha}: strict={r['hits']}/{r['n']} "
              f"({r['hit_rate']:.1%}), CI95={r['ci95']}, "
              f"lenient={r['lenient_hit_rate']:.1%}")

    # 2) trajectory ablation — separate row, alpha=0 gaps re-ranked by
    #    fused * max(0, fused - previous-cutoff score).
    traj_pairs = baselines.trajectory_pairs(domain, cutoff, 0.0)
    traj = baselines.score_pairs(traj_pairs, indices)
    traj["setting"] = "trajectory"
    traj["alpha"] = 0.0
    traj["pool"] = (str(common.gap_path(domain, cutoff, 0.0)) + " + "
                    + str(common.traj_path(domain, cutoff, 0.0)))
    results["trajectory"] = traj
    print(f"    trajectory: strict={traj['hits']}/{traj['n']} "
          f"({traj['hit_rate']:.1%}), CI95={traj['ci95']}")

    # 3) named ablations.  structural/semantic are aliases of sweep rows but
    #    kept as explicit rows so the ablation table is self-contained.
    for name, alpha in (("structural_only", 1.0), ("semantic_only", 0.0)):
        pairs = baselines.load_gap_pool(domain, cutoff, alpha)[:common.TOP_K_EVAL]
        r = baselines.score_pairs(pairs, indices)
        r["setting"] = name
        r["alpha"] = alpha
        r["pool"] = str(common.gap_path(domain, cutoff, alpha))
        r["alias_of"] = str(alpha)
        results[name] = r

    # random baseline: >=10 independent draws from its OWN candidate pool.
    pool = baselines.load_candidate_pool(domain, cutoff)
    per_seed = {}
    for seed, draw in baselines.random_baseline(domain, cutoff, pool, view).items():
        per_seed[seed] = baselines.score_pairs(draw, indices)
    rand = baselines.aggregate_random(per_seed)
    rand["setting"] = "random_baseline"
    rand["pool"] = str(common.candidate_path(domain, cutoff))
    rand["note"] = ("mean of independent random top-75 draws from the shared "
                    "candidate pool; pooled Wilson CI treats draws as binomial")
    results["random_baseline"] = rand
    print(f"    random_baseline: strict={rand['hit_rate']:.1%} "
          f"(pooled {rand['hits']}/{rand['n']}), seeds={rand['seeds']}, "
          f"per-seed={[round(x, 4) for x in rand['per_seed_hit_rates']]}")

    print(f"    cutoff {cutoff} done in {time.time() - t0:.1f}s")
    return results


# ── writers ─────────────────────────────────────────────────────────────────

def _pct(x: float | None) -> str:
    return "—" if x is None else f"{x:.1%}"


def _cell(r: dict, best: bool) -> str:
    """Strict primary + CI, lenient secondary in one markdown cell."""
    ci = r.get("ci95") or [0.0, 0.0]
    cell = (f"{r['hit_rate']:.1%} ({r['hits']}/{r['n']}) "
            f"[{ci[0]:.1%}–{ci[1]:.1%}] "
            f"<br>lenient {_pct(r.get('lenient_hit_rate'))}")
    return f"**{cell}**" if best else cell


def write_ablation_md(domain: str, cutoffs: list[int],
                      results: dict[int, dict[str, dict]], path: Path) -> None:
    lines = [
        f"# Component 5 — Strict validation ablations: {domain}",
        "",
        f"**Domain:** {domain}  ",
        f"**Cutoffs:** {', '.join(str(c) for c in cutoffs)}  ",
        f"**Top-K per setting:** {common.TOP_K_EVAL}  ",
        f"**Canonical source:** `{common.canonical_source()}`  ",
        f"**Generated:** {time.strftime('%Y-%m-%d %H:%M:%S')}  ",
        "",
        "## Strict hit rate (PRIMARY) — 95% Wilson CI + lenient (SECONDARY)",
        "",
        "Each cell: strict `hits/n [CI]` on the first line, lenient rate below.  "
        "**Bold** = best strict rate for that cutoff.",
        "",
        "| Setting | " + " | ".join(f"Cutoff {c}" for c in cutoffs) + " |",
        "|---|" + "---|" * len(cutoffs),
    ]
    best: dict[int, float] = {}
    for cutoff in cutoffs:
        vals = [results[cutoff].get(s, {}).get("hit_rate", 0.0) for s in SETTING_ORDER]
        best[cutoff] = max(vals) if vals else 0.0
    for name in SETTING_ORDER:
        cells = []
        for cutoff in cutoffs:
            r = results[cutoff].get(name)
            cells.append(_cell(r, bool(r) and r["hit_rate"] == best[cutoff]
                               and r["hit_rate"] > 0) if r else "—")
        lines.append(f"| {DISPLAY[name]} | " + " | ".join(cells) + " |")

    lines += [
        "",
        "## Notes",
        "",
        f"- **PRIMARY = strict hit**: both mapped canonical IDs extracted from one "
        f"post-cutoff paper. Lenient token co-mention (Eq. 18) is reported only as "
        f"a secondary, comparable metric. n={common.TOP_K_EVAL} for every cell "
        f"(except the pooled random row, n={common.TOP_K_EVAL * len(common.RANDOM_SEEDS)}).",
        f"- **Headline: alpha=0 (semantic-only)**; alpha=0.5 remains in the sweep "
        f"as the fusion control (reviewer C9).",
        "- **Trajectory** is its own row: `fused_score * max(0, fused_score - "
        "score_{cutoff-1})`, re-ranked top-75; it is never merged into the alpha sweep.",
        "- **structural_only / semantic_only** are explicitly labelled copies of "
        "the alpha=1 / alpha=0 rows so the ablation table is self-contained.",
        f"- **random_baseline** uses >=10 seeds ({list(common.RANDOM_SEEDS)}) "
        "and draws each top-75 from its OWN no-edge, near-duplicate-filtered "
        "candidate pool — never from another setting's top-75.",
        "- **strict-rel** (a typed relation in a later paper) is reported in the "
        "JSON where test relations are available; it is a stricter diagnostic, "
        "not the primary metric.",
        "- Wilson 95% interval for a binomial rate; no cell borrows a comparator "
        "setting's pool. Paired McNemar comparisons are in `statistics.md`.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_top_gaps(domain: str, view: Any, results: dict[int, dict[str, dict]],
                   path: Path) -> None:
    """Top-10 at the latest evaluated cutoff, alpha=0, crosswalk-enriched."""
    cutoff = max(results) if results else max(common.cutoffs_for(domain))
    gaps = baselines.load_gap_pool(domain, cutoff, 0.0)[:10]
    crosswalk = view.crosswalk
    # attach hit flags from the already-scored alpha=0 row at this cutoff
    hits_by_pair = {
        common.pair_key(r["entity_a"], r["entity_b"]): r
        for r in results.get(cutoff, {}).get("0.0", {}).get("scored_pairs", [])
    }
    enriched: list[dict[str, Any]] = []
    for rank, g in enumerate(gaps, 1):
        u, v = str(g.get("entity_a", "")), str(g.get("entity_b", ""))
        iu, iv = crosswalk.get(u, {}), crosswalk.get(v, {})
        row: dict[str, Any] = {
            "rank": rank,
            "entity_a": u,
            "entity_b": v,
            "surface_form_a": iu.get("surface_form") or g.get("surface_form_a", ""),
            "surface_form_b": iv.get("surface_form") or g.get("surface_form_b", ""),
            "type_a": iu.get("type", ""),
            "type_b": iv.get("type", ""),
            "structural_score": g.get("structural_score"),
            "semantic_score": g.get("semantic_score"),
            "fused_score": g.get("fused_score"),
            "alpha": g.get("alpha", 0.0),
            "year": g.get("year", cutoff),
            "cutoff": cutoff,
        }
        scored = hits_by_pair.get(common.pair_key(u, v))
        if scored is not None:
            row["hit_strict"] = scored["hit_strict"]
            row["hit_lenient"] = scored["hit_lenient"]
            row["hit_strict_rel"] = scored["hit_strict_rel"]
        enriched.append(row)
    common.write_json_atomic(path, enriched)


# ── main ────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Component 5 Step 5 — strict retrospective validation "
                    "(primary strict hit, Wilson CI, fair ablations)")
    parser.add_argument("--canonical-source", type=str, default=None,
                        help="root of C1 cutoff views (preprocessing/output); "
                             "sets COMP5_CANONICAL_SOURCE")
    parser.add_argument("--domain", type=str, choices=list(common.CUTOFFS),
                        help="single domain (default: both)")
    parser.add_argument("--cutoff", type=int,
                        help="single cutoff year (default: all for domain)")
    parser.add_argument("--force", action="store_true",
                        help="redo evaluation even if the ablation JSON exists")
    args = parser.parse_args()

    if args.canonical_source:
        os.environ["COMP5_CANONICAL_SOURCE"] = str(
            Path(args.canonical_source).resolve())
    common.require_cutoff_mode()  # fail early with an actionable message

    tracemalloc.start()
    t_start = time.time()
    random.seed(42)

    domains = [args.domain] if args.domain else list(common.CUTOFFS)
    out_dir = common.output_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    all_results: dict[str, dict[int, dict[str, dict]]] = {}

    for domain in domains:
        all_cutoffs = list(common.cutoffs_for(domain))
        if args.cutoff is not None:
            if args.cutoff not in all_cutoffs:
                raise ValueError(
                    f"cutoff {args.cutoff} not valid for {domain}: {all_cutoffs}")
            cutoffs = [args.cutoff]
        else:
            cutoffs = all_cutoffs

        print(f"\n{'=' * 64}")
        print(f"  Domain: {domain}   cutoffs: {cutoffs}")
        print(f"{'=' * 64}")

        ablation_json = out_dir / f"ablation_{domain}.json"
        existing: dict[str, Any] = {}
        if ablation_json.exists():
            try:
                existing = common.load_json(ablation_json)
            except Exception:
                existing = {}
        domain_results: dict[int, dict[str, dict]] = {}
        views: dict[int, Any] = {}

        for cutoff in cutoffs:
            key = str(cutoff)
            if not args.force and key in existing and isinstance(existing[key], dict):
                print(f"\n  Cutoff {cutoff}: already evaluated — skipping "
                      f"(use --force to redo)")
                domain_results[cutoff] = existing[key]
                continue

            print(f"\n  Cutoff {cutoff}")
            view = common.CutoffView(domain, cutoff)
            view.validate()
            views[cutoff] = view
            domain_results[cutoff] = evaluate_domain_cutoff(domain, cutoff, view)

        all_results[domain] = domain_results

        # JSON: keep the historical {cutoff: {setting: result}} shape for
        # downstream readers, with an additive _metadata key.
        payload: dict[str, Any] = {str(c): domain_results[c]
                                   for c in sorted(domain_results)}
        for k, v in existing.items():
            if k != "_metadata" and k not in payload:
                payload[k] = v
        payload["_metadata"] = {
            "domain": domain,
            "cutoffs_evaluated": sorted(domain_results),
            "alpha_sweep": list(common.ALPHAS),
            "ablations": SETTING_ORDER[len(common.ALPHAS):],
            "headline_setting": HEADLINE,
            "fusion_control": FUSION_CONTROL,
            "primary_metric": "strict_hit",
            "secondary_metric": "lenient_hit",
            "top_k_evaluated": common.TOP_K_EVAL,
            "random_seeds": list(common.RANDOM_SEEDS),
            "canonical_source": str(common.canonical_source()),
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        common.write_json_atomic(ablation_json, payload)
        print(f"\n  Ablation JSON: {ablation_json}")

        all_cutoffs_sorted = sorted(
            set(cutoffs) | {int(k) for k in existing
                            if k != "_metadata" and str(k).isdigit()})
        write_ablation_md(domain, all_cutoffs_sorted,
                          {c: domain_results[c] if c in domain_results
                           else existing[str(c)] for c in all_cutoffs_sorted},
                          out_dir / f"ablation_{domain}.md")
        print(f"  Ablation markdown: {out_dir / f'ablation_{domain}.md'}")

        # top-gaps for the latest evaluated cutoff, refreshed from alpha=0
        last = max(domain_results) if domain_results else max(common.cutoffs_for(domain))
        if last not in views:
            views[last] = common.CutoffView(domain, last)
            views[last].validate()
        top_path = out_dir / f"top_gaps_{domain}_latest.json"
        write_top_gaps(domain, views[last], domain_results, top_path)
        print(f"  Top-10 latest gaps (alpha=0, cutoff {last}): {top_path}")

    elapsed = time.time() - t_start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"\n{'=' * 64}")
    print(f"  Done. Total time: {elapsed:.1f}s  Peak memory: {peak / 1048576:.1f} MiB")
    print(f"{'=' * 64}")


if __name__ == "__main__":
    main()
