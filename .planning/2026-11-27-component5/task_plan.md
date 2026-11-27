# Component 5 revision — task plan (2026-11-27)

## Goal
Make Component 5 consume C1 cutoff-local views, replace padded fusion with score fusion,
evaluate with strict hits + fair baselines + CIs, add a trajectory ablation, then regenerate
all C5 outputs and replace the superseded ones.

## Decisions (user, this session)
- **No model changes**: SciBERT, SPECTER v1 (`allenai/specter`), Node2Vec stay. No SPECTER2,
  no MiniLM, no context enrichment, no retraining. Hyperparameters MAY be tuned if evidence
  shows a benefit, and each change must be recorded.
- `TOP_K_EVAL = 75` (confirmed).
- Trajectory ablation included as a separate row, never merged into the main alpha sweep.
- Outputs: verify new, then delete superseded (CONVENTIONS.md standing rule); no `output_v2/`.
- n=75 per setting; >=10 seeds; Wilson 95% CI; McNemar paired comparisons.

## Phase 0 — Audit (complete)
- [x] Read C5 README, working_log, both ablation outputs.
- [x] Read reviewer plan, C1 change log, C4/C6 README+logs, CONVENTIONS, root README, findings.
- [x] Verify on disk: six train views, active C2 counts, validation_common unit tests 7/7.
- [x] Grep C5 scripts: no `--canonical-source`, `fusion_mode`, `strict_hit`, `validation_common`.

## Phase 1 — C1 consumer wiring (01–04)
- [x] Add `--canonical-source` to 01/02/03/04; default = whole-corpus (reproducibility),
      explicit = `preprocessing/output/{DOMAIN}_{CUTOFF}_train`.
- [x] Build slices per (domain, cutoff) from train views only; edge year <= cutoff;
      train-only crosswalk labels. Drop stale `EXPECTED_CANONICAL` hardcode.
- [x] Assertions: manifest leak flags, source SHA-256, year bounds, ID/domain consistency,
      endpoint resolution. Atomic writes.
- [x] Acceptance: six cutoffs (NLP 2021/22/23, COVID 2020/21/22); no record with year > cutoff.

## Phase 2 — Fusion + candidate quality (04)
- [x] Score fusion: `alpha*cos_struct + (1-alpha)*cos_sem` as primary `score` mode.
- [x] `fusion_mode in {score, padded, concat_proj}`; tag every gap meta; keep `fused_score` field.
- [x] Exclude zero-vector entities from candidate generation.
- [x] Trajectory ablation data: per-year scores at cutoff and cutoff-1 so 05 can compute
      `sim_t * max(0, sim_t - sim_{t-1})` as its own row.
- [x] Acceptance: 3 modes available via `--fusion-mode`; primary `score` mode run for all
      5 alphas × 6 cutoffs with `fusion_mode=score` in every meta; no legacy blanks.

## Phase 3 — Evaluation (05 + new files)
- [x] 05 imports `evaluation.validation_common`; strict primary, lenient secondary, strict-rel.
- [x] New `component5/baselines.py`: token-overlap Jaccard, co-occurrence, embedding-only (a=0),
      temporal link-prediction; same no-edge + near-duplicate filters; own pool.
- [x] New `component5/eval_all.py`: all settings x 6 cutoffs, top-75 each, >=10 seeds,
      Wilson CI on every rate, McNemar paired; writes `statistics.json/.md`.
- [x] Headline alpha = 0 (C9); alpha=0.5 stays as fusion control row.
- [x] Acceptance: unit-test case lenient=1/strict=0 passes through the full evaluator;
      no comparator draws from another setting's pool.

## Phase 4 — Regenerate and verify
- [x] Run 01 -> 02 -> 03 -> 04 -> 05 -> eval_all end-to-end on cutoff views.
- [x] py_compile all scripts; reload every generated artifact; counts/schema/spot checks.
- [x] Record actual runtimes/memory and any parameter change in progress.md.
- [x] Verify new outputs BEFORE deleting superseded ones.

## Phase 5 — Docs and cleanup
- [x] Rewrite `component5/README.md` (new run order, counts, no historical reconciliation table).
- [x] Update `working_log.md`, root `README.md`, `PROJECT_REPORT_SECTIONS.md` stale numbers.
- [x] Delete superseded C5 outputs only after verification; re-list directory afterwards.
- [x] List follow-ups with file:line for C6/dashboard.

## Out of scope
- Any model swap or retraining (explicit user constraint).
- C6 velocity rewrite (separate component), dashboard alpha alignment (label demo-only at most).
- Corpus re-harvest (2,800/1,200 corpus already active upstream).
