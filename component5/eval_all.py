#!/usr/bin/env python3
"""Component 5 — single evaluation orchestrator (reviewer C5).

For every (domain, cutoff, setting) this scores top-75 from THAT setting's OWN
pool, records the strict Primary hit rate with a Wilson 95% CI (plus lenient
secondary and strict-rel where test relations allow), and writes

    <COMP5_OUTPUT_DIR>/statistics.json
    <COMP5_OUTPUT_DIR>/statistics.md

including a paired McNemar matrix.  Settings are the five alphas, a separate
trajectory row, the four named baselines from ``baselines.py`` (token overlap,
co-occurrence, embedding-only, temporal link prediction), a >=10-seed random
baseline from the shared candidate pool, and the two labelled sweep aliases
(structural_only = alpha 1, semantic_only = alpha 0).

No hit definition is duplicated here: all hit checks and statistics come from
``evaluation.validation_common`` via ``baselines.py``.

CLI: --canonical-source PATH, --domain, --cutoff, --force.  All writes atomic.
"""
from __future__ import annotations

import argparse
import os
import random
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any, Mapping

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
for _p in (str(PROJECT_ROOT), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import common  # noqa: E402
import baselines  # noqa: E402
from evaluation import validation_common as vc  # noqa: E402

HEADLINE = "0.0"
FUSION_CONTROL = "0.5"
BASELINES = ("token_overlap", "cooccurrence", "embedding_only",
             "temporal_link_prediction", "random_baseline")
SETTING_ORDER = ([str(a) for a in common.ALPHAS] + ["trajectory"]
                 + list(BASELINES) + ["structural_only", "semantic_only"])

BASELINE_FNS = {
    "token_overlap": baselines.token_overlap_baseline,
    "cooccurrence": baselines.cooccurrence_baseline,
    "embedding_only": baselines.embedding_only_baseline,
    "temporal_link_prediction": baselines.temporal_link_prediction_baseline,
}

_random_na = {
    "applicable": False,
    "reason": "random baseline draws a different top-75 per seed; not a "
              "matched pair set for a paired McNemar test",
}


# ── one (domain, cutoff) ────────────────────────────────────────────────────

def evaluate_unit(domain: str, cutoff: int, view: Any) -> dict[str, Any]:
    """Evaluate every setting at one cutoff and build the paired matrix."""
    t0 = time.time()
    indices = baselines.build_indices(view)
    settings: dict[str, dict[str, Any]] = {}

    # alpha sweep — each setting reads only its own gaps file
    for alpha in common.ALPHAS:
        pairs = baselines.load_gap_pool(domain, cutoff, alpha)[:common.TOP_K_EVAL]
        r = baselines.score_pairs(pairs, indices)
        r["setting"] = str(alpha)
        r["alpha"] = alpha
        r["pool"] = str(common.gap_path(domain, cutoff, alpha))
        settings[str(alpha)] = r

    # trajectory ablation — separate row
    traj_pairs = baselines.trajectory_pairs(domain, cutoff, 0.0)
    traj = baselines.score_pairs(traj_pairs, indices)
    traj["setting"] = "trajectory"
    traj["alpha"] = 0.0
    traj["pool"] = (str(common.gap_path(domain, cutoff, 0.0)) + " + "
                    + str(common.traj_path(domain, cutoff, 0.0)))
    settings["trajectory"] = traj

    # named baselines — all from the same no-edge candidate pool, each ranked
    # by its own score; none reuses another setting's top-75
    pool = baselines.load_candidate_pool(domain, cutoff)
    for name, fn in BASELINE_FNS.items():
        pairs = fn(domain, cutoff, pool, view)
        r = baselines.score_pairs(pairs, indices)
        r["setting"] = name
        r["pool"] = str(common.candidate_path(domain, cutoff))
        r["rank_score_field"] = {
            "token_overlap": "token_jaccard",
            "cooccurrence": "cooccurrence_score",
            "embedding_only": "fused_score",
            "temporal_link_prediction": "tlp_score",
        }[name]
        settings[name] = r

    per_seed = {}
    for seed, draw in baselines.random_baseline(domain, cutoff, pool, view).items():
        per_seed[seed] = baselines.score_pairs(draw, indices)
    rand = baselines.aggregate_random(per_seed)
    rand["setting"] = "random_baseline"
    rand["pool"] = str(common.candidate_path(domain, cutoff))
    rand["note"] = ("independent random top-75 draws from the shared candidate "
                    "pool; pooled CI treats draws as binomial; per-seed rates kept")
    settings["random_baseline"] = rand

    # labelled aliases of sweep rows (no new pool)
    for name, alpha in (("structural_only", 1.0), ("semantic_only", 0.0)):
        alias = dict(settings[str(alpha)])
        alias["setting"] = name
        alias["alias_of"] = str(alpha)
        alias["pool"] = str(common.gap_path(domain, cutoff, alpha))
        settings[name] = alias

    matrix = mcnemar_matrix(settings)
    print(f"    {domain} {cutoff}: {len(settings)} settings, "
          f"{common.TOP_K_EVAL} pairs each, {time.time() - t0:.1f}s")
    return {"settings": settings, "mcnemar": matrix}


def mcnemar_matrix(settings: Mapping[str, Mapping[str, Any]]) -> dict[str, dict]:
    """Paired McNemar on the pair keys shared by two settings' own top-75.

    ``b`` = A hit / B miss, ``c`` = A miss / B hit on the shared pairs only;
    ``n_shared`` is reported so a cell is never read as a full-75 comparison.
    Cells involving the random baseline are explicitly N/A (it has no fixed
    matched set).  ``validation_common.mcnemar`` supplies chi2 and p.
    """
    per_pair: dict[str, dict[str, int]] = {}
    for name, result in settings.items():
        pp: dict[str, int] = {}
        for row in result.get("scored_pairs", []):
            pp[common.pair_key(row["entity_a"], row["entity_b"])] = int(row["hit_strict"])
        per_pair[name] = pp

    order = list(SETTING_ORDER)
    matrix: dict[str, dict[str, dict]] = {}
    for a in order:
        matrix[a] = {}
        for b in order:
            if "random_baseline" in (a, b):
                matrix[a][b] = dict(_random_na)
                continue
            shared = set(per_pair.get(a, {})) & set(per_pair.get(b, {}))
            if not shared:
                matrix[a][b] = {"applicable": False,
                                "reason": "no shared pairs",
                                "n_shared": 0}
                continue
            b_cnt = sum(1 for k in shared
                        if per_pair[a][k] == 1 and per_pair[b][k] == 0)
            c_cnt = sum(1 for k in shared
                        if per_pair[a][k] == 0 and per_pair[b][k] == 1)
            chi2, p = vc.mcnemar(b_cnt, c_cnt)
            matrix[a][b] = {
                "applicable": True, "n_shared": len(shared),
                "b": b_cnt, "c": c_cnt,
                "chi2": round(chi2, 4), "p": round(p, 4),
            }
    return matrix


# ── markdown ────────────────────────────────────────────────────────────────

def _pct(x: Any) -> str:
    return "—" if x is None else f"{x:.1%}"


def write_statistics_md(payload: dict[str, Any], path: Path) -> None:
    meta = payload["metadata"]
    lines = [
        "# Component 5 — Validation statistics (strict hit PRIMARY)",
        "",
        f"**Generated:** {meta['generated_at']}  ",
        f"**Top-K per setting:** {meta['top_k']}  ",
        f"**Seeds:** {meta['random_seeds']}  ",
        f"**Canonical source:** `{meta['canonical_source']}`  ",
        f"**Headline:** alpha={meta['headline']}; alpha={meta['fusion_control']} "
        "is the fusion control.  ",
        "",
        "Strict = both mapped canonical IDs extracted from one post-cutoff paper.  "
        "Lenient = Eq. 18 token co-mention (secondary).  strict-rel = typed "
        "relation in a later paper (reported only where test relations exist).  "
        "Every rate carries a 95% Wilson interval.  Each setting's top-75 comes "
        "from its own pool; no comparator cell borrows another setting's pool.",
        "",
    ]
    for domain, cutoffs in payload["domains"].items():
        for cutoff, unit in sorted(cutoffs.items(), key=lambda kv: int(kv[0])):
            lines += [
                "---",
                "",
                f"## {domain} — cutoff {cutoff}",
                "",
                "| Setting | Pool | Strict (PRIMARY) | 95% CI | Lenient | strict-rel |",
                "|---|---|---:|---|---:|---:|",
            ]
            settings = unit["settings"]
            best = max((r.get("hit_rate", 0.0) for r in settings.values()), default=0.0)
            for name in SETTING_ORDER:
                r = settings.get(name)
                if r is None:
                    continue
                ci = r.get("ci95") or [0.0, 0.0]
                strict_cell = (f"{r['hit_rate']:.1%} ({r['hits']}/{r['n']})"
                               if r.get("ci95") else
                               f"{r['hit_rate']:.1%} (pooled {r['hits']}/{r['n']})")
                if r.get("hit_rate") == best and best > 0:
                    strict_cell = f"**{strict_cell}**"
                ci_cell = f"[{ci[0]:.1%}–{ci[1]:.1%}]" if r.get("ci95") else "—"
                rel = _pct(r.get("strict_rel_hit_rate"))
                lines.append(
                    f"| {name} | `{Path(r.get('pool', '')).name}` | {strict_cell} | "
                    f"{ci_cell} | {_pct(r.get('lenient_hit_rate'))} | {rel} |")

            lines += [
                "",
                "### Paired McNemar — chi2 (p) on shared top-75 pair keys",
                "",
                "Cell = chi2 (p), `n_shared` = pairs common to both settings' own "
                "top-75. `b` = row hit / column miss, `c` = row miss / column hit. "
                "The random baseline has no fixed matched set and is N/A.  "
                "structural_only/semantic_only are labelled aliases of alpha=1/0.",
                "",
                "| row \\ col | " + " | ".join(SETTING_ORDER) + " |",
                "|---|" + "---|" * len(SETTING_ORDER),
            ]
            mat = unit["mcnemar"]
            for a in SETTING_ORDER:
                cells = []
                for b in SETTING_ORDER:
                    c = mat[a][b]
                    if not c.get("applicable"):
                        cells.append("n/a")
                    else:
                        cells.append(f"{c['chi2']:.2f} ({c['p']:.3f}) "
                                     f"[n={c['n_shared']}]")
                lines.append(f"| {a} | " + " | ".join(cells) + " |")
            lines.append("")

    lines += [
        "---",
        "",
        "## Interpretation notes",
        "",
        "- Wilson 95% score interval on n=75 per setting; the pooled random row "
        "uses n=75 x seeds and treats draws as binomial (an approximation).",
        "- McNemar compares settings on the intersection of their own top-75 "
        "pair keys; it never scores a pair against another setting's pool.",
        "- alpha=0 (semantic-only) is the headline; alpha=0.5 is the retained "
        "fusion control; trajectory and the four named baselines are separate rows.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


# ── main ────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Component 5 — all settings x cutoffs, strict hits, "
                    "Wilson CIs and paired McNemar (writes statistics.json/.md)")
    parser.add_argument("--canonical-source", type=str, default=None,
                        help="root of C1 cutoff views (preprocessing/output); "
                             "sets COMP5_CANONICAL_SOURCE")
    parser.add_argument("--domain", type=str, choices=list(common.CUTOFFS),
                        help="single domain (default: both)")
    parser.add_argument("--cutoff", type=int,
                        help="single cutoff year (default: all for domain)")
    parser.add_argument("--force", action="store_true",
                        help="redo settings even if statistics.json has them")
    args = parser.parse_args()

    if args.canonical_source:
        os.environ["COMP5_CANONICAL_SOURCE"] = str(
            Path(args.canonical_source).resolve())
    common.require_cutoff_mode()  # fail early with an actionable message

    tracemalloc.start()
    t_start = time.time()
    random.seed(42)

    out_dir = common.output_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    stats_json = out_dir / "statistics.json"
    stats_md = out_dir / "statistics.md"
    existing = common.load_json(stats_json) if stats_json.exists() else {}
    if not isinstance(existing, dict):
        existing = {}
    domains_out: dict[str, dict[str, dict]] = dict(existing.get("domains", {}))

    domains = [args.domain] if args.domain else list(common.CUTOFFS)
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

        domain_units: dict[str, dict] = domains_out.setdefault(domain, {})
        for cutoff in cutoffs:
            key = str(cutoff)
            if not args.force and key in domain_units:
                print(f"  Cutoff {cutoff}: already in statistics.json — skipping "
                      f"(use --force to redo)")
                continue
            view = common.CutoffView(domain, cutoff)
            view.validate()
            print(f"\n  Cutoff {cutoff}")
            domain_units[key] = evaluate_unit(domain, cutoff, view)

    payload = {
        "metadata": {
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "top_k": common.TOP_K_EVAL,
            "random_seeds": list(common.RANDOM_SEEDS),
            "alpha_sweep": list(common.ALPHAS),
            "headline": HEADLINE,
            "fusion_control": FUSION_CONTROL,
            "primary_metric": "strict_hit",
            "secondary_metric": "lenient_hit",
            "strict_rel": "reported where test relations are available",
            "canonical_source": str(common.canonical_source()),
            "paired_test": "McNemar on intersection of each pair of settings' "
                           "own top-75 pair keys; random baseline N/A",
            "settings_order": SETTING_ORDER,
        },
        "domains": domains_out,
    }
    common.write_json_atomic(stats_json, payload)
    write_statistics_md(payload, stats_md)
    print(f"\n  Statistics JSON: {stats_json}")
    print(f"  Statistics markdown: {stats_md}")

    elapsed = time.time() - t_start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"\n{'=' * 64}")
    print(f"  Done. Total time: {elapsed:.1f}s  Peak memory: {peak / 1048576:.1f} MiB")
    print(f"{'=' * 64}")


if __name__ == "__main__":
    main()
