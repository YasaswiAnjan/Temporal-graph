#!/usr/bin/env python3
"""Shared paths, cutoff-view validation and atomic IO for Component 5.

All five stages import this module so they agree on:
  * where cutoff-local views live (``preprocessing/output/{DOMAIN}_{CUTOFF}_{split}``),
  * where C5 artifacts are written (override with COMP5_OUTPUT_DIR for staging),
  * the output filename convention, and
  * the provenance/leak assertions applied to every cutoff view.

No model code lives here.  Canonical IDs in these views are cutoff-local; never
compare raw IDs across cutoffs — use the per-cutoff crosswalk's surface_form.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Iterable, Iterator

PROJECT_ROOT = Path(__file__).resolve().parents[1]
COMP5_ROOT = PROJECT_ROOT / "component5"
DEFAULT_OUTPUT_DIR = COMP5_ROOT / "output"
COMP2_OUT = PROJECT_ROOT / "component2_entity_relation_extraction" / "output"
PREPROC_OUT = PROJECT_ROOT / "preprocessing" / "output"
EVALUATION_ROOT = PROJECT_ROOT / "evaluation"

CUTOFFS: dict[str, tuple[int, ...]] = {
    "NLP": (2021, 2022, 2023),
    "COVID": (2020, 2021, 2022),
}
FIRST_YEAR: dict[str, int] = {"NLP": 2018, "COVID": 2019}
LATEST_YEAR: dict[str, int] = {"NLP": 2024, "COVID": 2024}
ALPHAS: tuple[float, ...] = (0.0, 0.25, 0.5, 0.75, 1.0)
TOP_K_EVAL = 75
RANDOM_SEEDS: tuple[int, ...] = tuple(range(1, 11))  # >=10 seeds (reviewer C5)
LEAK_FLAGS = (
    "no_future_paper_in_train",
    "train_test_paper_ids_disjoint",
    "test_canonical_ids_subset_of_train",
    "crosswalk_complete",
)


# ── runtime configuration ──────────────────────────────────────────────────

def output_dir() -> Path:
    """C5 output root. Override via COMP5_OUTPUT_DIR to stage a full rebuild."""
    return Path(os.environ.get("COMP5_OUTPUT_DIR") or DEFAULT_OUTPUT_DIR)


def canonical_source() -> Path | None:
    """Root of cutoff views (``preprocessing/output``). None = legacy whole corpus."""
    raw = os.environ.get("COMP5_CANONICAL_SOURCE", "").strip()
    return Path(raw) if raw else None


def is_cutoff_mode() -> bool:
    return canonical_source() is not None


def require_cutoff_mode() -> Path:
    src = canonical_source()
    if src is None:
        raise RuntimeError(
            "Cutoff-local mode required. Pass --canonical-source "
            "<project>/preprocessing/output (or set COMP5_CANONICAL_SOURCE)."
        )
    return src


def cutoffs_for(domain: str) -> tuple[int, ...]:
    return CUTOFFS[domain]


def years_for(domain: str, cutoff: int) -> list[int]:
    """Cumulative years available inside one cutoff-local train view."""
    return list(range(FIRST_YEAR[domain], cutoff + 1))


# ── paths ──────────────────────────────────────────────────────────────────

def view_dir(domain: str, cutoff: int, split: str = "train") -> Path:
    root = require_cutoff_mode()
    return root / f"{domain}_{cutoff}_{split}"


def slice_path(domain: str, cutoff: int, year: int) -> Path:
    return output_dir() / "slices" / f"{domain}_{cutoff}_slice_{year}.gpickle"


def struct_path(domain: str, cutoff: int, year: int) -> Path:
    return output_dir() / "embeddings" / "structural" / f"{domain}_{cutoff}_struct_{year}.npy"


def struct_idmap_path(domain: str, cutoff: int, year: int) -> Path:
    return output_dir() / "embeddings" / "structural" / f"{domain}_{cutoff}_struct_{year}_id_map.json"


def semantic_path(domain: str, cutoff: int) -> Path:
    return output_dir() / "embeddings" / "semantic" / f"{domain}_{cutoff}_sem.npy"


def semantic_idmap_path(domain: str, cutoff: int) -> Path:
    return output_dir() / "embeddings" / "semantic" / f"{domain}_{cutoff}_sem_id_map.json"


def gap_path(domain: str, cutoff: int, alpha: float) -> Path:
    return output_dir() / "gaps" / f"{domain}_{cutoff}_alpha{alpha_str(alpha)}.json"


def gap_meta_path(domain: str, cutoff: int, alpha: float) -> Path:
    return output_dir() / "gaps" / f"{domain}_{cutoff}_alpha{alpha_str(alpha)}_meta.json"


def traj_path(domain: str, cutoff: int, alpha: float) -> Path:
    """pair_key -> similarity at cutoff-1, for the trajectory ablation row."""
    return output_dir() / "gaps" / f"{domain}_{cutoff}_alpha{alpha_str(alpha)}_traj.json"


def candidate_path(domain: str, cutoff: int) -> Path:
    """All valid (no-edge, non-duplicate) candidate pairs for baselines."""
    return output_dir() / "gaps" / f"{domain}_{cutoff}_candidates.json"


def alpha_str(alpha: float) -> str:
    return f"{alpha:.2f}".rstrip("0").rstrip(".")


def pair_key(u: str, v: str) -> str:
    return f"{u}|{v}" if u < v else f"{v}|{u}"


# ── JSON IO ────────────────────────────────────────────────────────────────

def load_json(path: Path) -> Any:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write_json_atomic(path: Path, obj: Any, *, indent: int = 2) -> None:
    """Write JSON via a temporary file in the same directory, then os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=indent, ensure_ascii=False)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


# ── cutoff view ────────────────────────────────────────────────────────────

class CutoffView:
    """One (domain, cutoff) train/test view, validated before use.

    Usage::

        view = CutoffView("NLP", 2021)
        view.validate()                 # raises on any leak/schema violation
        view.entities, view.relations  # train records (list[dict])
        view.test_entities             # holdout, mapped onto train canonical IDs
        view.crosswalk                 # {canonical_id: {surface_form, type, ...}}
    """

    FILES = ("entities", "relations", "extracted", "canonical_crosswalk")

    def __init__(self, domain: str, cutoff: int) -> None:
        self.domain = domain
        self.cutoff = cutoff
        self.train_dir = view_dir(domain, cutoff, "train")
        self.test_dir = view_dir(domain, cutoff, "test")
        self.paths = {
            "entities": self.train_dir / f"{domain}_entities.json",
            "relations": self.train_dir / f"{domain}_relations.json",
            "extracted": self.train_dir / f"{domain}_extracted.json",
            "canonical_crosswalk": self.train_dir / f"{domain}_canonical_crosswalk.json",
        }
        self.test_paths = {
            "entities": self.test_dir / f"{domain}_entities.json",
            "relations": self.test_dir / f"{domain}_relations.json",
            "extracted": self.test_dir / f"{domain}_extracted.json",
        }
        self.manifest_path = self.train_dir / "manifest.json"
        self._cache: dict[str, Any] = {}

    def _get(self, name: str) -> Any:
        if name not in self._cache:
            path = self.manifest_path if name == "manifest" else self.paths[name]
            self._cache[name] = load_json(path)
        return self._cache[name]

    @property
    def manifest(self) -> dict:
        return self._get("manifest")  # type: ignore[return-value]

    @property
    def entities(self) -> list[dict]:
        return self._get("entities")

    @property
    def relations(self) -> list[dict]:
        return self._get("relations")

    @property
    def extracted(self) -> list[dict]:
        return self._get("extracted")

    @property
    def crosswalk(self) -> dict:
        return self._get("canonical_crosswalk")

    def test_records(self, name: str) -> list[dict]:
        return load_json(self.test_paths[name])

    def validate(self) -> None:
        """Abort on any provenance, leak, count, year or ID-space violation."""
        missing = [str(p) for p in
                   [*self.paths.values(), *self.test_paths.values(), self.manifest_path]
                   if not p.exists()]
        if missing:
            raise FileNotFoundError("Missing cutoff view files:\n  " + "\n  ".join(missing))

        m = load_json(self.manifest_path)
        self._cache["manifest"] = m
        if m.get("domain") != self.domain or m.get("cutoff_year") != self.cutoff:
            raise ValueError(
                f"Manifest mismatch: {self.manifest_path} says "
                f"{m.get('domain')}/{m.get('cutoff_year')}, expected "
                f"{self.domain}/{self.cutoff}")

        bad = [f for f in LEAK_FLAGS if m.get("leak_checks", {}).get(f) is not True]
        if bad:
            raise ValueError(f"Leak checks not true in {self.manifest_path}: {bad}")

        # Provenance: manifest hashes must match the active Component 2 tree.
        for key, filename in (("entities", "entities"), ("extracted", "extracted"),
                              ("relations", "relations")):
            expected = m.get("source_sha256", {}).get(key)
            if not expected:
                raise ValueError(f"Manifest has no source_sha256.{key}: {self.manifest_path}")
            actual = hashlib.sha256(
                (COMP2_OUT / f"{self.domain}_{filename}.json").read_bytes()
            ).hexdigest()
            if actual != expected:
                raise ValueError(
                    f"Source SHA-256 mismatch for {self.domain} {key}: "
                    f"manifest={expected[:16]} active={actual[:16]}")

        entities, relations, extracted = self.entities, self.relations, self.extracted
        counts = m.get("counts", {})
        for label, actual, key in (
            ("train entities", len(entities), "train_entities"),
            ("train relations", len(relations), "train_relations"),
            ("train papers", len(extracted), "train_papers"),
        ):
            if key in counts and counts[key] != actual:
                raise ValueError(
                    f"{self.manifest_path}: counts.{key}={counts[key]} but read {actual}")

        for label, records, split in (("train", entities, "train"),
                                      ("test", self.test_records("entities"), "test")):
            years = [int(r.get("year", 0)) for r in records]
            if not years:
                continue
            if split == "train" and max(years) > self.cutoff:
                raise ValueError(f"{self.domain} {self.cutoff} train has year > cutoff")
            if split == "test" and min(years) <= self.cutoff:
                raise ValueError(f"{self.domain} {self.cutoff} test has year <= cutoff")
            for r in records:
                if r.get("domain") != self.domain:
                    raise ValueError(f"Wrong domain in {split} entity record: {r.get('domain')}")

        train_cids = {r["canonical_id"] for r in entities if r.get("canonical_id")}
        if set(self.crosswalk) != train_cids:
            raise ValueError(
                f"Crosswalk incomplete for {self.domain} {self.cutoff}: "
                f"{len(set(self.crosswalk) ^ train_cids)} IDs differ")

        eids = {r.get("entity_id") for r in entities}
        for r in relations:
            if int(r.get("year", 0)) > self.cutoff:
                raise ValueError(f"Relation with year > cutoff in train view: {r}")
            for key in ("source_entity_id", "target_entity_id"):
                if r.get(key) not in eids:
                    raise ValueError(f"Unresolved relation endpoint {r.get(key)} in train view")

        print(f"  [validate] {self.domain} {self.cutoff}: {len(entities)} train entities, "
              f"{len(relations)} relations, {len(extracted)} train papers, "
              f"{len(self.crosswalk)} cutoff-local canonical IDs — all checks PASS")


def iter_views(domains: Iterable[str] | None = None) -> Iterator[CutoffView]:
    for domain in (domains or CUTOFFS.keys()):
        for cutoff in CUTOFFS[domain]:
            yield CutoffView(domain, cutoff)
