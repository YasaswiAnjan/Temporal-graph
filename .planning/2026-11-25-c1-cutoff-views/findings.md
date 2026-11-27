# Findings — C1 cutoff-local views (2026-11-25)

## Verified from code
- `component2_entity_relation_extraction/scripts/normalize_entities.py:38` `FUZZY_THRESHOLD=85.0`; `:51 cluster_domain(entities)` reads the module global directly; `:111-130 main()` always reads/writes the whole-corpus `OUTPUT_DIR`. This is the leak: canonical IDs see all years.
- `cluster_domain` clusters by `normalized_form`, only within the same `type`, requires a shared token for fuzzy matches; abbreviation matching via initials.
- JSON schemas (verified from current outputs):
  - `*_entities.json` records: `entity_id`, `canonical_id`, `surface_form`, `normalized_form`, `type`, `paper_id`, `year`, `domain`, `confidence`, char offsets.
  - `*_extracted.json` records: `paper_id`, `year`, `domain`, `title`, `status`, `n_entities`, `n_relations`, `entities[]`, `relations[]`.
  - `*_relations.json`: `relation_id`, `source_entity_id`, `target_entity_id`, `relation_type`, `scierc_relation_type`, `paper_id`, `year`, `domain`.
  - `*_entity_normalization_map.json`: `normalized_form -> canonical_id`.
- Both domains carry `year` on every record type, so a cutoff split is straightforward.
- `extract_relations_scibert.py:128` in BOTH trees uses `AutoModel.from_pretrained(model_name, use_safetensors=True)`; the base SciBERT repo has no safetensors file → same failure already fixed in the NER trainer. Needs the same fix.
- Current C2 outputs contain 1,400 NLP / 840 COVID papers (old corpus); the enlarged corpus is 2,800 / 1,200 and will be used by the friend's re-extraction. Views built now are provisional.

## Design decision for the user's "split into training and testing"
For each (domain, cutoff):
- `*_train/`: papers with `year <= cutoff`. Canonicalization runs ONLY on these papers → no future information.
- `*_test/`: papers with `year > cutoff` (holdout). Their mentions are mapped onto the TRAIN-derived canonical IDs by `normalized_form`; mentions unseen in train are flagged `mapped_in_train=false` and get no canonical ID.
- `canonical_crosswalk.json`: canonical_id -> most frequent surface form (train only), so pairs can be compared across cutoffs by a stable label.
- `manifest.json`: counts, year ranges, source hashes, and explicit leak checks.
This matches the retrospective protocol (pre-cutoff = training/gap generation; post-cutoff = testing/validation) while removing the leakage.
