#!/usr/bin/env python3
"""Component 6 — Step 4: strict, paired validation of velocity re-ranking.

Rewritten for the Component 6 revision.  The old evaluator used the lenient
token co-mention check as its only metric, used alpha=0.5 as the headline,
drew its random baseline from the re-ranked velocity pool, used three seeds
and reported no confidence intervals or paired tests.  This version:

  * reuses ``component5.baselines`` for indices, scoring, the candidate pool
    and the >=10-seed random baseline — no hit logic is copied here;
  * reports strict hits as PRIMARY (Wilson 95% CI) and lenient as SECONDARY;
  * evaluates five settings per (domain, cutoff), each from its OWN top-75:
    C5 alpha=0 headline, C5 alpha=0.5 fusion control, corrected velocity,
    legacy velocity, and a random baseline from the shared candidate pool;
  * runs paired McNemar for corrected-vs-fused and legacy-vs-fused over shared
    pair keys (``common.pair_key``), storing chi2/p in ``_metadata``;
  * writes the ablation JSON/markdown and a top-10 corrected-gaps file at the
    LATEST evaluated cutoff (never the hardcoded year 2024), atomically, under
    ``common.output_dir()`` only.

Strict rates are honestly expected to be LOWER than the old lenient numbers;
no comparator borrows another setting's pool.  Runtime is CPU only.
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

# ── imports ─────────────────────────────────────────────────────────────────
# Package-qualified imports so component5.common (not component6.common) is
# the module that component5.baselines sees as its unqualified ``common``.
HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
for _p in (str(PROJECT_ROOT), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import component5.common as c5  # noqa: E402
import component5.baselines as bl  # noqa: E402
from component6 import common as c  # noqa: E402
from evaluation import validation_common as vc  # noqa: E402

# ── settings ────────────────────────────────────────────────────────────────
SETTINGS = (
    "fused_only_alpha0",
    "fusion_control_alpha05",
    "velocity_corrected",
    "velocity_legacy",
    "random_baseline",
)

DISPLAY = {
    "fused_only_alpha0": "fused_only alpha=0 (HEADLINE, C5)",
    "fusion_control_alpha05": "fusion control alpha=0.5 (C5)",
    "velocity_corrected": "velocity corrected (rolling K=3, clamped priority)",
    "velocity_legacy": "velocity legacy (2022–2024 endpoint)",
    "random_baseline": "random baseline (≥10 seeds, own pool)",
}


# ── input loading (fail loudly with the exact path) ─────────────────────────

def _load_pairs(path: Path, label: str) -> list[dict]:
    """Load a top-75 gap/rerank JSON list or fail with the exact missing path."""
    if not path.exists():
        raise FileNotFoundError(
            f"{label} file missing: {path}\n"
            "Run component5/04_fuse_and_rank.py and component6/01–03 "
            "(corrected and --legacy modes) with the matching "
            "--canonical-source first."
        )
    data = c.load_json(path)
    if not isinstance(data, list):
        raise ValueError(f"{label} file must be a JSON list: {path}")
    return data[:c.TOP_K_EVAL]


def _complete(result: Any) -> bool:
    """True only for a result carrying every revision setting (a reused row
    from an old-format ablation file must never be mistaken for one)."""
    return isinstance(result, dict) and all(s in result for s in SETTINGS)


# ── one (domain, cutoff) evaluation ─────────────────────────────────────────

def evaluate_domain_cutoff(domain: str, cutoff: int, view: Any) -> dict[str, dict]:
    """Return ``{setting: result}`` for one cutoff, strict hit as PRIMARY.

    ``view`` must already be validated via ``c.view(domain, cutoff)``.
    """
    t0 = time.time()
    indices = bl.build_indices(view)
    print(f"    Holdout: {len(indices['paper_entities'])} post-cutoff papers "
          f"with mapped entities; typed relations "
          f"{'available' if indices['has_relations'] else 'unavailable'}")
    results: dict[str, dict] = {}

    def add(name: str, pairs: list[dict], pool: Path, alpha: float) -> None:
        r = bl.score_pairs(pairs, indices)
        r["setting"] = name
        r["alpha"] = alpha
        r["pool"] = str(pool)
        results[name] = r
        print(f"    {name}: strict={r['hits']}/{r['n']} ({r['hit_rate']:.1%}), "
              f"CI95={r['ci95']}, lenient={r['lenient_hit_rate']:.1%}")

    # 1) C5 headline alpha=0 and 2) alpha=0.5 fusion control — each from its
    #    OWN C5 gap file, never from a reranked pool.
    add("fused_only_alpha0",
        _load_pairs(c5.gap_path(domain, cutoff, c.HEADLINE_ALPHA), "C5 alpha=0 gap"),
        c5.gap_path(domain, cutoff, c.HEADLINE_ALPHA), c.HEADLINE_ALPHA)
    add("fusion_control_alpha05",
        _load_pairs(c5.gap_path(domain, cutoff, c.FUSION_CONTROL_ALPHA),
                    "C5 alpha=0.5 gap"),
        c5.gap_path(domain, cutoff, c.FUSION_CONTROL_ALPHA), c.FUSION_CONTROL_ALPHA)

    # 3) corrected velocity (rolling cutoff-local window, clamped priority)
    corrected_path = c.rerank_path(domain, cutoff, c.HEADLINE_ALPHA)
    add("velocity_corrected",
        _load_pairs(corrected_path, "corrected reranked gaps"),
        corrected_path, c.HEADLINE_ALPHA)

    # 4) legacy velocity (leaky 2022–2024 endpoint path) under the SAME metric
    legacy_path = c.rerank_path(domain, cutoff, c.HEADLINE_ALPHA, legacy=True)
    add("velocity_legacy",
        _load_pairs(legacy_path, "legacy reranked gaps"),
        legacy_path, c.HEADLINE_ALPHA)

    # 5) random baseline: >=10 independent top-75 draws from its OWN pool.
    pool = bl.load_candidate_pool(domain, cutoff)
    per_seed = {
        seed: bl.score_pairs(draw, indices)
        for seed, draw in bl.random_baseline(
            domain, cutoff, pool, view, seeds=c.RANDOM_SEEDS).items()
    }
    rand = bl.aggregate_random(per_seed)
    rand["setting"] = "random_baseline"
    rand["pool"] = str(c5.candidate_path(domain, cutoff))
    rand["note"] = ("independent random top-75 draws from the shared "
                    "no-edge, near-duplicate-filtered candidate pool")
    results["random_baseline"] = rand
    print(f"    random_baseline: strict={rand['hit_rate']:.1%} "
          f"(pooled {rand['hits']}/{rand['n']}), seeds={rand['seeds']}, "
          f"per-seed={[round(x, 4) for x in rand['per_seed_hit_rates']]}")

    print(f"    cutoff {cutoff} done in {time.time() - t0:.1f}s")
    return results


# ── paired McNemar ──────────────────────────────────────────────────────────

def _mcnemar_pair(a: Mapping[str, Any], b: Mapping[str, Any]) -> dict[str, Any]:
    """Paired strict-hit McNemar over the pair keys shared by two settings."""

    def by_key(result: Mapping[str, Any]) -> dict[str, bool]:
        return {
            c.pair_key(str(r.get("entity_a", "")), str(r.get("entity_b", ""))):
                bool(r.get("hit_strict"))
            for r in result.get("scored_pairs", [])
        }

    amap, bmap = by_key(a), by_key(b)
    shared = set(amap) & set(bmap)
    n_b = sum(1 for k in shared if amap[k] and not bmap[k])
    n_c = sum(1 for k in shared if not amap[k] and bmap[k])
    chi2, p = vc.mcnemar(n_b, n_c)
    return {
        "b": n_b, "c": n_c, "n_shared": len(shared),
        "chi2": round(chi2, 6), "p": round(p, 6),
    }


def build_comparisons(by_cutoff: Mapping[str, dict[str, dict]]) -> dict[str, Any]:
    """Corrected-vs-fused and legacy-vs-fused, per cutoff plus pooled totals."""
    comparisons: dict[str, Any] = {}
    pairs = (
        ("velocity_corrected_vs_fused_only_alpha0", "velocity_corrected"),
        ("velocity_legacy_vs_fused_only_alpha0", "velocity_legacy"),
    )
    for name, setting in pairs:
        per_cutoff: dict[str, Any] = {}
        tot_b = tot_c = tot_shared = 0
        for cutoff in sorted(by_cutoff, key=lambda k: int(k)):
            res = by_cutoff[cutoff]
            if _complete(res) and "fused_only_alpha0" in res:
                comp = _mcnemar_pair(res[setting], res["fused_only_alpha0"])
                per_cutoff[str(cutoff)] = comp
                tot_b += comp["b"]
                tot_c += comp["c"]
                tot_shared += comp["n_shared"]
        chi2, p = vc.mcnemar(tot_b, tot_c)
        comparisons[name] = {
            "metric": "hit_strict",
            "b": tot_b, "c": tot_c, "n_shared": tot_shared,
            "chi2": round(chi2, 6), "p": round(p, 6),
            "by_cutoff": per_cutoff,
            "note": ("b = setting hit / fused-only miss; c = setting miss / "
                     "fused-only hit over shared pair keys. Pooled counts are "
                     "sums of the per-cutoff discordant pairs."),
        }
    return comparisons


# ── writers ─────────────────────────────────────────────────────────────────

def _pct(x: float | None) -> str:
    return "—" if x is None else f"{x:.1%}"


def _cell(r: dict, best: bool) -> str:
    """Strict PRIMARY + Wilson CI on line 1, lenient SECONDARY below."""
    ci = r.get("ci95") or [0.0, 0.0]
    cell = (f"{r['hit_rate']:.1%} ({r['hits']}/{r['n']}) "
            f"[{ci[0]:.1%}–{ci[1]:.1%}] "
            f"<br>lenient {_pct(r.get('lenient_hit_rate'))}")
    return f"**{cell}**" if best else cell


def write_ablation_md(domain: str, by_cutoff: dict[str, dict],
                      comparisons: Mapping[str, Any], metadata: Mapping[str, Any],
                      path: Path) -> None:
    cutoffs = sorted(by_cutoff, key=lambda k: int(k))
    lines = [
        f"# Component 6 — Strict validation of velocity re-ranking: {domain}",
        "",
        f"**Domain:** {domain}  ",
        f"**Cutoffs:** {', '.join(cutoffs)}  ",
        f"**Top-K per setting:** {c.TOP_K_EVAL}  ",
        f"**Canonical source:** `{metadata['canonical_source']}`  ",
        f"**Citation path:** {metadata['citation_path']}  ",
        f"**Velocity window (corrected):** {metadata['window']['corrected']}  ",
        f"**Velocity window (legacy):** {metadata['window']['legacy']}  ",
        f"**Generated:** {metadata['generated_at']}  ",
        "",
        "## Strict hit rate (PRIMARY) — 95% Wilson CI + lenient (SECONDARY)",
        "",
        "Each cell: strict `hits/n [CI]` on the first line, lenient rate below.  "
        "**Bold** = best strict rate for that cutoff. Every setting draws its "
        "top-75 from its OWN pool.",
        "",
        "| Setting | " + " | ".join(f"Cutoff {k}" for k in cutoffs) + " |",
        "|---|" + "---|" * len(cutoffs),
    ]
    best = {
        k: max((by_cutoff[k].get(s, {}).get("hit_rate", 0.0) for s in SETTINGS),
               default=0.0)
        for k in cutoffs
    }
    for name in SETTINGS:
        cells = []
        for k in cutoffs:
            r = by_cutoff[k].get(name)
            cells.append(_cell(r, bool(r) and r["hit_rate"] == best[k]
                               and r["hit_rate"] > 0) if r else "—")
        lines.append(f"| {DISPLAY[name]} | " + " | ".join(cells) + " |")

    lines += [
        "",
        "## Legacy vs corrected",
        "",
        "Both velocity settings are scored with the identical strict metric on "
        "their own top-75. The corrected setting uses the reviewer's rolling "
        "cutoff-local window `W(c) = [c-K+1, c]` (K=3, mean-of-deltas) with "
        "P95-clamped, diversity-capped priority; the legacy setting keeps the "
        "leaky fixed 2022–2024 endpoint path. The paired, same-pair-key "
        "McNemar chi2 and p for `corrected vs fused_only_alpha0` and "
        "`legacy vs fused_only_alpha0` are in `_metadata.comparisons` of the "
        "ablation JSON; `b`/`c` are the discordant strict-hit counts.",
        "",
        "## Notes",
        "",
        "- **PRIMARY = strict hit**: both mapped canonical IDs extracted from "
        "one post-cutoff paper. Lenient token co-mention (Eq. 18) is only a "
        "secondary, comparable metric. n=75 for every cell except the pooled "
        f"random row (n={c.TOP_K_EVAL * len(c.RANDOM_SEEDS)}).",
        "- **These strict numbers are expected to be LOWER than the old "
        "lenient ablation** — token co-mention is not the same event as both "
        "canonical IDs being extracted from one later paper. Report the lower "
        "rates as-is.",
        "- **Corrected results may be negative relative to fused-only** (a "
        "lower strict hit rate / negative discordant balance). Honest lower "
        "numbers are the deliverable; they are not tuned to a favourable sign.",
        f"- **Headline is alpha=0**; alpha=0.5 remains only as the fusion "
        "control (reviewer C9).",
        f"- **random_baseline** uses ≥10 seeds ({list(c.RANDOM_SEEDS)}) and "
        "draws each top-75 from its OWN candidate pool — never from another "
        "setting's top-75.",
        "- Wilson 95% intervals are for a binomial rate; no cell borrows a "
        "comparator setting's pool.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_top_gaps(top10: list[dict], path: Path) -> None:
    """Persist the already-enriched top-10 corrected pairs atomically."""
    c.write_json_atomic(path, top10)


def build_top10(domain: str, cutoff: int, view: Any,
                by_cutoff: dict[str, dict]) -> list[dict]:
    """Top-10 corrected velocity pairs at the latest evaluated cutoff,
    enriched with crosswalk surface_form/type and scored hit flags."""
    source = c.rerank_path(domain, cutoff, c.HEADLINE_ALPHA)
    pairs = _load_pairs(source, "corrected reranked gaps")[:10]
    crosswalk = view.crosswalk
    scored = (by_cutoff.get(str(cutoff), {}).get("velocity_corrected") or {})
    hits_by_pair = {
        c.pair_key(str(r.get("entity_a", "")), str(r.get("entity_b", ""))): r
        for r in scored.get("scored_pairs", [])
    }
    enriched: list[dict[str, Any]] = []
    for rank, g in enumerate(pairs, 1):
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
            "vel_u": g.get("vel_u"),
            "vel_v": g.get("vel_v"),
            "priority": g.get("priority"),
            "alpha": g.get("alpha", c.HEADLINE_ALPHA),
            "year": g.get("year", cutoff),
            "cutoff": cutoff,
            "velocity_path": str(source),
        }
        s = hits_by_pair.get(c.pair_key(u, v))
        if s is not None:
            row["hit_strict"] = bool(s.get("hit_strict"))
            row["hit_lenient"] = bool(s.get("hit_lenient"))
            row["hit_strict_rel"] = s.get("hit_strict_rel")
        enriched.append(row)
    return enriched


# ── main ────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Component 6 Step 4 — strict, paired validation of "
                    "velocity re-ranking (primary strict hit, Wilson CI, "
                    "≥10 seeds, own-pool comparators)")
    parser.add_argument("--force", action="store_true",
                        help="redo evaluation even if the cutoff is present "
                             "in the ablation JSON")
    parser.add_argument("--domain", type=str, choices=list(c.CUTOFFS),
                        help="single domain (default: both)")
    parser.add_argument("--cutoff", type=int,
                        help="single cutoff year (default: all for domain)")
    parser.add_argument("--canonical-source", type=str, default=None,
                        help="root of C1 cutoff views (preprocessing/output); "
                             "sets COMP6_CANONICAL_SOURCE before validation")
    args = parser.parse_args()

    if args.canonical_source:
        resolved = str(Path(args.canonical_source).resolve())
        os.environ["COMP6_CANONICAL_SOURCE"] = resolved
        os.environ["COMP5_CANONICAL_SOURCE"] = resolved

    tracemalloc.start()
    t_start = time.time()
    random.seed(c.SEED)

    domains = [args.domain] if args.domain else list(c.CUTOFFS)
    out_dir = c.output_dir()
    out_dir.mkdir(parents=True, exist_ok=True)

    for domain in domains:
        valid_cutoffs = list(c.cutoffs_for(domain))
        requested = list(valid_cutoffs)
        if args.cutoff is not None:
            if args.cutoff not in valid_cutoffs:
                raise ValueError(
                    f"cutoff {args.cutoff} not valid for {domain}: {valid_cutoffs}")
            requested = [args.cutoff]

        print(f"\n{'=' * 64}")
        print(f"  Domain: {domain}   cutoffs: {requested}")
        print(f"{'=' * 64}")

        ablation_json = c.ablation_path(domain)
        existing: dict[str, Any] = {}
        if ablation_json.exists():
            loaded = c.load_json(ablation_json)
            if isinstance(loaded, dict):
                existing = loaded

        domain_results: dict[int, dict[str, dict]] = {}
        views: dict[int, Any] = {}
        for cutoff in requested:
            key = str(cutoff)
            previous = existing.get(key)
            if not args.force and _complete(previous):
                print(f"\n  Cutoff {cutoff}: already evaluated — skipping "
                      f"(use --force to redo)")
                domain_results[cutoff] = previous
                continue

            print(f"\n  Cutoff {cutoff}")
            view = c.view(domain, cutoff)  # validate BEFORE scoring
            views[cutoff] = view
            domain_results[cutoff] = evaluate_domain_cutoff(domain, cutoff, view)

        # Preserve other valid cutoffs already on disk, drop stale _metadata.
        by_cutoff: dict[str, dict[str, dict]] = {
            str(k): domain_results[k] for k in sorted(domain_results)
        }
        for key, value in existing.items():
            if (key != "_metadata" and key not in by_cutoff
                    and str(key).isdigit() and int(key) in valid_cutoffs
                    and isinstance(value, dict) and _complete(value)):
                by_cutoff[key] = value
        by_cutoff = {k: by_cutoff[k] for k in sorted(by_cutoff, key=lambda x: int(x))}

        comparisons = build_comparisons(by_cutoff)
        metadata: dict[str, Any] = {
            "domain": domain,
            "primary_metric": "strict_hit",
            "secondary_metric": "lenient_hit",
            "top_k": c.TOP_K_EVAL,
            "seeds": list(c.RANDOM_SEEDS),
            "headline_alpha": c.HEADLINE_ALPHA,
            "fusion_control": c.FUSION_CONTROL_ALPHA,
            "citation_path": c.citation_path(domain),
            "window": {
                "corrected": (f"W(c)=[c-{c.WINDOW_YEARS - 1}, c], "
                              f"K={c.WINDOW_YEARS}, mean-of-deltas"),
                "window_years": c.WINDOW_YEARS,
                "legacy": f"{c.LEGACY_WINDOW[0]}–{c.LEGACY_WINDOW[1]} endpoint",
            },
            "canonical_source": str(c.canonical_source()),
            "settings": list(SETTINGS),
            "cutoffs_evaluated": [int(k) for k in by_cutoff],
            "comparisons": comparisons,
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "seconds": round(time.time() - t_start, 3),
        }
        payload: dict[str, Any] = dict(by_cutoff)
        payload["_metadata"] = metadata  # cutoff keys plus exactly one metadata key
        c.write_json_atomic(ablation_json, payload)
        print(f"\n  Ablation JSON: {ablation_json}")

        write_ablation_md(domain, by_cutoff, comparisons, metadata,
                          c.ablation_md_path(domain))
        print(f"  Ablation markdown: {c.ablation_md_path(domain)}")

        # Top-10 corrected velocity gaps at the LATEST evaluated cutoff
        # (max cutoff of this domain — never the hardcoded year 2024).
        latest = max(int(k) for k in by_cutoff)
        if latest not in views:
            views[latest] = c.view(domain, latest)  # validate before enrichment
        top10 = build_top10(domain, latest, views[latest], by_cutoff)
        write_top_gaps(top10, c.top_gaps_path(domain))
        print(f"  Top-10 corrected gaps (cutoff {latest}): "
              f"{c.top_gaps_path(domain)}")

    elapsed = time.time() - t_start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"\n{'=' * 64}")
    print(f"  Done. Total time: {elapsed:.1f}s  Peak memory: {peak / 1048576:.1f} MiB")
    print(f"{'=' * 64}")


if __name__ == "__main__":
    main()
