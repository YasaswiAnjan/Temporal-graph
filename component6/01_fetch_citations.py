#!/usr/bin/env python3
"""
Component 6 — Step 1: Fetch per-paper citation counts from Semantic Scholar API.

Two fetch paths, in order:
  1. Batch lookup by external ID (POST /graph/v1/paper/batch), 50 ids per call:
       NLP    -> "ACL:<paper_id>"  (ACL Anthology ids in extracted.json)
       COVID  -> "DOI:<doi>"       (doi from data_collection's sampled corpus)
     This collapses ~4,000 lookups into ~80 requests and is the primary path.
  2. Single title search (GET /graph/v1/paper/search) for any paper the batch
     path could not resolve. Controlled by --title-fallback / --max-title-fallback.

Every HTTP attempt counts against --max-requests. The cap can be disabled with
--max-requests 0 only when S2_API_KEY is set. 429 responses are retried with
bounded exponential backoff instead of being treated as immediate failure — a
working but rate-limited key must not be mistaken for an unreachable API.

If the API is genuinely unreachable, writes empty caches + a fallback flag and
exits 0 — downstream stages then use mention velocity. Counts are never
fabricated. A sidecar {domain}_citation_coverage.json records resolution counts.

Usage:
    python3 component6/01_fetch_citations.py [--force] [--domain NLP|COVID]
        [--max-requests N] [--title-fallback] [--max-title-fallback N]
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any

import requests

# Use the frozen shared API for all paths/IO so staging (COMP6_OUTPUT_DIR)
# works and nothing is written outside component6.common.output_dir().
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import component6.common as c  # noqa: E402

# ── S2 API constants (from data_collection/scripts/02_collect_semantic_scholar.py) ──

API_KEY = os.environ.get("S2_API_KEY")
HEADERS = {"x-api-key": API_KEY} if API_KEY else {}
SEARCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
BATCH_URL = "https://api.semanticscholar.org/graph/v1/paper/batch"
REQUEST_DELAY = 1.0 if API_KEY else 3.5  # seconds between single search requests
DEFAULT_MAX_REQUESTS = 25
BATCH_SIZE = 50          # verified working size for this key (50 -> 88-92% resolved)
BATCH_DELAY = 1.5        # pacing between batch calls
MAX_RETRIES = 6          # bounded 429 backoff per request
BACKOFF_BASE = 4.0
BACKOFF_CAP = 25.0
COVID_DOI_SOURCE = c.PROJECT_ROOT / "data_collection" / "data" / "covid" / "covid_corpus_sampled.json"


# ── generic HTTP with bounded 429 retry ─────────────────────────────────────

def _s2_request(state: dict[str, int], cap: int, method: str, url: str,
                *, tries: int = MAX_RETRIES, **kwargs: Any) -> requests.Response | None:
    """Issue one logical request, retrying 429s with bounded backoff.

    Returns the Response for any terminal HTTP status (including a final 429)
    or None when the request budget ran out / every attempt errored. Each HTTP
    attempt increments the shared counter, so --max-requests remains a hard cap.
    """
    for attempt in range(tries):
        if cap and state["n"] >= cap:
            return None
        state["n"] += 1
        try:
            resp = requests.request(method, url, headers=HEADERS, timeout=60, **kwargs)
            if resp.status_code == 200:
                return resp
            if resp.status_code != 429:
                return resp
            if attempt < tries - 1:
                wait = min(BACKOFF_BASE * (2 ** attempt), BACKOFF_CAP)
                print(f"    [429] attempt {attempt + 1}/{tries}, backoff {wait:.0f}s")
                time.sleep(wait)
        except requests.RequestException as exc:
            if attempt == tries - 1:
                print(f"    [ERROR] request failed after {tries} attempts: {exc}")
    return None


# ── helpers ──────────────────────────────────────────────────────────────────

def _extract_unique_paper_ids(entities: list[dict]) -> set[str]:
    """Return the set of unique paper_ids mentioned in entities.json."""
    pids: set[str] = set()
    for e in entities:
        pid = e.get("paper_id", "")
        if pid:
            pids.add(pid)
    return pids


def _build_title_lookup(extracted: list[dict], paper_ids: set[str]) -> dict[str, str]:
    """Return {paper_id: title} for the given paper_ids from extracted.json."""
    lookup: dict[str, str] = {}
    for rec in extracted:
        pid = rec.get("paper_id", "")
        if pid in paper_ids and pid not in lookup:
            title = str(rec.get("title", "")).strip()
            if title:
                lookup[pid] = title
    return lookup


def _doi_lookup(domain: str) -> dict[str, str]:
    """{paper_id: bare DOI} for COVID papers, from the sampled corpus file."""
    if domain != "COVID" or not COVID_DOI_SOURCE.exists():
        return {}
    data = c.load_json(COVID_DOI_SOURCE)
    if isinstance(data, dict):
        data = list(data.values())
    out: dict[str, str] = {}
    for rec in data:
        pid = str(rec.get("paper_id", ""))
        doi = str(rec.get("doi") or "").strip()
        doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi).strip()
        if pid and doi:
            out[pid] = doi
    return out


def _external_id_map(domain: str, paper_ids: set[str]) -> tuple[dict[str, str], set[str]]:
    """Return ({paper_id: S2 external id}, {paper_id needing title fallback})."""
    if domain == "NLP":
        return {pid: f"ACL:{pid}" for pid in paper_ids}, set()
    doi = _doi_lookup(domain)
    mapped = {pid: f"DOI:{d}" for pid, d in doi.items() if pid in paper_ids}
    need_title = set(paper_ids) - set(mapped)
    return mapped, need_title


def _search_citation_count(title: str, state: dict[str, int], cap: int) -> int | None:
    """Resolve one title via S2 search; None when unresolved or budget exhausted."""
    resp = _s2_request(
        state, cap, "get", SEARCH_URL,
        params={"query": title, "fields": "paperId,citationCount", "limit": 1},
    )
    if resp is not None and resp.status_code == 200:
        for row in resp.json().get("data", []) or []:
            cnt = row.get("citationCount")
            if cnt is not None:
                return int(cnt)
    return None


def _fetch_batch(mapped: dict[str, str], state: dict[str, int], cap: int,
                 passes: int = 2) -> tuple[dict[str, int], list[str]]:
    """Batch-resolve external ids; return (citations, unresolved paper_ids).

    A chunk that fails all 429 retries is retried in a later pass after a
    cooldown instead of being abandoned — the key is intermittent, not down.
    """
    citations: dict[str, int] = {}
    unresolved = set(mapped)
    for p in range(passes):
        if not unresolved:
            break
        if p:
            print(f"  [BATCH] pass {p + 1}: retrying {len(unresolved)} unresolved "
                  f"ids after a 30s cooldown")
            time.sleep(30)
        ids = sorted(unresolved)
        still: set[str] = set()
        for i in range(0, len(ids), BATCH_SIZE):
            chunk = ids[i:i + BATCH_SIZE]
            resp = _s2_request(
                state, cap, "post", BATCH_URL,
                json={"ids": [mapped[pid] for pid in chunk]},
                params={"fields": "paperId,citationCount"},
            )
            if resp is None:
                still.update(chunk)
                if cap and state["n"] >= cap:
                    still.update(ids[i + BATCH_SIZE:])
                    print(f"  [BATCH] pass {p + 1} at {i}/{len(ids)}: request budget exhausted")
                    break
                # Transient retry exhaustion — keep going with the next chunk;
                # this chunk is retried in the next pass after a cooldown.
                print(f"  [BATCH] pass {p + 1} at {i}/{len(ids)}: chunk failed all "
                      f"retries; continuing (will retry in a later pass)")
                continue
            if resp.status_code != 200:
                still.update(chunk)
                print(f"  [BATCH] pass {p + 1} at {i}/{len(ids)}: HTTP {resp.status_code}")
                continue
            rows = resp.json()
            if not isinstance(rows, list):
                rows = []
            for pid, row in zip(chunk, rows):
                if isinstance(row, dict) and row.get("citationCount") is not None:
                    citations[pid] = int(row["citationCount"])
                else:
                    still.add(pid)
            done = min(i + BATCH_SIZE, len(ids))
            print(f"  [BATCH] pass {p + 1}: {done}/{len(ids)} sent, "
                  f"{len(citations)} resolved, {len(still)} still unresolved")
            time.sleep(BATCH_DELAY)
        unresolved = still
    return citations, sorted(unresolved)


def _fetch_titles(unresolved: list[str], title_lookup: dict[str, str],
                  state: dict[str, int], cap: int, limit: int,
                  ) -> tuple[dict[str, int], list[str]]:
    """Title-search fallback for unresolved ids, bounded by `limit`."""
    citations: dict[str, int] = {}
    remaining: list[str] = []
    todo = [pid for pid in unresolved if pid in title_lookup]
    if limit:
        todo = todo[:limit]
    for i, pid in enumerate(todo, 1):
        cnt = _search_citation_count(title_lookup[pid], state, cap)
        if cnt is not None:
            citations[pid] = cnt
        else:
            remaining.append(pid)
        if i % 50 == 0 or i == len(todo):
            print(f"  [TITLE] {i}/{len(todo)} tried, "
                  f"{len(citations)} resolved, {len(remaining)} still missing")
        time.sleep(REQUEST_DELAY)
    remaining.extend(pid for pid in unresolved if pid not in title_lookup)
    return citations, remaining


# ── main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Component 6 Step 1 — fetch per-paper citation counts from S2 API",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--force", action="store_true",
                        help="Refetch even if citation cache already exists")
    parser.add_argument("--domain", choices=["NLP", "COVID"],
                        help="Single domain (default: both NLP and COVID)")
    parser.add_argument("--max-requests", type=int, default=DEFAULT_MAX_REQUESTS,
                        metavar="N",
                        help="Hard cap on total S2 HTTP requests; 0 disables it "
                             "only when S2_API_KEY is set")
    parser.add_argument("--title-fallback", action="store_true",
                        help="Title-search any paper the batch lookup could not resolve")
    parser.add_argument("--max-title-fallback", type=int, default=1500, metavar="N",
                        help="Cap on title-search fallback requests (0 disables)")
    args = parser.parse_args()

    if args.max_requests < 0 or args.max_title_fallback < 0:
        parser.error("request caps must be >= 0")
    if args.max_requests == 0 and not API_KEY:
        parser.error("--max-requests 0 requires S2_API_KEY to be set")

    tracemalloc.start()
    t_start = time.time()
    domains = [args.domain] if args.domain else ["NLP", "COVID"]
    state = {"n": 0}  # shared request counter across probe + all domains
    cap = args.max_requests

    c.citations_dir().mkdir(parents=True, exist_ok=True)

    api_reachable = _probe_api(state, cap)
    if not api_reachable:
        for domain in domains:
            _write_fallback([domain])
        _report_done(t_start, "FALLBACK: S2 API unreachable — mention velocity will be used")
        return

    for domain in domains:
        _fetch_domain(domain, args.force, state, cap,
                      args.title_fallback, args.max_title_fallback)

    elapsed = time.time() - t_start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"\nDone.  Total time: {elapsed:.1f}s   Peak memory: {peak / 1024 / 1024:.1f} MiB")


def _probe_api(state: dict[str, int], cap: int) -> bool:
    """Reachability probe via the batch endpoint (the one that works with this key).

    A 429 is retried, so an intermittent key is not mistaken for an unreachable
    API.  Search is only a secondary fallback for the probe.
    """
    if cap and state["n"] >= cap:
        print("API probe: SKIPPED (--max-requests budget exhausted)")
        return False
    resp = _s2_request(
        state, cap, "post", BATCH_URL,
        json={"ids": ["ACL:2022.naacl-main.202"]},
        params={"fields": "paperId,citationCount"},
    )
    ok = resp is not None and resp.status_code == 200
    if not ok:
        resp = _s2_request(
            state, cap, "get", SEARCH_URL,
            params={"query": "the", "fields": "paperId", "limit": 1},
        )
        ok = resp is not None and resp.status_code == 200
    print(f"API probe: {'reachable' if ok else 'UNREACHABLE'} "
          f"(status={resp.status_code if resp is not None else 'no response'})")
    return ok


def _fetch_domain(domain: str, force: bool, state: dict[str, int], cap: int,
                  title_fallback: bool, max_title_fallback: int) -> None:
    """Fetch citation counts for one domain, cache to disk, record coverage."""
    ent_path = c.COMP2_OUT / f"{domain}_entities.json"
    ext_path = c.COMP2_OUT / f"{domain}_extracted.json"
    cache_path = c.citation_cache_path(domain)
    fallback_flag = c.fallback_flag_path(domain)

    for p in [ent_path, ext_path]:
        if not p.exists():
            raise FileNotFoundError(f"Component 2 input missing: {p}")

    if cache_path.exists() and not force and not fallback_flag.exists():
        print(f"[SKIP] {domain}: citation cache exists ({cache_path}) — use --force to refetch")
        return

    # A flag from an earlier run must never block a successful new fetch.
    fallback_flag.unlink(missing_ok=True)

    print(f"\n{'=' * 50}")
    print(f"  Domain: {domain}  —  fetching citation counts from S2 API")
    print(f"{'=' * 50}")

    entities = c.load_json(ent_path)
    extracted = c.load_json(ext_path)
    if isinstance(entities, dict):
        entities = list(entities.values())
    if isinstance(extracted, dict):
        extracted = list(extracted.values())

    paper_ids = _extract_unique_paper_ids(entities)
    title_lookup = _build_title_lookup(extracted, paper_ids)
    print(f"  Unique paper_ids: {len(paper_ids)}; with titles: {len(title_lookup)}")
    if not paper_ids:
        print("  [WARNING] No paper ids — switching to mention-velocity fallback")
        _write_fallback([domain])
        return

    mapped, need_title = _external_id_map(domain, paper_ids)
    print(f"  Batch ids: {len(mapped)} ({domain} external-id path); "
          f"title fallback candidates: {len(need_title)}")

    citations, unresolved = _fetch_batch(mapped, state, cap)
    batch_resolved = len(citations)

    if title_fallback and unresolved:
        extra, still = _fetch_titles(unresolved, title_lookup, state, cap,
                                     max_title_fallback)
        citations.update(extra)
        unresolved = still
    else:
        print(f"  [TITLE] fallback not requested; {len(unresolved)} papers stay unresolved")

    c.write_json_atomic(cache_path, citations, indent=None)  # type: ignore[arg-type]

    coverage = {
        "domain": domain,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "api_key_used": bool(API_KEY),
        "fetch_paths": ["batch-external-id"] + (["title-search"] if title_fallback else []),
        "n_papers": len(paper_ids),
        "n_batch_resolved": batch_resolved,
        "n_title_resolved": len(citations) - batch_resolved,
        "n_resolved": len(citations),
        "n_unresolved": len(unresolved),
        "coverage_fraction": round(len(citations) / len(paper_ids), 4) if paper_ids else 0.0,
        "citation_path": "Semantic Scholar API (citation-weighted)" if citations
                         else "mention-velocity (fallback; empty S2 cache)",
        "unresolved_paper_ids_sample": sorted(unresolved)[:25],
    }
    c.write_json_atomic(c.citation_coverage_path(domain), coverage, indent=None)  # type: ignore[arg-type]

    print(f"\n  Saved {len(citations)}/{len(paper_ids)} citation counts "
          f"({coverage['coverage_fraction'] * 100:.1f}% coverage) to {cache_path}")
    print(f"  Coverage provenance: {c.citation_coverage_path(domain)}")


def _write_fallback(domains: list[str]) -> None:
    """Write empty citation caches + fallback flags for the given domains."""
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    for domain in domains:
        cache_path = c.citation_cache_path(domain)
        fallback_path = c.fallback_flag_path(domain)
        c.write_json_atomic(cache_path, {}, indent=None)  # type: ignore[arg-type]
        fallback_path.write_text(
            f"S2 API unreachable at {ts}\n"
            f"Using mention-velocity fallback for {domain}.\n"
            f"To retry API fetch: delete {fallback_path} and re-run with --force."
        )
        print(f"  [FALLBACK] {domain}: wrote empty cache + fallback flag")


def _report_done(t_start: float, message: str) -> None:
    """Print final timing and exit."""
    elapsed = time.time() - t_start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"\n{message}")
    print(f"Done.  Total time: {elapsed:.1f}s   Peak memory: {peak / 1024 / 1024:.1f} MiB")


if __name__ == "__main__":
    main()
