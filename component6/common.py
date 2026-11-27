#!/usr/bin/env python3
"""Shared paths, constants and validated input views for Component 6.

Every stage imports this module so stage scripts agree on:
  * the staging-capable output root (``COMP6_OUTPUT_DIR``),
  * the cutoff-local input views (``COMP6_CANONICAL_SOURCE``, default
    ``preprocessing/output``), which are the ONLY valid source of canonical IDs,
  * artifact filename helpers for each stage,
  * the reviewer's frozen constants: K=3 rolling window, alpha=0 headline,
    strict-hit top-75 evaluation, >=10 seeds, P95 velocity cap and the
    two-pairs-per-entity diversity cap.

The S2 citation path is optional.  Its availability is decided by
``citation_path()`` from the cache + FALLBACK.txt flag, never guessed.
No stage may write outside the active output root.
"""
from __future__ import annotations

import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import component5.common as c5  # noqa: E402  (path setup must precede import)

COMP6_ROOT = PROJECT_ROOT / "component6"
DEFAULT_OUTPUT_DIR = COMP6_ROOT / "output"
PREPROC_OUT = PROJECT_ROOT / "preprocessing" / "output"
COMP2_OUT = PROJECT_ROOT / "component2_entity_relation_extraction" / "output"

CUTOFFS: dict[str, tuple[int, ...]] = {
    "NLP": (2021, 2022, 2023),
    "COVID": (2020, 2021, 2022),
}
ALPHAS: tuple[float, ...] = (0.0, 0.25, 0.5, 0.75, 1.0)
WINDOW_YEARS = 3
LEGACY_WINDOW = (2022, 2024)
TOP_K_EVAL = 75                      # reviewer C5 / frozen C5 convention
RANDOM_SEEDS: tuple[int, ...] = tuple(range(1, 11))  # >=10 seeds
HEADLINE_ALPHA = 0.0                 # reviewer C9
FUSION_CONTROL_ALPHA = 0.5
MAX_PAIRS_PER_ENTITY = 2             # reviewer C2 diversity cap
SEED = 42


# ── runtime configuration ──────────────────────────────────────────────────
def output_dir() -> Path:
    """Active output root. Override with COMP6_OUTPUT_DIR to stage a rebuild."""
    return Path(os.environ.get("COMP6_OUTPUT_DIR") or DEFAULT_OUTPUT_DIR).resolve()


def canonical_source() -> Path:
    """Root of the C1 cutoff views. Never inferred from whole-corpus files."""
    return Path(os.environ.get("COMP6_CANONICAL_SOURCE") or PREPROC_OUT).resolve()


def _configure_c5() -> None:
    """Point C5's validated CutoffView at the same views C6 is using."""
    os.environ.setdefault("COMP5_CANONICAL_SOURCE", str(canonical_source()))


def cutoffs_for(domain: str) -> tuple[int, ...]:
    return CUTOFFS[domain]


def view(domain: str, cutoff: int) -> Any:
    """Return a fully validated (domain, cutoff) train/test view."""
    _configure_c5()
    if cutoff not in cutoffs_for(domain):
        raise ValueError(f"cutoff {cutoff} not valid for {domain}: {cutoffs_for(domain)}")
    v = c5.CutoffView(domain, cutoff)
    v.validate()
    return v


def validate_views(domains: Iterable[str] | None = None) -> int:
    """Validate all views up front so no stage can proceed on a leaky input."""
    count = 0
    for domain in (domains or CUTOFFS):
        for cutoff in cutoffs_for(domain):
            view(domain, cutoff)
            count += 1
    return count


# ── aliases for shared IO/naming ───────────────────────────────────────────
load_json = c5.load_json
write_json_atomic = c5.write_json_atomic
alpha_str = c5.alpha_str
pair_key = c5.pair_key


# ── artifact paths ─────────────────────────────────────────────────────────
def citations_dir() -> Path:
    return output_dir() / "citations"


def citation_cache_path(domain: str) -> Path:
    return citations_dir() / f"{domain}_paper_citations.json"


def fallback_flag_path(domain: str) -> Path:
    return citations_dir() / f"{domain}_FALLBACK.txt"


def citation_coverage_path(domain: str) -> Path:
    """Provenance sidecar: how many papers were resolved into the citation cache."""
    return citations_dir() / f"{domain}_citation_coverage.json"


def velocity_path(domain: str, cutoff: int | None = None, *, legacy: bool = False) -> Path:
    """Per-cutoff velocity file; legacy holds the leaky (2022,2024) endpoint path."""
    if legacy:
        return output_dir() / f"entity_velocity_{domain}_legacy.json"
    if cutoff is None:
        raise ValueError("cutoff is required for corrected velocity files")
    return output_dir() / f"entity_velocity_{domain}_cutoff{cutoff}.json"


def velocity_build_log_path(domain: str, cutoff: int | None = None, *,
                            legacy: bool = False) -> Path:
    stem = velocity_path(domain, cutoff, legacy=legacy).stem
    return output_dir() / f"{stem}_build_log.json"


def rerank_dir(*, legacy: bool = False) -> Path:
    return output_dir() / ("reranked_legacy" if legacy else "reranked")


def rerank_path(domain: str, cutoff: int, alpha: float, *, legacy: bool = False) -> Path:
    return rerank_dir(legacy=legacy) / f"{domain}_{cutoff}_alpha{alpha_str(alpha)}.json"


def rerank_meta_path(domain: str, cutoff: int, alpha: float, *,
                     legacy: bool = False) -> Path:
    return rerank_dir(legacy=legacy) / (
        f"{domain}_{cutoff}_alpha{alpha_str(alpha)}_meta.json")


def ablation_path(domain: str) -> Path:
    return output_dir() / f"ablation_velocity_{domain}.json"


def ablation_md_path(domain: str) -> Path:
    return output_dir() / f"ablation_velocity_{domain}.md"


def top_gaps_path(domain: str) -> Path:
    """Top velocity gaps at the latest EVALUATED cutoff (not year 2024)."""
    return output_dir() / f"top_velocity_gaps_{domain}_latest.json"


# ── citation path ──────────────────────────────────────────────────────────
def load_citation_cache(domain: str) -> dict[str, int]:
    """Return {paper_id: citation_count}; empty dict when unavailable."""
    path = citation_cache_path(domain)
    if not path.exists():
        return {}
    data = load_json(path)
    if not isinstance(data, dict):
        raise ValueError(f"Citation cache must be a JSON object: {path}")
    return {str(k): int(v) for k, v in data.items() if v is not None}


def citation_path(domain: str) -> str:
    """Single source of truth for how velocity was computed in outputs/docs."""
    if fallback_flag_path(domain).exists():
        return "mention-velocity (fallback; S2 API unavailable)"
    if load_citation_cache(domain):
        return "Semantic Scholar API (citation-weighted)"
    return "mention-velocity (fallback; empty S2 cache)"


def is_citation_weighted(domain: str) -> bool:
    return citation_path(domain).startswith("Semantic Scholar")


# ── velocity helpers ───────────────────────────────────────────────────────
def velocity_window(cutoff: int, k: int = WINDOW_YEARS) -> tuple[int, int]:
    """W(c) = [c-k+1, c] (reviewer C2). Fail loudly on invalid k."""
    if k < 2:
        raise ValueError(f"window length K must be >= 2, got {k}")
    return cutoff - k + 1, cutoff


def mean_of_deltas(counts: dict[int, float], cutoff: int, k: int = WINDOW_YEARS) -> float:
    """(1/(K-1)) * sum_{y=c-K+2}^{c} (n_y - n_{y-1}); missing years count 0.

    Kept in the mean-of-deltas form required by the reviewer even though it
    telescopes to the endpoint difference when every year is present.
    """
    start, end = velocity_window(cutoff, k)
    deltas = [float(counts.get(y, 0.0)) - float(counts.get(y - 1, 0.0))
              for y in range(start + 1, end + 1)]
    return sum(deltas) / len(deltas)


def p95(values: Iterable[float]) -> float:
    """95th percentile with linear interpolation; 0.0 for an empty sample."""
    xs = sorted(float(v) for v in values)
    if not xs:
        return 0.0
    if len(xs) == 1:
        return max(0.0, xs[0])
    pos = 0.95 * (len(xs) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    return max(0.0, xs[lo] + (xs[hi] - xs[lo]) * (pos - lo))


def apply_diversity_cap(pairs: list[dict[str, Any]],
                        limit: int = MAX_PAIRS_PER_ENTITY) -> tuple[list[dict[str, Any]], int]:
    """Keep at most ``limit`` pairs per entity, preserving input rank order."""
    used: Counter[str] = Counter()
    kept: list[dict[str, Any]] = []
    dropped = 0
    for g in pairs:
        u, v = str(g.get("entity_a", "")), str(g.get("entity_b", ""))
        if used[u] >= limit or used[v] >= limit:
            dropped += 1
            continue
        kept.append(g)
        used[u] += 1
        used[v] += 1
    return kept, dropped


# ── whole-corpus lookups (legacy/leaky mode only) ──────────────────────────
def load_whole_corpus_entities(domain: str) -> list[dict[str, Any]]:
    path = COMP2_OUT / f"{domain}_entities.json"
    if not path.exists():
        raise FileNotFoundError(f"Whole-corpus entities missing (legacy mode): {path}")
    data = load_json(path)
    if isinstance(data, dict):
        data = list(data.values())
    return data


def whole_corpus_surface_map(domain: str) -> dict[str, str]:
    """lowercase surface form -> most frequent whole-corpus canonical ID."""
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for rec in load_whole_corpus_entities(domain):
        sf = str(rec.get("surface_form", "")).strip().lower()
        cid = rec.get("canonical_id")
        if sf and cid and cid != "None":
            counts[sf][str(cid)] += 1
    return {sf: c.most_common(1)[0][0] for sf, c in counts.items()}
