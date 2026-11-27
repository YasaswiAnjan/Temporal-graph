#!/usr/bin/env python3
"""
Component 7 — Export real Component 6 velocity to the dashboard CSV format.

Converts a per-cutoff entity-velocity JSON from Component 6 into the CSV the
Streamlit dashboard expects:

    dashboard/exports/citations_{nlp,covid-19}.csv

Schema: entity_id, year, citations

IMPORTANT: the CSV values are a *display proxy* reconstructed from C6's net
per-year velocity signal, not raw per-paper citation counts — the velocity
artifact stores only the net value. The signal itself is citation-weighted when
`citation_path` in the velocity metadata says "Semantic Scholar API"; read that
field at runtime instead of assuming. Earlier builds used mention velocity with
FALLBACK.txt flags; that mode is historical, not the current one.

Usage:
    python3 export_real_citations.py [--domain NLP|COVID] [--cutoff YEAR] [--force]

Input:
    component6/output/entity_velocity_{DOMAIN}_cutoff{CUTOFF}.json
Output:
    dashboard/exports/citations_{short}.csv
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import tracemalloc
from pathlib import Path

import pandas as pd

DASHBOARD_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DASHBOARD_DIR))
import config as dash_config  # noqa: E402  (path setup must precede import)

COMP6_OUT = DASHBOARD_DIR.parent / "component6" / "output"
EXPORT_DIR = DASHBOARD_DIR / "exports"

DOMAIN_CONFIG = {
    "NLP": {"short": "nlp", "pipeline": "NLP"},
    "COVID": {"short": "covid-19", "pipeline": "COVID"},
}


def export_domain(domain: str, cfg: dict, cutoff: int, force: bool) -> dict:
    """Export one domain's per-cutoff velocity as dashboard citation rows."""
    vp = COMP6_OUT / f"entity_velocity_{cfg['pipeline']}_cutoff{cutoff}.json"
    if not vp.exists():
        msg = f"missing {vp} — run component6/02_entity_velocity.py first"
        print(f"  [ERROR] {msg}")
        return {"error": msg}

    print(f"  Loading {domain} cutoff={cutoff} velocity…")
    with open(vp, encoding="utf-8") as fh:
        data = json.load(fh)

    meta = data.get("metadata", {})
    velocities = data.get("velocities", {})
    if meta.get("legacy") is True:
        msg = f"{vp.name} is the legacy (leaky) velocity file; refusing to export it"
        print(f"  [ERROR] {msg}")
        return {"error": msg}
    path_label = str(meta.get("citation_path", "unknown"))
    window = [int(y) for y in meta.get("vel_window", [])]
    if len(window) != 2 or window[1] <= window[0]:
        msg = f"{vp.name}: invalid vel_window {window}"
        print(f"  [ERROR] {msg}")
        return {"error": msg}
    start, end = window
    print(f"    → {len(velocities):,} entities with velocity")
    print(f"    → citation_path: {path_label}")
    print(f"    → window: {start}-{end}")

    # Proxy reconstruction: we only have the net per-year velocity, not raw
    # counts. Emit a start-year and end-year value consistent with the window.
    rows = []
    for cid, vel in velocities.items():
        val = float(vel)
        if val > 0:
            c_start = max(1, round(val))
            c_end = c_start + round(val * (end - start))
        else:
            c_start = c_end = 0
        rows.append({"entity_id": cid, "year": start, "citations": c_start})
        rows.append({"entity_id": cid, "year": end, "citations": c_end})

    df = (pd.DataFrame(rows)
          .drop_duplicates(subset=["entity_id", "year"], keep="last"))

    flag = COMP6_OUT / "citations" / f"{cfg['pipeline']}_FALLBACK.txt"
    stats = {
        "rows": len(df),
        "entities": int(df["entity_id"].nunique()),
        "citation_path": path_label,
        "fallback_active": flag.exists(),
        "cutoff": cutoff,
        "window": [start, end],
        "source_file": str(vp),
    }

    csv_path = EXPORT_DIR / f"citations_{cfg['short']}.csv"
    if csv_path.exists() and not force:
        print(f"  [SKIP] {csv_path.name} exists (use --force)")
    else:
        df.to_csv(csv_path, index=False)
        print(f"    → {csv_path.name}: {len(df)} rows, {stats['entities']:,} entities")
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Component 7 — export real C6 per-cutoff velocity to dashboard CSV"
    )
    parser.add_argument("--domain", choices=list(DOMAIN_CONFIG),
                        help="single domain (default: both)")
    parser.add_argument("--cutoff", type=int,
                        help="cutoff year (default: latest evaluated cutoff per domain)")
    parser.add_argument("--force", action="store_true",
                        help="redo even if the CSV exists")
    args = parser.parse_args()

    tracemalloc.start()
    t_start = time.time()
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    domains = [args.domain] if args.domain else list(DOMAIN_CONFIG)
    total_rows = 0
    total_entities = 0
    for domain in domains:
        cutoff = args.cutoff or dash_config.C6_LATEST_CUTOFF[domain]
        print(f"\n{'=' * 50}")
        print(f"  {domain} ({DOMAIN_CONFIG[domain]['short']}) cutoff={cutoff}")
        print(f"{'=' * 50}")
        s = export_domain(domain, DOMAIN_CONFIG[domain], cutoff, args.force)
        if "error" not in s:
            total_rows += s["rows"]
            total_entities += s["entities"]
            print(f"    citation_path: {s['citation_path']}")
            print(f"    fallback_active: {s['fallback_active']}")

    elapsed = time.time() - t_start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"\n{'=' * 50}")
    print(f"  Done.  Total time: {elapsed:.1f}s   Peak memory: {peak / 1024 / 1024:.1f} MiB")
    print(f"  Citation rows: {total_rows:,}  Entities: {total_entities:,}")
    print(f"{'=' * 50}")


if __name__ == "__main__":
    main()
