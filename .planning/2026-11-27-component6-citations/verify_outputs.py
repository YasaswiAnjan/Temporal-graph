#!/usr/bin/env python3
"""Verification gate for the citation-weighted Component 6 rebuild (no output writes)."""
from __future__ import annotations

import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path("/Users/anjan/Desktop/sdp")
sys.path.insert(0, str(ROOT))
os.environ["COMP6_OUTPUT_DIR"] = os.environ.get(
    "COMP6_OUTPUT_DIR", str(ROOT / "component6" / "output"))
from component6 import common as c  # noqa: E402

OUT = c.output_dir()
errors: list[str] = []
checks = 0


def check(cond: bool, label: str) -> None:
    global checks
    checks += 1
    if not cond:
        errors.append(label)


def jload(path: Path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def sample_velocities(domain: str, cutoff: int, cache: dict[str, int]) -> dict[str, float]:
    """Recompute from source records using 02's citation-weighted rule (sampled)."""
    per_year: dict[str, dict[int, float]] = defaultdict(dict)
    ids = set()
    for rec in c.view(domain, cutoff).entities:
        cid = str(rec.get("canonical_id", "") or "")
        if not cid or cid == "None":
            continue
        ids.add(cid)
        try:
            year = int(rec.get("year", 0))
        except (TypeError, ValueError):
            continue
        pid = rec.get("paper_id", "")
        if not pid:
            continue
        per_year[cid][year] = per_year[cid].get(year, 0.0) + float(cache.get(str(pid), 0))
    sample = sorted(ids)[:60]
    return {cid: c.mean_of_deltas(per_year.get(cid, {}), cutoff, 3) for cid in sample}


def main() -> None:
    print(f"OUTPUT ROOT: {OUT}")
    all_files = sorted(p for p in OUT.rglob("*") if p.is_file())
    rel = [str(p.relative_to(OUT)) for p in all_files]
    print(f"TOTAL FILES: {len(all_files)}")

    counts = {
        "citations": sum(p.startswith("citations/") for p in rel),
        "velocity": sum(p.startswith("entity_velocity_") and "build_log" not in p
                        and p.endswith(".json") for p in rel),
        "build_logs": sum("build_log" in p and p.endswith(".json") for p in rel),
        "reranked": sum(p.startswith("reranked/") and p.endswith(".json") for p in rel),
        "reranked_legacy": sum(p.startswith("reranked_legacy/") and p.endswith(".json") for p in rel),
        "ablation": sum(p.startswith("ablation_velocity_") for p in rel),
        "top_gaps": sum(p.startswith("top_velocity_gaps_") for p in rel),
    }
    print("COUNTS:", counts)
    expected = {"citations": 4, "velocity": 8, "build_logs": 8, "reranked": 60,
                "reranked_legacy": 60, "ablation": 4, "top_gaps": 2}
    for k, v in expected.items():
        check(counts[k] == v, f"{k}: expected {v}, got {counts[k]}")

    # --- citation caches, flags, coverage ---
    for domain in c.CUTOFFS:
        check(not c.fallback_flag_path(domain).exists(),
              f"{domain}: FALLBACK flag still present")
        cache = c.load_citation_cache(domain)
        check(len(cache) > 0, f"{domain}: citation cache is empty")
        cov_path = c.citation_coverage_path(domain)
        check(cov_path.exists(), f"{domain}: coverage sidecar missing")
        if cov_path.exists():
            cov = jload(cov_path)
            check(cov.get("api_key_used") is True, f"{domain}: api key not recorded")
            check(isinstance(cov.get("coverage_fraction"), (int, float))
                  and 0 < cov["coverage_fraction"] <= 1,
                  f"{domain}: bad coverage fraction {cov.get('coverage_fraction')}")
            check(cov.get("n_resolved") == len(cache),
                  f"{domain}: coverage n_resolved != cache size")
            print(f"  {domain} coverage: {cov['n_resolved']}/{cov['n_papers']} "
                  f"({cov['coverage_fraction'] * 100:.1f}%) via {cov['fetch_paths']}")
        check(c.citation_path(domain).startswith("Semantic Scholar"),
              f"{domain}: citation_path not citation-weighted")

    # --- velocity files ---
    for domain in c.CUTOFFS:
        cache = c.load_citation_cache(domain)
        for cutoff in c.cutoffs_for(domain):
            p = c.velocity_path(domain, cutoff)
            d = jload(p)
            md = d["metadata"]
            check(md["cutoff"] == cutoff, f"{p.name}: cutoff mismatch")
            check(list(md["vel_window"]) == list(c.velocity_window(cutoff, 3)),
                  f"{p.name}: wrong window {md['vel_window']}")
            check(md["legacy"] is False, f"{p.name}: legacy flag set")
            check(md["citation_path"].startswith("Semantic Scholar"),
                  f"{p.name}: path not citation-weighted")
            view = c.view(domain, cutoff)
            ids = {str(r["canonical_id"]) for r in view.entities
                   if r.get("canonical_id") and str(r["canonical_id"]) != "None"}
            check(set(d["velocities"]) == ids, f"{p.name}: ID set != view canonical IDs")
            check(md["n_entities"] == len(ids), f"{p.name}: n_entities mismatch")
            log = jload(c.velocity_build_log_path(domain, cutoff))
            check(log["citation_cache_size"] == len(cache),
                  f"{domain} {cutoff}: cache size in build log wrong")
            # Recompute from the raw records + cache, not from the same helper call.
            for cid, expected_v in sample_velocities(domain, cutoff, cache).items():
                check(abs(d["velocities"][cid] - expected_v) < 1e-6,
                      f"{p.name}: velocity for {cid} not citation-weighted")
        lp = c.velocity_path(domain, None, legacy=True)
        ld = jload(lp)
        check(list(ld["metadata"]["vel_window"]) == list(c.LEGACY_WINDOW),
              f"{lp.name}: legacy window wrong")
        check(ld["metadata"]["legacy"] is True, f"{lp.name}: legacy flag missing")
        check(ld["metadata"]["citation_path"].startswith("Semantic Scholar"),
              f"{lp.name}: legacy path not citation-weighted")

    # --- reranked files ---
    for legacy in (False, True):
        for domain in c.CUTOFFS:
            for cutoff in c.cutoffs_for(domain):
                for alpha in c.ALPHAS:
                    p = c.rerank_path(domain, cutoff, alpha, legacy=legacy)
                    mp = c.rerank_meta_path(domain, cutoff, alpha, legacy=legacy)
                    data, meta = jload(p), jload(mp)
                    check(isinstance(data, list) and 0 < len(data) <= 500,
                          f"{p.name}: bad payload size {len(data)}")
                    check(meta["fusion_mode"] == "score", f"{mp.name}: fusion_mode not score")
                    check(meta["cutoff"] == cutoff and meta["alpha"] == alpha,
                          f"{mp.name}: cutoff/alpha mismatch")
                    check(meta["legacy"] is legacy, f"{mp.name}: legacy flag wrong")
                    check(meta["citation_path"].startswith("Semantic Scholar"),
                          f"{mp.name}: citation path wrong")
                    check(list(meta["vel_window"]) ==
                          (list(c.LEGACY_WINDOW) if legacy else list(c.velocity_window(cutoff, 3))),
                          f"{mp.name}: window wrong")
                    keys = {"entity_a", "entity_b", "surface_form_a", "surface_form_b",
                            "structural_score", "semantic_score", "fused_score", "alpha",
                            "year", "vel_u", "vel_v", "priority"}
                    check(all(keys <= set(g) for g in data), f"{p.name}: missing fields")
                    prios = [g["priority"] for g in data]
                    check(prios == sorted(prios, reverse=True), f"{p.name}: not sorted")
                    top75 = data[:75]
                    used = Counter()
                    for g in top75:
                        used[g["entity_a"]] += 1
                        used[g["entity_b"]] += 1
                    check(max(used.values(), default=0) <= 2,
                          f"{p.name}: diversity cap violated in top-75 ({max(used.values())})")
                    for g in data[:10]:
                        vbar = (max(0.0, min(g["vel_u"], meta["p95"])) +
                                max(0.0, min(g["vel_v"], meta["p95"]))) / 2
                        expected_p = g["fused_score"] * vbar if vbar > 0 else g["fused_score"]
                        check(abs(g["priority"] - expected_p) < 1e-6,
                              f"{p.name}: priority formula mismatch")

    # --- ablations ---
    settings = {"fused_only_alpha0", "fusion_control_alpha05", "velocity_corrected",
                "velocity_legacy", "random_baseline"}
    for domain in c.CUTOFFS:
        d = jload(c.ablation_path(domain))
        md = d["_metadata"]
        check(md["primary_metric"] == "strict_hit", f"{domain}: metric not strict")
        check(md["top_k"] == 75, f"{domain}: top_k wrong")
        check(len(md["seeds"]) >= 10, f"{domain}: <10 seeds")
        check(md["headline_alpha"] == 0.0, f"{domain}: headline alpha wrong")
        check(set(md["comparisons"]) == {"velocity_corrected_vs_fused_only_alpha0",
                                         "velocity_legacy_vs_fused_only_alpha0"},
              f"{domain}: comparisons missing named tests")
        for name, comp in md["comparisons"].items():
            check(set(comp["by_cutoff"]) == {str(x) for x in c.cutoffs_for(domain)},
                  f"{domain} {name}: by_cutoff missing cutoffs")
            for cutoff in c.cutoffs_for(domain):
                check({"b", "c", "chi2", "p"} <= set(comp["by_cutoff"][str(cutoff)]),
                      f"{domain} {name} {cutoff}: incomplete McNemar stats")
        for cutoff in c.cutoffs_for(domain):
            row = d[str(cutoff)]
            check(settings <= set(row), f"{domain} {cutoff}: missing settings")
            for s in settings:
                r = row[s]
                expected_n = 75 * len(md["seeds"]) if s == "random_baseline" else 75
                check(r["n"] == expected_n, f"{domain} {cutoff} {s}: n != {expected_n}")
                check("ci95" in r and len(r["ci95"]) == 2, f"{domain} {cutoff} {s}: no CI")
                check(0.0 <= r["hit_rate"] <= 1.0, f"{domain} {cutoff} {s}: bad rate")
        mdtext = c.ablation_md_path(domain).read_text(encoding="utf-8")
        check("Legacy vs corrected" in mdtext or "legacy" in mdtext.lower(),
              f"{domain}: md missing legacy note")
        check("Wilson" in mdtext, f"{domain}: md missing CI note")
        check("citation-weighted" in mdtext.lower(),
              f"{domain}: md does not declare citation-weighted signal")
        top = jload(c.top_gaps_path(domain))
        check(len(top) == 10, f"{domain}: top gaps != 10")
        check(top[0]["cutoff"] == max(c.cutoffs_for(domain)),
              f"{domain}: top gaps not latest cutoff")
        used = Counter()
        for r in top:
            used[r["entity_a"]] += 1
            used[r["entity_b"]] += 1
        check(max(used.values()) <= 2, f"{domain}: top-10 diversity cap violated")

    print(f"\nCHECKS RUN: {checks}")
    if errors:
        print(f"FAILURES ({len(errors)}):")
        for e in errors[:40]:
            print("  -", e)
        raise SystemExit(1)
    print("ALL CHECKS PASS")


if __name__ == "__main__":
    main()
