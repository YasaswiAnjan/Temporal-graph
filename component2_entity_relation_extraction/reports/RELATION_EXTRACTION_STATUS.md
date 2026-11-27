# Relation extraction status after the 26 Nov 2026 handoff

**Scope:** Component 2 only. Evidence read directly from the JSON files, not from the reports' prose.

## Resolution — second bundle received 26 Nov 2026

The relation channel has been restored. The new bundle contains
`*_relation_method.json` = `scibert_relation_finetuned`, `relation/model.pt`,
49,563 NLP / 14,295 COVID relations, and
`relation/scierc_relation_test_f1.json` with **P 0.663, R 0.6889, F1 0.6757**
(n=3,248 pairs / 454 sentences). Non-dominant relation share is back to 57.1%
(NLP) and 39.9% (COVID). Note F1 0.6757 is slightly **below** the submitted 0.689 —
use the new number.

Two caveats in the second bundle: `relation/model.pt` and `ner/model.safetensors`
are 134-byte Git LFS **pointer** files (real weights ~440 MB each were not copied),
and no stdout log of the three relation commands was sent. Neither blocks use of
the returned JSONs. All 36 cutoff views were rebuilt from the new outputs.

## What changed

The submitted (old) C2 outputs used a **trained relation classifier**. Both old
`*_relation_method.json` files say:

```json
{"method": "scibert_relation_finetuned", "model": "allenai/scibert_scivocab_uncased",
 "checkpoint": ".../scibert_scierc/relation"}
```

The friend's new outputs (2,800 NLP / 1,200 COVID papers) contain **no**
`*_relation_method.json`, and `COMPONENT2_REPORT.md` states the relations are the
Tier-1 dependency-pattern heuristic. The new relations were produced by entity-only
re-extraction; the relation head was never trained or run.

## Measured effect on relation type mix

| Corpus | Relations | Dominant type | Share of dominant | Share of all other types |
|---|---|---|---|---|
| Old NLP (1,400 papers) | 22,690 | `USED_FOR` (9,548) | 42.1% | **57.9%** |
| Old COVID (840 papers) | 8,081 | `ENTITY_ASSOCIATED_WITH_ENTITY` (4,400) | 54.4% | **45.6%** |
| New NLP (2,800 papers) | 26,868 | `ENTITY_ASSOCIATED_WITH_ENTITY` (25,293) | 94.1% | **5.9%** |
| New COVID (1,200 papers) | 7,711 | `ENTITY_ASSOCIATED_WITH_ENTITY` (7,466) | 96.8% | **3.2%** |

The old non-dominant share is what the old report called "typed-relation share
(non-generic)". The new COVID value (3.2%) is below the handoff README's own
">5%" sanity check; NLP (5.9%) only just clears it.

Old types (NLP): `USED_FOR` 9,548, `ENTITY_ASSOCIATED_WITH_ENTITY` 7,738,
`METHOD_EVALUATED_BY` 2,992, `METHOD_APPLIED_TO` 2,412.
New types (NLP): `ENTITY_ASSOCIATED_WITH_ENTITY` 25,293, `METHOD_IMPROVES_TASK` 959,
`USED_FOR` 427, `METHOD_APPLIED_TO` 82, `METHOD_EVALUATED_BY` 107.

## What this means for reporting

- The paper's relation F1 **0.689** was measured on the **old** relation model. It is
  stale for the new outputs and must not be quoted against them.
- The friend's new entity F1 (0.6001, `step6_eval.log`) is an **entity** F1 only; it
  says nothing about relations.
- The new corpus is larger and the entities are usable; the relation channel is the
  part that regressed.

## Evidence from the friend's terminal transcript (26 Nov 2026)

- NER training: 936/936 steps, 8 epochs, `train_runtime=131.38s`, final train loss
  0.1902. Dev loss was lowest at **epoch 2** (0.3797) then rose every epoch
  (0.3872, 0.4338, 0.4858, 0.5236, 0.5473, 0.5518). With
  `load_best_model_at_end=True` in the trainer, the saved NER model should be the
  epoch-2 checkpoint — so re-running NER (especially with more epochs) would make
  results worse, not better. This is the concrete reason not to ask for an NER re-run.
- The transcript contains **no** `extract_relations_scibert.py` command. The final
  `validate_extraction.py` reports `Detected methods: {'scibert_finetuned'}` — no
  relation method — which independently confirms the relation regression above.
- All three commands that produced results used the GPU (`Using device: cuda`):
  75.2 s for 2,800 NLP papers, 40.9 s for 1,200 COVID papers. The 2018 slice
  produced 7,654 entities / 3,459 relations in 11.7 s.
- The SciERC JSON byte sizes in his log (train 720,664 / dev 103,316 / test 213,898)
  match the local copies exactly, so the copies in `relation_eval_addon.zip` are
  almost certainly redundant — send `eval_relation.py` only unless he says he
  lost them.
- `eval_scierc_f1.py` saved `scibert_scierc/scierc_test_f1.json` on his machine;
  that file and the NER `model.pt` were not included in the returned bundle.

## What is needed to restore the relation channel (one job, not an NER re-run)

`extract_relations_scibert.py --train` trains the relation head and writes
`checkpoints/scibert_scierc/relation/model.pt`; `--run` refuses to start without that
file (`extract_relations_scibert.py:269-270`). **No `model.pt` exists** in either local
C2 tree or in the bundle — only tokenizer/label/F1 JSONs. So the relation model must
be trained (or the old weights recovered from the friend's machine) before it can be
applied to the new corpus.

Requested from the friend, on the already-extracted new corpus:

```bash
python extract_relations_scibert.py --train
python extract_relations_scibert.py --run --domain both
python eval_relation.py             # writes relation/scierc_relation_test_f1.json
```

Do **not** use `eval_scierc_f1.py` for this: it computes entity NER F1 only
(`eval_scierc_f1.py:14-20` explicitly says relation F1 is not computed there).

Send back: `NLP_relations.json`, `COVID_relations.json`, the updated
`*_extracted.json` (relation records are embedded there too), both
`*_relation_method.json`, and the new relation F1 / P / R. No NER retraining and no
entity re-extraction are involved.
