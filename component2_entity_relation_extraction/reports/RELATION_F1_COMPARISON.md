# Relation F1 — final status (SciBERT only)

**Status:** CLOSED — the user confirmed on 2026-11-27 that RoBERTa and PubMedBERT relation F1
are **not required**. No retraining, evaluator script, or further work will be done for them.
**Reported result:** relation F1 is SciBERT-only.

## Evidence record (read from files, not inferred)

| Backbone | Entity F1 (SciERC test, 551 sentences) | Relation F1 (SciERC test, 3,248 pairs) | Relation checkpoint |
|---|---:|---:|---|
| SciBERT | 0.5974 (`checkpoints/scibert_scierc/scierc_test_f1.json`) | **0.6890** (P 0.6922 / R 0.6858, `checkpoints/scibert_scierc/relation/scierc_relation_test_f1.json`); newer handoff bundle records **0.6757** (P 0.6630 / R 0.6889) in `c2_full_bundle/.../relation/scierc_relation_test_f1.json` | present |
| RoBERTa | 0.5642 (`checkpoints/roberta_scierc/scierc_test_f1.json`) | not reported — not required | `relation/` has only `labels.json` + tokenizer files |
| PubMedBERT | 0.6082 (`checkpoints/pubmedbert_scierc/scierc_test_f1.json`) | not reported — not required | `relation/` has only `labels.json` + tokenizer files |

The `scierc_test_f1.json` files for RoBERTa and PubMedBERT contain **entity** F1 (they list
`entity_types`, not `relation_types`); they are not, and were never, reported as relation F1.
Entity F1 for all three backbones remains available as recorded above.

Both SciBERT relation figures are kept with their provenance (`RELATION_EXTRACTION_STATUS.md:12-14,55`
states that 0.689 belongs to the old relation model and 0.6757 should be used against the newer
outputs). Neither is silently substituted for the other.

## Reviewer-item background (why the suggestion was not runnable)

`REVIEWER_CHANGES_CODEWISE.md:225-238` names `com2_using_3models/scripts/eval_scierc_relation_f1.py`,
which does not exist in this checkout; the actual evaluator `scripts/eval_relation.py` has no
`--model` flag and hardcodes the SciBERT checkpoint. The multi-model script accepts `--model`
but the RoBERTa/PubMedBERT relation directories have no trained `model.pt`. That item is now
closed by scope decision rather than by producing those numbers.

No relation F1 numbers were inferred, copied from entity F1, or fabricated.
