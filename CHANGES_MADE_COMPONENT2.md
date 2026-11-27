# Changes made — Component 2 phase

**Status note (26 Nov 2026):** the new 2,800/1,200 outputs are active; all three
`*_v1` snapshots were deleted after verification. Earlier lines below describing
those snapshots or "NOT done" states are historical and superseded by the sections
at the end of this file.

**Project:** `/Users/anjan/Desktop/sdp`
**Started:** 2026-11-25
**Reference:** `REVIEWER_CHANGES_CODEWISE.md` C6 (relation F1), C11 step 4 (re-run downstream on enlarged corpus)
**Scope:** Component 2 only. Data collection phase logged in `CHANGES_MADE_DATA_COLLECTION.md`.
**Status:** STOPPED by user request at step 41/936 (session `proc_60db5817b0d9`). No checkpoint weights were saved; no re-extraction was run. Handoff bundle prepared for a GPU machine. Log: `component2_entity_relation_extraction/logs/train_2026-11-25.log`.

## State found
- C2 outputs generated 30 Aug 2026 contain **1,400 NLP / 840 COVID papers** — the old corpus. New corpus is 2,800 / 1,200.
- Checkpoint folders had configs/tokenizers/F1 JSONs but **no trained weights**; re-extraction requires training or copied weights.
- Base SciBERT weights are cached locally (`~/.cache/huggingface/.../scibert_scivocab_uncased`, 442 MB `pytorch_model.bin`), SciERC train/dev/test JSONs are under `scripts/checkpoints/scierc_data/`, and huggingface.co responds HTTP 200.
- Anaconda Python had torch/transformers/rapidfuzz/scipy/sklearn/pandas/numpy but not `datasets`, `seqeval`, `spacy`, `en_core_web_sm`, `accelerate`.

## Changes applied

### 1. Snapshot of submitted C2 outputs (complete)
- `component2_entity_relation_extraction/output_v1/` — 21 files; verified 28,463/22,690 NLP and 11,918/8,081 COVID entities/relations from 1,400/840 papers. **Deleted 26 Nov 2026 after the new outputs were verified.**
- `component2_entity_relation_extraction/reports_v1/` — 3 report files. **Deleted 26 Nov 2026.**

### 2. Python environment repaired (complete)
- Installed `datasets`, `seqeval`, `spacy`, `en_core_web_sm==3.8.0`, `accelerate`.
- First install pulled incompatible `huggingface-hub 2.4.0` and `pyarrow 26` (broke transformers; pyarrow needed NumPy 2). Pinned to `huggingface-hub 0.36.0`, `pyarrow 17.0.0`, `datasets 2.19.2` — transformers/datasets/hub all import again.
- Remaining pip resolver warnings are pre-existing (streamlit pillow/rich, s3fs/fsspec); they do not affect C2.

### 3. Code fixes — applied to BOTH C2 trees (complete)
Files: `component2_entity_relation_extraction/scripts/extract_entities_relations_scibert.py` and `com2_using_3models/scripts/extract_entities_relations_scibert.py`.
- `use_safetensors=False` when loading the **base** SciBERT model: the HF repo currently ships only `pytorch_model.bin`, not `model.safetensors`.
- `os.environ.setdefault("USE_TF", "0")` at module import: transformers' lazy loader imports TensorFlow, which hangs on this machine.
- `report_to="none"` in `TrainingArguments`: Trainer was auto-initializing TensorBoard → TensorFlow → same hang.
- `use_cpu=True` in `TrainingArguments`: Apple MPS ran out of GPU memory (Metal command buffer error); CPU is slower but works.

### 4. Training (in progress)
- Foreground attempts timed out and were killed; background attempts diagnosed and fixed (see above).
- Current run: CPU, 8 epochs over 1,861 SciERC sentences, ~936 optimizer steps, ~8 s/step → roughly 2 hours.
- Started with `persist_on_release=true` so it survives session end. Notification on completion is enabled.

## Verification so far
- Base model loads locally in ~4.3 s with `USE_TF=0`.
- Training log confirms: SciERC data found locally, 1,861 train / 275 dev sentences mapped, model initialized, optimizer steps advancing (11/936 observed at 1:28 elapsed).
- No output files overwritten yet — active `output/` still holds the old 1,400/840 data; old files are safe in `output_v1/`.

## Next steps after training finishes (NOT yet done)
1. Save the fine-tuned NER model appears under `checkpoints/scibert_scierc/ner/model.safetensors` (verify).
2. Small-slice check: `extract_entities_relations_scibert.py --run --domain NLP --year 2018` (or `--limit 50`) to confirm typed relation share and entity quality.
3. Full extraction: `extract_entities_relations_scibert.py --run --domain both` → overwrites active `output/` with 2,800/1,200-paper results; old versions remain in `output_v1/`.
4. Normalize entities (both C2 trees if applicable) and regenerate validation reports.
5. Run relation F1 for SciBERT (and RoBERTa/PubMedBERT if checkpoints can be produced) — C6.
6. Verify new counts and write the summary into this file.
7. Then (separate phase) re-run C3–C6 on the new corpus.

## Handoff bundle (added after training diagnosis)
- Created `handoff_for_friend/c2_training_bundle/` and `c2_training_bundle.zip` (2.82 MB, 37 files) so the user can hand the work to a friend with a GPU PC.
- Bundle contains the patched SciBERT trainer + local helper scripts (`common_io.py`, baseline extraction, lexicons, normalize, eval/validate/report runners), SciERC train/dev/test JSONs, the tokenizer/config/labels/F1 JSONs, and the enlarged sampled corpora (2,800 NLP / 1,200 COVID).
- `README.md` in the bundle lists: pip packages, the one line the friend must change (`use_cpu=True` → remove on GPU), the 5 commands, what files to send back, sanity checks, and what NOT to run yet.
- Base SciBERT weights (~440 MB) are intentionally NOT bundled — the friend downloads them once from Hugging Face (internet) or copies a local model folder.

## What is NOT solved (read against REVIEWER_CHANGES_CODEWISE.md)
- **C1 — data leakage / cutoff-local canonicalization (BLOCKING):** NOT fixed. `normalize_entities.py:38,51,111–130` still clusters over the whole corpus; no `preprocessing/build_cutoff_views.py` exists; no per-cutoff crosswalk. My code edits did not touch this.
- **C2 — velocity leakage in Component 6 (BLOCKING):** NOT fixed. `component6/02_entity_velocity.py` still uses the fixed 2022–2024 window; no `--cutoff-year`.
- **C3 fusion, C4 trajectory, C5 strict validation/baselines/statistics:** NOT fixed — those are Components 5/6, untouched.
- **C6 relation F1 for all three backbones:** NOT done.
- **C11 step 4 (re-extraction on the enlarged corpus):** NOT done. Active C2 `output/` still holds the 1,400/840 results; saved versions are only in `output_v1/`.
- **"Proper training":** the code can now *start* training, but the run was stopped at step 41/936 and produced **no weights**. Nothing was re-extracted. So there is no new model and no new C2 output.

## Final handoff folder (25 Nov 2026 — use this one)
- Created `HANDOFF_TO_FRIEND/c2_full_bundle/` + `c2_full_bundle.zip` (2.83 MB, 40 files) with the **current** scripts, including `build_cutoff_views.py` and the threshold-aware `normalize_entities.py`.
- `README.md` covers: environment pins, the `use_cpu=True` edit for GPU, six commands (train → slice → full re-extraction → normalize → C1 cutoff views → F1/report), the exact files to send back, sanity checks, and a checksum command.
- `CHECKSUMS.sha256` covers all 25 bundle files; verified 0 failures. Zip has a top-level folder and passes integrity test.
- This supersedes the older `handoff_for_friend/c2_training_bundle.zip`, which lacks the C1 scripts.

## Friend's training results (26 Nov 2026) — analyzed
- Training completed: 936/936 steps, 8 epochs, 131 s on CUDA. Final train loss 0.190, **test F1 = 0.6001** (submitted paper: 0.5974; change +0.0027).
- **Overfitting after epoch 2:** eval loss 0.398 (ep1) → **0.380 (ep2, best)** → 0.387 → 0.434 → 0.486 → 0.524 → 0.547 → 0.552 (ep8), while train loss fell to 0.04. More epochs would make the model worse, not better.
- `TrainingArguments` has `load_best_model_at_end=True`, so the saved `ner/` model *should* be the epoch-2 checkpoint. Friend must confirm: read `checkpoints/scibert_scierc/ner/trainer_state.json` (or checkpoint-*/trainer_state.json) and check `best_model_checkpoint` points to `checkpoint-234` (≈epoch 2). If it does, no retraining is needed.
- New extraction counts: NLP 59,862 entities / 26,868 relations from 2,800 papers; COVID 18,602 / 7,711 from 1,200. Normalized to 24,195 NLP / 8,688 COVID canonical entities. C1 views built for all six cutoffs; holdout mapping coverage improved (e.g. NLP 2021: 10,875/27,334 = 39.8%).
- Relation F1 (0.689 in the submitted paper) was measured on the OLD model and has not been re-measured; it must be re-run before being quoted.

## Important
`--train` re-fine-tunes SciBERT from the base checkpoint. This changes the model weights versus the submitted paper; the paper's reported F1 (0.597 entity, 0.689 relation) must be re-measured after this run before being quoted.

## #3 follow-up — relation channel regressed in the returned bundle (26 Nov 2026)
- Old submitted relations came from a trained classifier (`*_relation_method.json` = `scibert_relation_finetuned`); the friend's new relations are the Tier-1 dependency heuristic. Non-dominant relation-type share fell from 57.9% / 45.6% (old NLP/COVID) to 5.9% / 3.2% (new). Full evidence and the requested one-job fix (relation-head training + `--run`, no NER re-run) are in `component2_entity_relation_extraction/reports/RELATION_EXTRACTION_STATUS.md`.
- Entity F1 0.6001 from `step6_eval.log` is entity-only; relation F1 0.689 is stale and must not be quoted against the new outputs.

## #4/#5 follow-up — threshold sweep and cutoff-view repair (26 Nov 2026)
- Patched `build_cutoff_views.py` in **both** C2 trees: holdout relation endpoints now resolve from holdout entities' train-derived canonical IDs (previously all `None`); manifests record `test_relations_with_both_canonical_endpoints` and a warning that `canonical_id` is cutoff-local (use the crosswalk's `surface_form` for cross-cutoff comparison).
- Rebuilt all 12 views from the new 2,800/1,200 outputs at τ=85 and promoted them into `preprocessing/output/` only after verification; old 1,400/840 views were removed. τ=75 and τ=95 sweeps are in `preprocessing/output_tau75/` and `preprocessing/output_tau95/`.
- All 36 views pass year/ID/crosswalk/source-hash checks; holdout relation endpoints now map for 574–2,155 relations per cutoff. Full numbers: `component2_entity_relation_extraction/reports/THRESHOLD_SENSITIVITY.md`.
- The friend's new outputs were **not** copied into the active `component2_entity_relation_extraction/output/` — that directory still holds the submitted outputs with the trained relation classifier, which is better on relations until the friend restores the relation head.

## Second bundle and second view rebuild (26 Nov 2026)
- Friend returned the trained-relation outputs: `*_relation_method.json` = `scibert_relation_finetuned`, 49,563 NLP / 14,295 COVID relations, SciERC relation F1 **0.6757** (P 0.663, R 0.6889, 3,248 pairs). Non-dominant relation share 57.1% NLP / 39.9% COVID. `relation/model.pt` and `ner/model.safetensors` are only Git LFS pointer files; no stdout logs of the three relation commands were included.
- All 36 cutoff views were rebuilt from the second bundle at τ=75/85/95, verified (years, disjoint IDs, crosswalks, source SHA-256, mapped relation endpoints), then promoted into `preprocessing/output/`, `output_tau75/`, `output_tau95/`. Old views were removed first.
- Updated numbers are in `reports/THRESHOLD_SENSITIVITY.md`; the relation status and resolution are in `reports/RELATION_EXTRACTION_STATUS.md`.

## Active C2 output replaced (26 Nov 2026)
- `component2_entity_relation_extraction/output/` now holds the 15 files from the second bundle: 2,800 NLP / 1,200 COVID papers, 49,563 / 14,295 relations, `scibert_relation_finetuned` for both domains. All copied files re-verified by SHA-256 against the bundle.
- Removed 6 superseded old-corpus-only files from the active dir: `COVID_{entities,extracted,relations}_slice.json`, `COVID_stats.json`, `NLP_stats.json`, `component2_run_stats.json`. The new bundle did not include replacement stats JSONs; the per-year/type counts are in `reports/COMPONENT2_REPORT.md` instead.
- `output_v1/` (the documented snapshot of the submitted 1,400/840 outputs) was deleted on 26 Nov 2026 after the new outputs and views were verified.
