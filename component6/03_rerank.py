#!/usr/bin/env python3
"""Component 6 — Step 3: re-rank Component 5 gaps by cutoff-local velocity.

Reads, for every requested (domain, cutoff, alpha):
  * the 500 Component 5 gaps at c5.gap_path(domain, cutoff, alpha) and its meta
    sidecar (fusion_mode must be ``score``), and
  * the corrected velocity file at c.velocity_path(domain, cutoff), keyed by the
    same cutoff-local canonical IDs as the gaps,
or, with ``--legacy-endpoint``:
  * the legacy velocity file at c.velocity_path(domain, None, legacy=True), keyed
    by whole-corpus canonical IDs and window (2022, 2024); gap endpoints are
    joined first by direct ID, then by lowercased surface_form via
    c.whole_corpus_surface_map(domain).

Priority (reviewer C2):
    v'(e)   = min(max(vel(e), min_vel), P95)
    vbar    = (v'(u) + v'(v)) / 2
    priority = gap_score * vbar   if vbar > 0 else gap_score

``gap_score`` is the gap's ``fused_score`` field (kept under its original name).
P95 is c.p95 over ALL velocities in the velocity dict.  Clamping to [min_vel,
P95] (min_vel defaults to 0) fixes the old inversion where a negative velocity
made a *better* gap rank *worse*.  Outputs are sorted by priority descending,
passed through c.apply_diversity_cap (at most 2 pairs per entity), then capped
at the top 500.

Corrected outputs go to c.rerank_dir(); legacy outputs to
c.rerank_dir(legacy=True).  Nothing is written outside c.output_dir().

Usage:
    python3 component6/03_rerank.py [--force] [--domain NLP|COVID]
        [--cutoff Y] [--alpha A] [--legacy-endpoint] [--min-vel V]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import component5.common as c5  # noqa: E402
from component6 import common as c  # noqa: E402


# ── loading helpers ─────────────────────────────────────────────────────────

def _load_velocity_dict(path: Path, *, require_velocities: bool) -> dict[str, float]:
    """Load {canonical_id: velocity} from a stage-02 velocity file.

    The corrected schema is ``{"metadata": {...}, "velocities": {...}}``.
    A bare numeric mapping is also accepted (legacy tolerance).  Fail loudly on
    anything else rather than silently ranking everything at velocity 0.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"Entity velocity file missing: {path}\n"
            f"Run component6/02_entity_velocity.py first "
            f"(add --legacy-endpoint for legacy mode)."
        )
    data = c.load_json(path)
    velocities: Any = data.get("velocities") if isinstance(data, dict) else None
    if not isinstance(velocities, dict):
        if not require_velocities and isinstance(data, dict) and data and all(
            isinstance(v, (int, float)) for v in data.values()
        ):
            velocities = data
        else:
            raise ValueError(
                f"Velocity file {path} must contain a 'velocities' object "
                f"mapping canonical IDs to numbers"
            )
    return {str(k): float(v) for k, v in velocities.items()}


def _load_gaps(domain: str, cutoff: int, alpha: float) -> list[dict[str, Any]]:
    """Load the 500 C5 gaps and assert their meta declares score fusion."""
    gap_path = c5.gap_path(domain, cutoff, alpha)
    if not gap_path.exists():
        raise FileNotFoundError(f"C5 gap file missing: {gap_path}")
    gaps = c.load_json(gap_path)
    if not isinstance(gaps, list):
        raise ValueError(f"C5 gap file is not a JSON list: {gap_path}")

    meta_path = c5.gap_meta_path(domain, cutoff, alpha)
    if not meta_path.exists():
        raise FileNotFoundError(f"C5 gap meta missing: {meta_path}")
    meta = c.load_json(meta_path)
    fusion_mode = meta.get("fusion_mode") if isinstance(meta, dict) else None
    if fusion_mode != "score":
        raise ValueError(
            f"Expected fusion_mode='score' in {meta_path}, got {fusion_mode!r}"
        )
    return gaps


# ── velocity join ───────────────────────────────────────────────────────────

def _lookup_velocity(
    entity_id: str,
    surface_form: str,
    velocities: dict[str, float],
    surface_map: dict[str, str] | None,
    *,
    legacy: bool,
) -> tuple[float, str]:
    """Return (raw_velocity, status) for one gap endpoint.

    status is 'direct' / 'surface' / 'missing' (surface is legacy-only).
    An unmapped entity yields 0.0 and status 'missing' so the caller can count
    it — we never silently use 0 without recording it.
    """
    eid = str(entity_id)
    if eid in velocities:
        return velocities[eid], "direct"
    if legacy and surface_map:
        mapped = surface_map.get(str(surface_form).strip().lower())
        if mapped is not None and mapped in velocities:
            return velocities[mapped], "surface"
    return 0.0, "missing"


# ── core re-rank ────────────────────────────────────────────────────────────

def _rerank_one(
    domain: str,
    cutoff: int,
    alpha: float,
    min_vel: float,
    legacy: bool,
    force: bool,
) -> None:
    t0 = time.time()

    gaps = _load_gaps(domain, cutoff, alpha)
    vel_path = c.velocity_path(domain, None, legacy=True) if legacy else \
        c.velocity_path(domain, cutoff)
    velocities = _load_velocity_dict(vel_path, require_velocities=not legacy)
    if not velocities:
        raise ValueError(f"Velocity file {vel_path} contains no velocities")

    surface_map = c.whole_corpus_surface_map(domain) if legacy else None
    window = c.LEGACY_WINDOW if legacy else c.velocity_window(cutoff)
    vel_window = [int(window[0]), int(window[1])]
    citation = c.citation_path(domain)
    p95 = c.p95(velocities.values())

    n_direct = n_surface = n_missing = 0
    results: list[dict[str, Any]] = []
    for g in gaps:
        vu, su = _lookup_velocity(
            g.get("entity_a", ""), g.get("surface_form_a", ""), velocities,
            surface_map, legacy=legacy,
        )
        vv, sv = _lookup_velocity(
            g.get("entity_b", ""), g.get("surface_form_b", ""), velocities,
            surface_map, legacy=legacy,
        )
        for status in (su, sv):
            if status == "direct":
                n_direct += 1
            elif status == "surface":
                n_surface += 1
            else:
                n_missing += 1

        # Clamp to [min_vel, P95]; min_vel=0 fixes the negative-velocity inversion.
        vu_c = min(max(vu, min_vel), p95)
        vv_c = min(max(vv, min_vel), p95)
        vbar = (vu_c + vv_c) / 2.0
        gap_score = float(g.get("fused_score", 0.0))
        priority = gap_score * vbar if vbar > 0 else gap_score

        entry = dict(g)  # preserve every original C5 field
        entry["vel_u"] = vu       # raw velocity, pre-clamp
        entry["vel_v"] = vv       # raw velocity, pre-clamp
        entry["priority"] = round(priority, 6)
        entry["cutoff"] = cutoff
        entry["fusion_mode"] = "score"
        entry["citation_path"] = citation
        entry["vel_window"] = list(vel_window)
        results.append(entry)

    # Sort by priority desc, diversity cap (<=2 pairs/entity), then top 500.
    results.sort(key=lambda r: r["priority"], reverse=True)
    kept, n_dropped = c.apply_diversity_cap(results)
    top = kept[:500]

    dst = c.rerank_path(domain, cutoff, alpha, legacy=legacy)
    meta_dst = c.rerank_meta_path(domain, cutoff, alpha, legacy=legacy)
    if dst.exists() and meta_dst.exists() and not force:
        print(f"    [SKIP] {dst.name}: already re-ranked (--force to redo)")
        return
    dst.parent.mkdir(parents=True, exist_ok=True)

    seconds = round(time.time() - t0, 3)
    meta: dict[str, Any] = {
        "domain": domain,
        "cutoff": cutoff,
        "alpha": alpha,
        "fusion_mode": "score",
        "citation_path": citation,
        "vel_window": vel_window,
        "legacy": bool(legacy),
        "p95": round(p95, 6),
        "n_pairs_in": len(gaps),
        "n_pairs_out": len(top),
        "n_diversity_dropped": n_dropped,
        "n_missing_velocity": n_missing,
        "source_gap_path": str(c5.gap_path(domain, cutoff, alpha)),
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "seconds": seconds,
    }
    if legacy:
        n_endpoints = 2 * len(gaps)
        meta["legacy_join_coverage"] = {
            "n_endpoints": n_endpoints,
            "n_direct": n_direct,
            "n_via_surface": n_surface,
            "n_unmapped": n_missing,
            "n_joined": n_direct + n_surface,
            "join_fraction": round((n_direct + n_surface) / n_endpoints, 6)
            if n_endpoints else 0.0,
        }

    c.write_json_atomic(dst, top)
    c.write_json_atomic(meta_dst, meta)

    head = top[0] if top else {}
    print(
        f"    {dst.name}: {len(gaps)}→{len(top)} gaps "
        f"(diversity dropped {n_dropped}, missing-vel {n_missing}), "
        f"top priority={head.get('priority', 0):.4f}, "
        f"p95={p95:.4f}, {seconds:.2f}s"
    )


# ── CLI ─────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Component 6 Step 3 — re-rank C5 gaps by cutoff-local velocity"
    )
    parser.add_argument("--force", action="store_true",
                        help="Redo even if re-ranked files exist")
    parser.add_argument("--domain", choices=("NLP", "COVID"),
                        help="Single domain (default: both)")
    parser.add_argument("--cutoff", type=int,
                        help="Single cutoff year (default: all for domain)")
    parser.add_argument("--alpha", type=float,
                        help="Single alpha (default: all ALPHAS)")
    parser.add_argument("--legacy-endpoint", action="store_true",
                        help="Use the leaky (2022,2024) whole-corpus velocity path")
    parser.add_argument("--min-vel", type=float, default=0.0,
                        help="Minimum velocity; velocities below it are clamped "
                             "to it (default: 0.0, so negatives clamp to 0)")
    args = parser.parse_args()

    domains = [args.domain] if args.domain else list(c.CUTOFFS)
    alphas = [args.alpha] if args.alpha is not None else list(c.ALPHAS)
    t_start = time.time()

    for domain in domains:
        cutoffs = [args.cutoff] if args.cutoff is not None else list(c.cutoffs_for(domain))
        for cutoff in cutoffs:
            if cutoff not in c.cutoffs_for(domain):
                raise ValueError(
                    f"cutoff {cutoff} not valid for {domain}: {c.cutoffs_for(domain)}"
                )
            print(f"  {domain} cutoff={cutoff} "
                  f"{'[legacy]' if args.legacy_endpoint else '[corrected]'}: "
                  f"alphas={alphas}, min_vel={args.min_vel}")
            for alpha in alphas:
                _rerank_one(domain, cutoff, alpha, args.min_vel,
                            args.legacy_endpoint, args.force)

    print(f"\nDone. Total time: {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()
