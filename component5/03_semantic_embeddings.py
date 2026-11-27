#!/usr/bin/env python3
"""
Component 5 — Step 3: Cutoff-local semantic embeddings (SPECTER v1 ONLY).

Reads each validated cutoff view produced by the preprocessing stage and embeds
every TRAIN-view entity that participates in at least one TRAIN relation.

INPUT TEXT (exactly)::

    f"{representative_surface_form} [{type}]"

where the representative surface form is the most frequent ``surface_form`` for
that canonical_id in the TRAIN view (ties: first occurrence) and ``type`` is
the most common ``type`` for that canonical_id in the TRAIN view.

MODEL (fixed, no fallback):
    allenai/specter  — SPECTER v1, 768-dim, CLS pooling (``pooler_output``).
    Loaded once with AutoTokenizer / AutoModel.from_pretrained(
        low_cpu_mem_usage=True, torch_dtype=torch.float32, use_safetensors=False
    ), moved to cuda if available else cpu, and kept loaded across all six
    cutoff views.  A load failure raises RuntimeError loudly — there is NO
    MiniLM fallback and NO automatic model switching. The weights are the
    official allenai/specter pytorch_model.bin in the local HF cache.

OUTPUT (one matrix per (domain, cutoff), all via ``common`` paths):
    component5/output/embeddings/semantic/{domain}_{cutoff}_sem.npy
        [n_entities, 768] L2-normalized (cosine == dot product)
    component5/output/embeddings/semantic/{domain}_{cutoff}_sem_id_map.json
        {canonical_id: row_index}
    component5/output/embeddings/semantic/semantic_build_log.json
        model / dim / device / per-view counts / time / peak memory

Set COMP5_OUTPUT_DIR to stage output elsewhere.  Cutoff views are located via
COMP5_CANONICAL_SOURCE (or --canonical-source), pointing at preprocessing/output.

Runtime: CPU or CUDA.  Seeded: torch.manual_seed(42), numpy.random.seed(42).
"""
from __future__ import annotations

import argparse
import gc
import os
import sys
import time
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path

# transformers resolves BERT lazily through tooling that imports TensorFlow
# when it is installed; that import hangs on this machine. Disable TF before
# importing transformers. This changes no model weights or architecture.
os.environ.setdefault("TRANSFORMERS_NO_TF", "1")
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_TORCH", "1")

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

# Make ``import common`` work both when run as a script and when loaded by path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

# ── fixed model configuration (NOT configurable — no fallback/switching) ──
MODEL_NAME = "allenai/specter"
EXPECTED_DIM = 768
MAX_LENGTH = 512
SEED = 42


# ── helpers: train-view entity selection ───────────────────────────────────

def representative_surface_forms(entities: list[dict]) -> dict[str, str]:
    """canonical_id -> most frequent surface_form in the TRAIN view.

    Tie-break: first occurrence in the entity list.
    """
    surf_freq: dict[str, Counter] = defaultdict(Counter)
    surf_first: dict[str, dict[str, int]] = defaultdict(dict)
    order = 0
    for e in entities:
        cid = e.get("canonical_id", "")
        surf = e.get("surface_form", "")
        if not cid or not surf:
            continue
        surf_freq[cid][surf] += 1
        if surf not in surf_first[cid]:
            surf_first[cid][surf] = order
            order += 1
    return {
        cid: max(freq.keys(), key=lambda s: (freq[s], -surf_first[cid][s]))
        for cid, freq in surf_freq.items()
    }


def representative_types(entities: list[dict]) -> dict[str, str]:
    """canonical_id -> most common type in the TRAIN view (first-seen tie-break)."""
    type_counts: dict[str, Counter] = defaultdict(Counter)
    for e in entities:
        cid = e.get("canonical_id", "")
        if not cid:
            continue
        type_counts[cid][e.get("type", "Other") or "Other"] += 1
    return {
        cid: counts.most_common(1)[0][0]
        for cid, counts in type_counts.items()
    }


def canonical_ids_in_relations(relations: list[dict],
                               entities: list[dict]) -> set[str]:
    """Return canonical_ids appearing in at least one TRAIN relation.

    Relation endpoints are paper-local ``entity_id`` values; they MUST be
    remapped through the train entity list's entity_id -> canonical_id lookup
    before intersection (comparing the two namespaces directly yields empty).
    """
    eid_to_canon = {
        e.get("entity_id"): e.get("canonical_id")
        for e in entities
        if e.get("entity_id") and e.get("canonical_id")
    }
    cids: set[str] = set()
    unmapped = 0
    for r in relations:
        for key in ("source_entity_id", "target_entity_id"):
            raw = r.get(key)
            if not raw:
                continue
            mapped = eid_to_canon.get(raw)
            if mapped is None:
                unmapped += 1
                continue
            cids.add(mapped)
    if unmapped:
        print(f"    [warn] {unmapped} relation endpoints had no matching "
              f"entity_id in the train entities file (skipped)")
    return cids


# ── helpers: model / encoding ──────────────────────────────────────────────

def load_model_and_tokenizer():
    """Load the ONE permitted model.  Any failure raises RuntimeError loudly."""
    print(f"    Loading tokenizer: {MODEL_NAME}", flush=True)
    print(f"    Loading model: {MODEL_NAME} "
          f"(low_cpu_mem_usage=True, float32, pytorch_model.bin)", flush=True)
    try:
        # Use the locally cached official weights. The HF hub download client
        # hangs on this machine; the cached snapshot contains the exact
        # pytorch_model.bin (sha256 a260abd9...) fetched from the official repo.
        tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, local_files_only=True)
        model = AutoModel.from_pretrained(
            MODEL_NAME,
            local_files_only=True,
            low_cpu_mem_usage=True,
            torch_dtype=torch.float32,
            # allenai/specter ships pytorch_model.bin only (no safetensors in
            # the repo).  use_safetensors=True therefore cannot load it.
            # This is the SAME model/weights, only the container format flag
            # changes — no model substitution.
            use_safetensors=False,
        )
    except Exception as exc:
        raise RuntimeError(
            f"Failed to load the REQUIRED semantic model {MODEL_NAME!r}. "
            "This script does not fall back to any other model. "
            f"{type(exc).__name__}: {exc}"
        ) from exc

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = model.to(device)
    model.eval()
    print(f"    Model on device={device}", flush=True)
    return tokenizer, model, device


def encode_batch(tokenizer, model, texts: list[str], device: torch.device,
                 batch_size: int) -> np.ndarray:
    """Encode texts with SPECTER CLS pooling; return L2-normalized [n, 768]."""
    all_embs: list[np.ndarray] = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start:start + batch_size]
        inputs = tokenizer(
            batch, return_tensors="pt", padding=True, truncation=True,
            max_length=MAX_LENGTH,
        )
        inputs = {k: v.to(device) for k, v in inputs.items()}
        with torch.no_grad():
            outputs = model(**inputs)
        pooler = getattr(outputs, "pooler_output", None)
        if pooler is None:
            raise RuntimeError(
                f"{MODEL_NAME!r} returned no pooler_output; CLS pooling is "
                "required and mean-pooling fallback is not permitted.")
        embs = pooler.detach().cpu().numpy().astype(np.float32)
        if embs.shape[1] != EXPECTED_DIM:
            raise RuntimeError(
                f"{MODEL_NAME!r} produced dim={embs.shape[1]}, expected "
                f"{EXPECTED_DIM}; refusing to swap models or dimensions.")
        norms = np.linalg.norm(embs, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        all_embs.append(embs / norms)
        del inputs, outputs, pooler, embs
        gc.collect()

    if not all_embs:
        return np.zeros((0, EXPECTED_DIM), dtype=np.float32)
    return np.concatenate(all_embs, axis=0).astype(np.float32)


# ── main ───────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Component 5 Step 3 — cutoff-local SPECTER-v1 semantic embeddings")
    parser.add_argument("--canonical-source", type=str, default=None,
                        help="root of cutoff views (preprocessing/output). "
                             "Sets COMP5_CANONICAL_SOURCE before any path helper.")
    parser.add_argument("--domain", type=str, choices=sorted(common.CUTOFFS),
                        help="restrict to one domain (default: both)")
    parser.add_argument("--cutoff", type=int,
                        help="restrict to one cutoff year (default: all for domain)")
    parser.add_argument("--force", action="store_true",
                        help="recompute even if .npy + id map already exist")
    parser.add_argument("--batch-size", type=int, default=8,
                        help="texts per forward pass (default 8)")
    args = parser.parse_args()

    # Set the cutoff-source env BEFORE any common path helper is called.
    if args.canonical_source:
        os.environ["COMP5_CANONICAL_SOURCE"] = args.canonical_source
    src = common.require_cutoff_mode()
    print(f"  Cutoff source: {src}")

    tracemalloc.start()
    t_start = time.time()
    torch.manual_seed(SEED)
    np.random.seed(SEED)

    domains = [args.domain] if args.domain else sorted(common.CUTOFFS)
    views: list[tuple[str, int]] = []
    for domain in domains:
        cutoffs = [args.cutoff] if args.cutoff is not None else common.CUTOFFS[domain]
        for cutoff in cutoffs:
            views.append((domain, int(cutoff)))

    # Load the model ONCE and keep it across all cutoff views.
    tokenizer, model, device = load_model_and_tokenizer()
    sem_root = common.output_dir() / "embeddings" / "semantic"
    sem_root.mkdir(parents=True, exist_ok=True)

    log: dict = {
        "model_name": MODEL_NAME,
        "embedding_dim": EXPECTED_DIM,
        "device": str(device),
        "pooling": "cls_pooler_output",
        "input_text_format": "surface_form [type]",
        "max_length": MAX_LENGTH,
        "batch_size": args.batch_size,
        "seed": SEED,
        "cutoff_source": str(src),
        "views": {},
    }

    for domain, cutoff in views:
        tag = f"{domain}_{cutoff}"
        print(f"\n{'=' * 60}\n  View: {tag}\n{'=' * 60}")
        view = common.CutoffView(domain, cutoff)
        view.validate()  # provenance / leak / count / year / ID-space assertions

        entities = view.entities
        surf_forms = representative_surface_forms(entities)
        types = representative_types(entities)
        rel_cids = canonical_ids_in_relations(view.relations, entities)

        candidate_cids = sorted(cid for cid in surf_forms if cid in rel_cids)
        print(f"    train entities={len(entities)}, relations={len(view.relations)}, "
              f"cids in relations={len(rel_cids)}, to embed={len(candidate_cids)}")

        texts = [f"{surf_forms.get(cid, '')} [{types.get(cid, 'Other')}]"
                 for cid in candidate_cids]
        cid_to_idx = {cid: i for i, cid in enumerate(candidate_cids)}

        npy_path = common.semantic_path(domain, cutoff)
        idmap_path = common.semantic_idmap_path(domain, cutoff)
        skip = (not args.force) and npy_path.exists() and idmap_path.exists()
        if skip:
            print(f"    cached: {npy_path.name} + {idmap_path.name} "
                  f"(use --force to redo)")
            existing = np.load(npy_path)
            log["views"][tag] = {
                "domain": domain, "cutoff": cutoff, "status": "cached",
                "train_entities": len(entities),
                "train_relations": len(view.relations),
                "entities_in_relations": len(rel_cids),
                "entities_embedded": int(existing.shape[0]),
                "embedding_dim": int(existing.shape[1]),
            }
            continue

        t_view = time.time()
        embs = encode_batch(tokenizer, model, texts, device, args.batch_size)
        elapsed = time.time() - t_view
        np.save(npy_path, embs)  # numpy binary; JSON below is written atomically
        common.write_json_atomic(idmap_path, cid_to_idx)

        print(f"    Saved {npy_path.name}: shape={embs.shape}, "
              f"time={elapsed:.1f}s")
        print(f"    Saved {idmap_path.name}")

        log["views"][tag] = {
            "domain": domain, "cutoff": cutoff, "status": "built",
            "train_entities": len(entities),
            "train_relations": len(view.relations),
            "entities_in_relations": len(rel_cids),
            "entities_embedded": int(embs.shape[0]),
            "embedding_dim": int(embs.shape[1]),
            "encode_seconds": round(elapsed, 3),
            "npy_path": str(npy_path),
            "id_map_path": str(idmap_path),
        }

    log["total_views"] = len(views)
    log["total_time_s"] = round(time.time() - t_start, 2)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    log["peak_memory_mb"] = round(peak / 1024 / 1024, 1)

    log_path = sem_root / "semantic_build_log.json"
    common.write_json_atomic(log_path, log)
    print(f"\n  Build log: {log_path}")
    print(f"{'=' * 60}\n  Done. {len(views)} views, "
          f"{log['total_time_s']}s, peak {log['peak_memory_mb']} MiB "
          f"(model={MODEL_NAME}, dim={EXPECTED_DIM}, device={device})")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
