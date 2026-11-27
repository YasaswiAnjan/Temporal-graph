# Progress — Component 5 revision

## 2026-11-27 — session start
- User approved: non-model changes 1-8, n=75, trajectory ablation included, regenerate and replace
  superseded outputs. Model stack frozen; hyperparameters may be tuned with evidence.
- Audited C5 and all governing docs; findings written to `findings.md`.
- Ran `evaluation/test_validation_common.py`: 7/7 OK.
- Phase 0 complete; Phase 1 starting.
- Created `component5/common.py` (shared cutoff paths, CutoffView validation, atomic JSON IO).
  Verified all six views via `CutoffView.validate()`: NLP 2021/2022/2023 and COVID
  2020/2021/2022 — leak checks, source SHA-256, counts, year bounds, crosswalk, endpoints all PASS.
- Launched 3 parallel implementation workstreams (01-02, 03-04, 05+baselines+eval_all).
- Environment check: python 3.12.7, torch 2.8.0 (CUDA **not** available), transformers 4.55.2,
  faiss 1.15.1, node2vec 0.5.0, networkx 3.3, rapidfuzz 3.14.6, scipy 1.13.1, numpy 1.26.4.
  SPECTER model is present in HF cache (`models--allenai--specter`). Free RAM pages ≈240 MiB
  at check time — CPU-only SPECTER re-encoding is the main runtime/memory risk; no model swap allowed.
  Disk: 33 GiB free. Current C5 output: 184 files / 98 MB (catalogued for verify-then-delete).

## 2026-11-27 — completion
- Three parallel workstreams rewrote 01–02, 03–04, 05+baselines+eval_all; `py_compile` clean.
- Debugged SPECTER: HF client hung; fetched official weights via curl (419,803,023 B,
  sha256 a260abd9…) into local cache. BERT import hung via lazy TensorFlow import —
  fixed with `TRANSFORMERS_NO_TF=1`. `use_safetensors=False` needed (repo has only .bin).
  These are format/env fixes; model and weights unchanged. `--batch-size 32` on CPU.
- Smoke run COVID 2020: exit 0. Fixed staging-path bug in 03 log and top-gaps cutoff in 05.
- Full six-cutoff rebuild: `EXIT=0` at 12:07 IST. Node2Vec ~25 min, SPECTER ~15 min.
- Fixed co-occurrence baseline (`view.entities`, not `view.extracted`); re-ran eval_all.
- Verification script PASS: 24 slices, 24 structural, 6 semantic, 30 gaps + 30 meta +
  30 traj + 6 candidate pools; cutoff IDs/crosswalks/years/fusion scores checked.
- Verified new outputs, deleted old `component5/output/`, moved staged outputs in
  (198 files, 384 MB). Re-listed; no stale-year gap files remain.
- Results: NLP α=0 strict 2.7%/0.0%/0.0%; COVID α=0 13.3%/13.3%/14.7%;
  trajectory best in NLP 2021/22 and COVID 2021. Lenient ~90% (old metric inflated).
  Coverage limit: 6–21 of top-75 pairs have both IDs mapped to holdout.
- Docs updated: `component5/README.md`, `working_log.md`, root `README.md`,
  `PROJECT_REPORT_SECTIONS.md`. Full run log saved at `.planning/2026-11-27-component5/full_run.log`.
