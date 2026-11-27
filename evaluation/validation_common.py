"""Shared hit definitions and statistics for retrospective validation.

One implementation, used by Component 3 (graph/co-occurrence validation) and
available to Components 5 and 6 so the reported hit rates are comparable.

Definitions (REVIEWER_CHANGES_CODEWISE.md §C5):

    lenient     exists a post-cutoff paper whose >=4-char title/abstract tokens
                intersect the surface tokens of BOTH entities  (Eq. 18, secondary)
    strict      exists a post-cutoff paper from which BOTH canonical entity IDs
                were extracted                                   (primary)
    strict-rel  exists a post-cutoff paper with a typed relation between them

Canonical IDs here are always cutoff-local train IDs: test papers must be
mapped onto the train canonicalisation before building the indices below.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict
from typing import Any, Iterable, Mapping

TOKEN_RE = re.compile(r"[a-z]+")
MIN_TOKEN_LEN = 4
NO_RELATION = frozenset({"", "no_relation", "none", "n/a", "na"})


def surface_tokens(surface_forms: Iterable[str]) -> set[str]:
    """Lowercase alphabetic tokens of >= 4 chars from a set of surface forms."""
    out: set[str] = set()
    for form in surface_forms:
        out.update(t for t in TOKEN_RE.findall(str(form).lower())
                   if len(t) >= MIN_TOKEN_LEN)
    return out


def paper_tokens(title: str, abstract: str) -> set[str]:
    """Tokens of a paper's title + abstract, using the same rule as surfaces."""
    return surface_tokens([f"{title} {abstract}"])


def build_surface_map(entity_records: Iterable[Mapping[str, Any]]) -> dict[str, set[str]]:
    """canonical_id -> union of tokens from all surface forms (train entities)."""
    out: dict[str, set[str]] = defaultdict(set)
    for rec in entity_records:
        canon = rec.get("canonical_id")
        if not canon or canon == "None":
            continue
        out[canon].update(surface_tokens([rec.get("surface_form", "")]))
    return dict(out)


def build_paper_token_index(extracted_records: Iterable[Mapping[str, Any]]) -> dict[str, set[str]]:
    """paper_id -> paper-text tokens (lenient hit index)."""
    return {str(rec.get("paper_id", "")): paper_tokens(
        rec.get("title", ""), rec.get("abstract", "")) for rec in extracted_records}


def build_paper_entity_index(entity_records: Iterable[Mapping[str, Any]]) -> dict[str, set[str]]:
    """paper_id -> set of mapped canonical IDs extracted from that paper."""
    out: dict[str, set[str]] = defaultdict(set)
    for rec in entity_records:
        canon = rec.get("canonical_id")
        if not canon or canon == "None" or rec.get("mapped_in_train") is False:
            continue
        out[str(rec.get("paper_id", ""))].add(canon)
    return dict(out)


def build_paper_relation_index(
    relation_records: Iterable[Mapping[str, Any]],
    entity_records: Iterable[Mapping[str, Any]],
) -> dict[str, set[tuple[str, str]]]:
    """paper_id -> mapped (source, target) canonical pairs with a typed relation."""
    eid_to_canon = {}
    for rec in entity_records:
        eid = rec.get("entity_id")
        canon = rec.get("canonical_id")
        if eid and canon and canon != "None" and rec.get("mapped_in_train") is not False:
            eid_to_canon[eid] = canon
    out: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for rec in relation_records:
        rel = str(rec.get("relation_type", rec.get("relation", ""))).strip().lower()
        if rel in NO_RELATION:
            continue
        src = eid_to_canon.get(rec.get("source_entity_id", ""))
        tgt = eid_to_canon.get(rec.get("target_entity_id", ""))
        if src and tgt:
            out[str(rec.get("paper_id", ""))].add((src, tgt))
    return dict(out)


def lenient_hit(u: str, v: str,
                paper_index: Mapping[str, set[str]],
                surface_map: Mapping[str, set[str]]) -> bool:
    """Eq. 18: both entities' surface tokens occur in one later paper's text."""
    u_surf = surface_map.get(u) or surface_tokens([u])
    v_surf = surface_map.get(v) or surface_tokens([v])
    if not u_surf or not v_surf:
        return False
    return any(u_surf & ptokens and v_surf & ptokens for ptokens in paper_index.values())


def strict_hit(u: str, v: str,
               paper_entities: Mapping[str, set[str]]) -> bool:
    """Primary metric: both canonical IDs extracted from the same later paper."""
    return any(u in ents and v in ents for ents in paper_entities.values())


def strict_rel_hit(u: str, v: str,
                   paper_relations: Mapping[str, set[tuple[str, str]]]) -> bool:
    """Stricter variant: a typed relation between them in a later paper."""
    return any((u, v) in pairs or (v, u) in pairs
               for pairs in paper_relations.values())


def wilson_ci(hits: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a binomial hit rate (n=0 -> (0, 0))."""
    if n <= 0:
        return 0.0, 0.0
    p = hits / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def mcnemar(b: int, c: int) -> tuple[float, float]:
    """Paired McNemar chi-square (continuity corrected) and its p-value, df=1."""
    if b + c == 0:
        return 0.0, 1.0
    chi2 = (abs(b - c) - 1) ** 2 / (b + c)
    return chi2, math.erfc(math.sqrt(chi2 / 2))


def bootstrap_ci(values: Iterable[float], n_boot: int = 1000,
                 seed: int = 42, alpha: float = 0.05) -> tuple[float, float]:
    """Percentile bootstrap CI for a sample of per-pair hit indicators."""
    import random
    xs = list(values)
    if not xs:
        return 0.0, 0.0
    rng = random.Random(seed)
    means = []
    for _ in range(n_boot):
        means.append(sum(rng.choice(xs) for _ in xs) / len(xs))
    means.sort()
    lo = int(alpha / 2 * n_boot)
    hi = min(n_boot - 1, int((1 - alpha / 2) * n_boot))
    return means[lo], means[hi]


def annotated_examples(records: Iterable[Mapping[str, Any]],
                       limit: int = 10) -> list[dict[str, Any]]:
    """Rows for the good-vs-noisy examples table, generated not hand-picked.

    Accepts records carrying u/v, the hit flags and (optionally) human_label /
    reason from annotation/summarize.py.
    """
    rows = []
    for rec in records:
        rows.append({
            "u": rec.get("u"), "v": rec.get("v"),
            "lenient": bool(rec.get("hit_lenient", rec.get("materialized"))),
            "strict": bool(rec.get("hit_strict")),
            "strict_rel": bool(rec.get("hit_strict_rel")),
            "human_label": rec.get("human_label", ""),
            "reason": rec.get("reason", ""),
        })
    return rows[:limit]
