#!/usr/bin/env python3
"""Bounded, targeted title-search fill for citation years that drive corrected windows.

Only NLP papers from 2019 (cutoff-2021 window endpoint) and 2022 (partial gap)
are filled; the rest are already >=88% covered. Writes back into the staged
citation cache and updates the coverage sidecar. Never fabricates counts.
"""
from __future__ import annotations

import importlib.util
import json
import os
import time
from pathlib import Path

ROOT = Path("/Users/anjan/Desktop/sdp")
os.environ["S2_API_KEY"] = (Path.home() / ".config/semantic-scholar/api_key").read_text().strip()
os.environ["COMP6_OUTPUT_DIR"] = str(ROOT / ".planning/2026-11-27-component6-citations/staging")

spec = importlib.util.spec_from_file_location("c6fetch", ROOT / "component6/01_fetch_citations.py")
fetch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetch)
c = fetch.c

TARGET_YEARS = {"2019", "2022"}
MAX_REQUESTS = 700
MAX_SECONDS = 1500

cache_path = c.citation_cache_path("NLP")
cov_path = c.citation_coverage_path("NLP")
cache = {str(k): int(v) for k, v in c.load_json(cache_path).items() if v is not None}
ext = c.load_json(c.COMP2_OUT / "NLP_extracted.json")
if isinstance(ext, dict):
    ext = list(ext.values())
todo = []
for rec in ext:
    pid = str(rec.get("paper_id", ""))
    title = str(rec.get("title", "")).strip()
    if pid and pid not in cache and title and str(rec.get("year", "")) in TARGET_YEARS:
        todo.append((pid, title))
todo.sort()

print(f"Targeted fill: {len(todo)} NLP papers in years {sorted(TARGET_YEARS)}", flush=True)
state = {"n": 0}
t0 = time.time()
added = 0
for i, (pid, title) in enumerate(todo, 1):
    if state["n"] >= MAX_REQUESTS or time.time() - t0 > MAX_SECONDS:
        print(f"Stopped at {i - 1}/{len(todo)} (request/time budget)", flush=True)
        break
    cnt = fetch._search_citation_count(title, state, 0)
    if cnt is not None:
        cache[pid] = cnt
        added += 1
    if i % 50 == 0:
        print(f"  {i}/{len(todo)} tried, {added} added, "
              f"{state['n']} HTTP attempts, {time.time() - t0:.0f}s", flush=True)
    time.sleep(1.0)

c.write_json_atomic(cache_path, cache, indent=None)  # type: ignore[arg-type]
cov = c.load_json(cov_path)
cov["n_title_resolved"] = int(cov.get("n_title_resolved", 0)) + added
cov["n_resolved"] = len(cache)
cov["n_unresolved"] = cov["n_papers"] - len(cache)
cov["coverage_fraction"] = round(len(cache) / cov["n_papers"], 4)
cov["fetch_paths"] = ["batch-external-id", "title-search (targeted years)"]
cov["title_fallback_years"] = sorted(TARGET_YEARS)
cov["citation_path"] = "Semantic Scholar API (citation-weighted)"
c.write_json_atomic(cov_path, cov, indent=None)  # type: ignore[arg-type]
print(f"DONE: +{added} counts, cache now {len(cache)}/{cov['n_papers']} "
      f"({cov['coverage_fraction'] * 100:.1f}%), {state['n']} HTTP attempts, "
      f"{time.time() - t0:.0f}s", flush=True)
