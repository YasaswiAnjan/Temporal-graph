#!/usr/bin/env python3
"""
Component 6 — Step 2: cutoff-local entity velocity (reviewer change-package C2).

Reads:
  - validated (domain, cutoff) train views via component6.common.view()
  - the optional S2 citation cache via component6.common.load_citation_cache()

Produces (corrected mode, one file per (domain, cutoff)):
  - entity_velocity_{domain}_cutoff{c}.json
  - entity_velocity_{domain}_cutoff{c}_build_log.json

Produces (--legacy-endpoint, one file per domain):
  - entity_velocity_{domain}_legacy.json
  - entity_velocity_{domain}_legacy_build_log.json

For cutoff c and window length K, W(c) = [c-K+1, c] and

    vel_c(u) = 1/(K-1) * sum_{y=c-K+2}^{c} (n_y(u) - n_{y-1}(u))

which telescopes to (n_c(u) - n_{c-K+1}(u)) / (K-1).  n_y(u) is citation-weighted
when the cache is non-empty, otherwise a per-mention count of 1.  Every
canonical ID present in the train view is emitted, including velocity 0.0, so
the artifact is a complete lookup for the matching Component 5 gap file.
IDs are CUTOFF-LOCAL: they come only from view.entities, never from the
whole-corpus Component 2 tree (that tree is used only by --legacy-endpoint).

Usage:
    python3 component6/02_entity_velocity.py [--force] [--domain NLP|COVID]
        [--cutoff-year C] [--window-years K] [--legacy-endpoint]
"""

from __future__ import annotations

import argparse
import sys
import time
import tracemalloc
from pathlib import Path

# `component6` is a namespace package; make the project root importable so the
# frozen shared API is the single source of truth for paths/constants/IO.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import component6.common as c  # noqa: E402

DEFAULT_K = c.WINDOW_YEARS


# ── counting helpers ─────────────────────────────────────────────────────────
def _canonical_ids(records: list[dict]) -> list[str]:
    """Every non-empty canonical ID in the supplied records, sorted."""
    ids: set[str] = set()
    for rec in records:
        cid = str(rec.get("canonical_id", "") or "")
        if cid and cid != "None":
            ids.add(cid)
    return sorted(ids)


def _build_counts(records: list[dict],
                  citation_cache: dict[str, int]) -> dict[str, dict[int, float]]:
    """n_y[canonical_id][year].

    Citation-weighted when the cache is non-empty (n_y += cit(paper_id)),
    otherwise a mention count (n_y += 1).  Records without a usable ID, year
    or paper_id are ignored; canonical IDs in `records` but with no valid
    mention still appear in the returned mapping with an empty year map.
    """
    weighted = bool(citation_cache)
    counts: dict[str, dict[int, float]] = {}
    for rec in records:
        cid = str(rec.get("canonical_id", "") or "")
        if not cid or cid == "None":
            continue
        try:
            year = int(rec.get("year", 0))
        except (TypeError, ValueError):
            continue
        pid = rec.get("paper_id", "")
        if not pid:
            continue
        val = float(citation_cache.get(str(pid), 0)) if weighted else 1.0
        per_year = counts.setdefault(cid, {})
        per_year[year] = per_year.get(year, 0.0) + val
    return counts


# ── artifact writing ─────────────────────────────────────────────────────────
def _write_outputs(*, domain: str, cutoff: int | None, window: tuple[int, int],
                   k: int, legacy: bool, velocities: dict[str, float],
                   citation_cache: dict[str, int], seconds: float,
                   path: Path, log_path: Path,
                   provenance: str | None = None,
                   extra_log: dict | None = None) -> None:
    """Write the velocity payload and its build log atomically."""
    n = len(velocities)
    n_pos = sum(1 for v in velocities.values() if v > 0)
    n_neg = sum(1 for v in velocities.values() if v < 0)
    generated_at = time.strftime("%Y-%m-%dT%H:%M:%S")

    metadata = {
        "domain": domain,
        "cutoff": cutoff,                 # null in legacy mode
        "vel_window": [window[0], window[1]],
        "window_years": k,
        "citation_path": c.citation_path(domain),
        "n_entities": n,
        "n_with_positive_velocity": n_pos,
        "n_with_negative_velocity": n_neg,
        "legacy": legacy,
        "generated_at": generated_at,
        "seconds": round(seconds, 3),
    }
    if provenance:
        metadata["provenance"] = provenance

    # Machine payload → compact single-line JSON (indent=None is valid for json.dump).
    c.write_json_atomic(path, {"metadata": metadata, "velocities": velocities},
                        indent=None)  # type: ignore[arg-type]

    _, peak = tracemalloc.get_traced_memory()
    log = {
        "domain": domain,
        "cutoff": cutoff,
        "legacy": legacy,
        "vel_window": [window[0], window[1]],
        "window_years": k,
        "citation_path": metadata["citation_path"],
        "n_entities": n,
        "n_with_positive_velocity": n_pos,
        "n_with_negative_velocity": n_neg,
        "n_with_zero_velocity": n - n_pos - n_neg,
        "citation_cache_size": len(citation_cache),
        "build_seconds": round(seconds, 3),
        "peak_bytes": int(peak),
        "peak_mib": round(peak / 1024 / 1024, 2),
        "generated_at": generated_at,
    }
    if provenance:
        log["provenance"] = provenance
    if extra_log:
        log.update(extra_log)
    c.write_json_atomic(log_path, log, indent=None)  # type: ignore[arg-type]

    label = f"{domain} {cutoff if cutoff is not None else 'legacy'}"
    print(f"  {label}: {n} entities ({n_pos} pos / {n_neg} neg / "
          f"{n - n_pos - n_neg} zero)  window {window[0]}-{window[1]}  "
          f"{metadata['citation_path']}  {seconds:.2f}s  "
          f"peak {peak / 1024 / 1024:.1f} MiB")


# ── corrected (cutoff-local) mode ────────────────────────────────────────────
def _compute_corrected(domain: str, cutoff: int, k: int, force: bool) -> None:
    path = c.velocity_path(domain, cutoff)
    log_path = c.velocity_build_log_path(domain, cutoff)
    if path.exists() and not force:
        print(f"[SKIP] {domain} {cutoff}: velocity exists ({path}) — use --force to redo")
        return

    # Validate the view before reading a single entity.
    view = c.view(domain, cutoff)
    t0 = time.time()
    citation_cache = c.load_citation_cache(domain)
    records = view.entities                      # cutoff-local, validated
    counts = _build_counts(records, citation_cache)
    ids = _canonical_ids(records)
    window = c.velocity_window(cutoff, k)
    velocities = {
        cid: float(c.mean_of_deltas(counts.get(cid, {}), cutoff, k))
        for cid in ids
    }
    seconds = time.time() - t0

    _write_outputs(
        domain=domain, cutoff=cutoff, window=window, k=k, legacy=False,
        velocities=velocities, citation_cache=citation_cache, seconds=seconds,
        path=path, log_path=log_path,
        extra_log={"n_train_entity_records": len(records),
                   "n_cids_with_counts": sum(1 for cid in ids if counts.get(cid))},
    )


# ── legacy (leaky endpoint) mode ─────────────────────────────────────────────
def _compute_legacy(domain: str, k: int, force: bool) -> None:
    path = c.velocity_path(domain, None, legacy=True)
    log_path = c.velocity_build_log_path(domain, None, legacy=True)
    if path.exists() and not force:
        print(f"[SKIP] {domain} legacy: velocity exists ({path}) — use --force to redo")
        return

    t0 = time.time()
    records = c.load_whole_corpus_entities(domain)   # raises if missing
    citation_cache = c.load_citation_cache(domain)
    counts = _build_counts(records, citation_cache)
    ids = _canonical_ids(records)
    y1, y2 = c.LEGACY_WINDOW
    denom = float(y2 - y1)
    velocities = {
        cid: (float(counts.get(cid, {}).get(y2, 0.0))
              - float(counts.get(cid, {}).get(y1, 0.0))) / denom
        for cid in ids
    }
    seconds = time.time() - t0

    _write_outputs(
        domain=domain, cutoff=None, window=(y1, y2), k=k, legacy=True,
        velocities=velocities, citation_cache=citation_cache, seconds=seconds,
        path=path, log_path=log_path,
        provenance="whole-corpus; window overlaps holdout",
        extra_log={"n_whole_corpus_entity_records": len(records)},
    )


# ── main ─────────────────────────────────────────────────────────────────────
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Component 6 Step 2 — cutoff-local entity velocity",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--force", action="store_true",
                        help="Recompute even if the velocity JSON already exists")
    parser.add_argument("--domain", choices=["NLP", "COVID"],
                        help="Single domain (default: both)")
    parser.add_argument("--cutoff-year", type=int, default=None, metavar="C",
                        help="Single cutoff year (default: all cutoffs for the domain)")
    parser.add_argument("--window-years", type=int, default=DEFAULT_K, metavar="K",
                        help="Rolling window length K; W(c)=[c-K+1, c]")
    parser.add_argument("--legacy-endpoint", action="store_true",
                        help="Reproduce the old leaky whole-corpus (2022,2024) signal")
    args = parser.parse_args()

    if args.window_years < 2:
        parser.error(f"--window-years must be >= 2 (got {args.window_years})")

    tracemalloc.start()
    t_start = time.time()
    domains = [args.domain] if args.domain else list(c.CUTOFFS)

    if args.legacy_endpoint:
        for domain in domains:
            _compute_legacy(domain, args.window_years, args.force)
    else:
        for domain in domains:
            cutoffs = ((args.cutoff_year,) if args.cutoff_year is not None
                       else c.cutoffs_for(domain))
            for cutoff in cutoffs:
                _compute_corrected(domain, cutoff, args.window_years, args.force)

    elapsed = time.time() - t_start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"\nDone.  Total time: {elapsed:.1f}s   "
          f"Peak memory: {peak / 1024 / 1024:.1f} MiB")


if __name__ == "__main__":
    main()
