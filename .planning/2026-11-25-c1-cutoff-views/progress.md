# Progress log — C1 cutoff-local views

## 2026-11-25 — Session 1
- User asked: leave model training to friend; explain re-extraction; fix C1 leak; split C1 data into train/test; make the changes in Component 2.
- Read `normalize_entities.py` in full and inspected real JSON schemas for entities/extracted/relations in both domains (field names: `normalized_form`, `canonical_id`, `year`, `paper_id`, `entity_id`, `source_entity_id`, `target_entity_id`). No assumptions made.
- Created isolated plan `.planning/2026-11-25-c1-cutoff-views/` (task_plan, findings).
- Edited `normalize_entities.py` in BOTH trees: added argparse import, threshold parameter on `cluster_domain`, CLI flags `--input-dir/--output-dir/--threshold/--domain`. Made one mistake in the com2 tree (replaced `__future__` import) and corrected it immediately.
- Fixed `extract_relations_scibert.py:128` `use_safetensors=True` → `False` in BOTH trees.
- Created `build_cutoff_views.py` in canonical tree, copied to com2 tree. Runtime assertions enforce no future data in train, disjoint paper IDs, test IDs subset of train map, complete crosswalk.
- `py_compile` passed on all edited scripts; both CLIs respond to `--help`.
- Ran the builder: 12 view directories generated (6 cutoffs × train/test). All manifests show leak checks true.
- Independent verification: NLP 2021 8,776/8,825 (99.4%) shared canonical IDs changed vs whole-corpus map — the leak was real and is removed; train years 2018–2021, test 2022–2024; all test canonical IDs belong to the train map.
- Wrote `CHANGES_MADE_C1_CUTOFF_VIEWS.md` with full details and limitations.
- **No training, no re-extraction, no C3–C6 or paper changes.**
- Remaining: C5 `--canonical-source` flags needed to consume these views (explicitly out of scope this phase); rebuild views after friend's new extraction; τ sensitivity; relation F1.
