# Findings — Component 5 audit (2026-11-27)

## Current C5 state (evidence)
| Source | Evidence |
|---|---|
| `component5/01_build_slices.py:53` | `EXPECTED_CANONICAL = {"NLP": 12867, "COVID": 5500}` — stale by ~2x |
| `component5/04_fuse_and_rank.py:229-272` | padded vector addition, `fused = alpha*padded + (1-alpha)*norm_sem` |
| `component5/05_evaluate.py` | lenient co-mention only; 3 seeds; alpha=0.5 headline |
| grep of 5 scripts | no `--canonical-source`, `fusion_mode`, `strict_hit`, `validation_common` |
| `component5/output/ablation_{NLP,COVID}.md` | generated 2026-09-21; 92%/95% alpha=0 hit rate, lenient metric |

## Upstream state (verified on disk this session)
- Six train views exist: `preprocessing/output/{NLP_2021,2022,2023,COVID_2020,2021,2022}_train/`,
  each with entities/relations/extracted/crosswalk/normalization-map/manifest.
- Active C2 outputs: NLP 59,862 entity records, COVID 18,602 (`.planning/2026-11-27-component4/findings.md`
  also records 24,195 / 8,688 canonical IDs and 49,563 / 14,295 relations).
- `evaluation/validation_common.py` implements lenient/strict/strict-rel/Wilson/McNemar/bootstrap;
  `python3 -m unittest evaluation/test_validation_common.py -v` → 7 tests OK.
- No `component5/baselines.py`, `component5/eval_all.py`, `output_v2/`, or `annotation/`.
- `CONVENTIONS.md:5-12`: verify-then-delete superseded outputs; overrides `output_v2/` suggestion.

## Schemas (from findings + train views)
- train entities: `entity_id, canonical_id, surface_form, normalized_form, type, char_start,
  char_end, confidence, paper_id, year, domain`
- train relations: `relation_id, source_entity_id, target_entity_id, relation_type,
  scierc_relation_type, confidence, paper_id, year, domain` (endpoints are per-mention entity_ids)
- crosswalk: `{canonical_id: {surface_form, type, n_train_mentions, n_train_surface_forms}}`
- test entities carry `mapped_in_train`; unmapped mentions have `canonical_id=None` — strict hit
  must ignore them (`validation_common.build_paper_entity_index` already does).

## Constraints / pitfalls
- Canonical IDs are cutoff-local: compare by crosswalk label, never raw ID across cutoffs.
- Enforce leak checks / SHA-256 / year bounds from manifest before building anything.
- macOS FS is case-insensitive: re-list after case-variant cleanup.
- 8 GB RAM: SPECTER previously OOM'd on inline loads; never silently switch models on OOM.
- All 7 unit tests in `evaluation/test_validation_common.py` pass as of this audit.
