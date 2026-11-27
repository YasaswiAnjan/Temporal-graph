#!/usr/bin/env python3
"""
Component 7 — Export real Component 5 cutoff-local embeddings to dashboard CSVs.

C5 was rebuilt 2026-11-27 on cutoff-local views. Its embedding artifacts are
per (domain, cutoff), not the old whole-corpus files:

    component5/output/embeddings/structural/{DOMAIN}_{CUTOFF}_struct_{YEAR}.npy
    component5/output/embeddings/structural/{DOMAIN}_{CUTOFF}_struct_{YEAR}_id_map.json
    component5/output/embeddings/semantic/{DOMAIN}_{CUTOFF}_sem.npy
    component5/output/embeddings/semantic/{DOMAIN}_{CUTOFF}_sem_id_map.json

Output (one set per cutoff, so every tab uses the same ID space):

    exports/node2vec_{short}_cutoff{CUTOFF}_{YEAR}.csv
    exports/specter2_{short}_cutoff{CUTOFF}.csv          # time-independent

Schema: entity_id, dim_0, dim_1, ... (128-d structural / 768-d semantic).

The old whole-corpus CSVs (node2vec_{short}_{year}.csv, specter2_{short}_{year}.csv)
are superseded. Use --prune-legacy to remove them after the new files verify.

Usage:
    python3 export_real_embeddings.py [--domain NLP|COVID] [--force] [--prune-legacy]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import tracemalloc
from pathlib import Path

import numpy as np
import pandas as pd

DASHBOARD_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DASHBOARD_DIR))
import config as dash_config  # noqa: E402  (path setup must precede import)

COMP5_ROOT = DASHBOARD_DIR.parent / "component5"
STRUCT_DIR = COMP5_ROOT / "output" / "embeddings" / "structural"
SEM_DIR = COMP5_ROOT / "output" / "embeddings" / "semantic"
EXPORT_DIR = DASHBOARD_DIR / "exports"

DOMAIN_CONFIG = {
    "NLP": {"short": "nlp", "first_year": 2018},
    "COVID": {"short": "covid-19", "first_year": 2019},
}

# Tolerance for a CSV round-trip of float32 vectors (decimal text rounding).
MAX_ROUNDTRIP_DIFF = 1e-5


def _matrix_to_frame(matrix: np.ndarray, id_map: dict[str, int]) -> pd.DataFrame:
    """Rebuild the row order from {canonical_id: row_index} and attach the id column."""
    if matrix.ndim != 2:
        raise ValueError(f"expected a 2-D matrix, got shape {matrix.shape}")
    n_rows = matrix.shape[0]
    ids: list[str | None] = [None] * n_rows
    for cid, idx in id_map.items():
        idx = int(idx)
        if idx < 0 or idx >= n_rows:
            raise ValueError(f"id_map index {idx} out of range for {n_rows} rows")
        if ids[idx] is not None:
            raise ValueError(f"duplicate id_map index {idx}")
        ids[idx] = cid
    if any(i is None for i in ids):
        raise ValueError("id_map does not cover every matrix row")

    df = pd.DataFrame(matrix, columns=[f"dim_{i}" for i in range(matrix.shape[1])])
    df.insert(0, "entity_id", ids)
    return df


def _write_and_verify(df: pd.DataFrame, matrix: np.ndarray, path: Path, force: bool) -> dict:
    if path.exists() and not force:
        return {"path": path.name, "rows": len(df), "written": False, "max_diff": None}
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    back = pd.read_csv(path)
    diff = float(np.max(np.abs(back[df.columns[1:]].to_numpy() - matrix)))
    if not np.isfinite(diff) or diff > MAX_ROUNDTRIP_DIFF:
        raise ValueError(f"{path.name}: CSV round-trip diff {diff} > {MAX_ROUNDTRIP_DIFF}")
    return {"path": path.name, "rows": len(df), "written": True, "max_diff": diff}


def export_cutoff(domain: str, cfg: dict, cutoff: int, force: bool) -> dict:
    """Export one (domain, cutoff) pair. Returns a stats dict (possibly with 'error')."""
    stem = domain
    written: list[dict] = []
    errors: list[str] = []

    years = [y for y in dash_config.YEARS_ALL
             if cfg["first_year"] <= y <= cutoff]
    for year in years:
        npy = STRUCT_DIR / f"{stem}_{cutoff}_struct_{year}.npy"
        idmap = STRUCT_DIR / f"{stem}_{cutoff}_struct_{year}_id_map.json"
        if not npy.exists() or not idmap.exists():
            errors.append(f"missing structural artifact for {domain} {cutoff}/{year}")
            continue
        matrix = np.load(npy).astype(np.float32)
        if matrix.shape[1] != dash_config.EMB_DIM:
            errors.append(f"{npy.name}: width {matrix.shape[1]} != {dash_config.EMB_DIM}")
            continue
        id_map = json.loads(idmap.read_text(encoding="utf-8"))
        try:
            df = _matrix_to_frame(matrix, id_map)
            out = EXPORT_DIR / f"node2vec_{cfg['short']}_cutoff{cutoff}_{year}.csv"
            written.append(_write_and_verify(df, matrix, out, force))
        except (ValueError, OSError) as exc:
            errors.append(str(exc))

    sem_npy = SEM_DIR / f"{stem}_{cutoff}_sem.npy"
    sem_idmap = SEM_DIR / f"{stem}_{cutoff}_sem_id_map.json"
    if not sem_npy.exists() or not sem_idmap.exists():
        errors.append(f"missing semantic artifact for {domain} {cutoff}")
    else:
        matrix = np.load(sem_npy).astype(np.float32)
        id_map = json.loads(sem_idmap.read_text(encoding="utf-8"))
        try:
            df = _matrix_to_frame(matrix, id_map)
            out = EXPORT_DIR / f"specter2_{cfg['short']}_cutoff{cutoff}.csv"
            written.append(_write_and_verify(df, matrix, out, force))
        except (ValueError, OSError) as exc:
            errors.append(str(exc))

    return {
        "domain": domain,
        "cutoff": cutoff,
        "files": written,
        "errors": errors,
        "max_diff": max((w["max_diff"] for w in written if w["max_diff"] is not None),
                        default=0.0),
    }


def prune_legacy() -> list[str]:
    """Delete superseded whole-corpus CSVs after the new exports verified."""
    removed = []
    for short in {c["short"] for c in DOMAIN_CONFIG.values()}:
        patterns = [f"node2vec_{short}_[0-9]*.csv", f"specter2_{short}_[0-9]*.csv"]
        for pat in patterns:
            for path in sorted(EXPORT_DIR.glob(pat)):
                path.unlink()
                removed.append(path.name)
    return removed


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Component 7 — export cutoff-local C5 embeddings to dashboard CSVs"
    )
    parser.add_argument("--domain", choices=list(DOMAIN_CONFIG),
                        help="single domain (default: both)")
    parser.add_argument("--force", action="store_true",
                        help="overwrite existing CSVs and re-verify them")
    parser.add_argument("--prune-legacy", action="store_true",
                        help="delete superseded whole-corpus CSVs after successful export")
    args = parser.parse_args()

    tracemalloc.start()
    t_start = time.time()
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    domains = [args.domain] if args.domain else list(DOMAIN_CONFIG)
    all_stats = []
    for domain in domains:
        cfg = DOMAIN_CONFIG[domain]
        for cutoff in dash_config.VALIDATION_CUTOFFS[domain]:
            print(f"\n{'=' * 52}")
            print(f"  {domain} cutoff={cutoff} ({cfg['short']})")
            print(f"{'=' * 52}")
            stats = export_cutoff(domain, cfg, cutoff, args.force)
            all_stats.append(stats)
            for w in stats["files"]:
                action = "wrote" if w["written"] else "exists"
                diff = "" if w["max_diff"] is None else f"  max_diff={w['max_diff']:.2e}"
                print(f"    [{action:5}] {w['path']}: {w['rows']:,} rows{diff}")
            for err in stats["errors"]:
                print(f"    [ERROR] {err}")

    errors = [e for s in all_stats for e in s["errors"]]
    n_files = sum(len(s["files"]) for s in all_stats)
    max_diff = max((s["max_diff"] for s in all_stats), default=0.0)

    print(f"\n{'=' * 52}")
    if not errors:
        print(f"  OK: {n_files} CSVs, max round-trip diff {max_diff:.2e}")
        if args.prune_legacy:
            removed = prune_legacy()
            print(f"  Pruned {len(removed)} legacy CSV(s): {', '.join(removed) or 'none'}")
    else:
        print(f"  FAILED: {len(errors)} error(s); legacy CSVs left untouched")
        for err in errors:
            print(f"    - {err}")
    elapsed = time.time() - t_start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"  Time: {elapsed:.1f}s   Peak memory: {peak / 1024 / 1024:.1f} MiB")
    print(f"{'=' * 52}")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
