# Component 6 revision — task plan (2026-11-27) — COMPLETE

## Goal
Migrate Component 6 to the regenerated cutoff-local Component 5 outputs; replace the fixed
velocity window and inverted priority rule with the reviewer's rolling cutoff-local velocity
and clamped priority; adopt strict hits / fair baselines / CIs; regenerate and verify; then
replace the superseded outputs and update all docs.

## Decisions (user, this session)
- No model changes or retraining. SciBERT / SPECTER v1 / Node2Vec frozen. C8 context enrichment is out of scope.
- S2 API key was requested by the user via the official form; it did not arrive. Live probe returned
  HTTP 429, so mention velocity remains the intended mode and is labeled as such everywhere.
- Outputs: verify new, then delete superseded (CONVENTIONS.md standing rule). No output_v2/.
- Relation F1 for RoBERTa/PubMedBERT was attempted as a tracked item; blocked by missing script
  and missing trained checkpoints (see Phase 6). Documented, not fabricated.
- Corrected numbers are LOWER under strict validation. Honest lower numbers are the deliverable.

## Phase 0 — Audit (complete)
- [x] Read component6/README.md, working_log.md, both ablation md outputs, all four scripts.
- [x] Read reviewer change doc (C2 rolling velocity, C5 eval, C9 alpha, C10 release), CONVENTIONS.md,
      root README, PROJECT_REPORT_SECTIONS, C5 task plan + progress, C4 README.
- [x] Verified on disk: C5 gaps are cutoff-local with fusion_mode=score; C5 eval is strict-hit with
      Wilson CIs; cutoff views exist with validated manifests.
- [x] Recorded on-disk evidence in findings.md (counts, schemas, file:line contradictions).
- [x] Checked S2 key presence as a boolean (False). Ran the cheap probe (HTTP 429).

## Phase 1 — Shared config + audit gate (complete)
- [x] Created component6/common.py: output-root override (COMP6_OUTPUT_DIR), cutoff constants,
      artifact path helpers, view validation via component5.common.CutoffView, atomic JSON IO.
- [x] Validated all six cutoff views before any rewrite (leak flags, source hashes, counts, years).
- [x] Ran the S2 reachability probe (429) and kept the mention path; no long unauthenticated fetch.

## Phase 2 — Velocity + rerank (01/02/03) (complete)
- [x] 02: --cutoff-year, --window-years K=3, --legacy-endpoint; mean-of-deltas over [c-K+1,c];
      citation-weighted counts when cache non-empty; per-cutoff entity_velocity_{domain}_cutoff{c}.json;
      vel_window + citation path in every output.
- [x] 01: 429 treated as unreachable; --max-requests safety cap; paths via shared API.
- [x] 03: cutoff-aware velocity lookup; new C5 cutoff gap files; join on cutoff-local IDs from
      the matching train view; clamped priority (vel to [0,P95], piecewise fallback) + diversity cap
      <=2 pairs per entity; meta tags; legacy mode for before/after.

## Phase 3 — Evaluation (04) (complete)
- [x] Reused component5.baselines + evaluation.validation_common: strict primary, lenient secondary,
      Wilson CI, McNemar; no copied hit logic.
- [x] Headline alpha=0; alpha=0.5 fusion control. 10 seeds; each comparator from its own pool.
- [x] Legacy vs corrected under the same strict metric; top-10 gaps at the latest evaluated cutoff.

## Phase 4 — Regenerate and verify (complete)
- [x] py_compile all scripts; full 01->02->03->04 run into COMP6_OUTPUT_DIR staging (146 files).
- [x] Reloaded every artifact: counts, schemas, cutoff bounds, fusion_mode, citation path, CIs,
      formula invariants, diversity caps. Verification gate: 1,319 checks PASS.
- [x] After explicit user approval, deleted the superseded 79-file output and moved staged files in.
      Re-listed: 146 files, zero stale year-named/flat files. Final gate re-run on live output: PASS.

## Phase 5 — Docs + downstream (complete)
- [x] Rewrote component6/README.md + working_log.md with new formulas, run order, honest results.
- [x] Updated root README.md, PROJECT_REPORT_SECTIONS.md (old table marked HISTORICAL).
- [x] dashboard/config.py velocity_window(cutoff,k=3) + C6_LATEST_CUTOFF; gap_engine rolling window;
      export_real_citations.py and data_loader.py on per-cutoff files; app.py alpha=0 headline.
      Dashboard smoke: 20,864 NLP / 5,837 COVID velocity rows load, labels = mention.

## Phase 6 — Relation F1 (blocked by missing inputs; documented)
- [x] Verified the reviewer's script path does not exist; only SciBERT has relation/model.pt;
      RoBERTa/PubMedBERT checkpoint dirs contain tokenizer/labels only.
- [x] Wrote component2_entity_relation_extraction/reports/RELATION_F1_COMPARISON.md with the
      three-backbone evidence table, the blocker and three resolution options. No numbers fabricated.
- [ ] Cannot complete without retraining (forbidden this revision) or supplied weights. User decision required.

## Out of scope
- Any model swap or retraining; C8 context enrichment; corpus re-harvest.
- Multi-hour unauthenticated S2 fetch without explicit user approval.
