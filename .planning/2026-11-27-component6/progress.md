# Progress — Component 6 revision

## 2026-11-27 — session start
- User approved the C6 migration and asked whether it is acceptable without an S2 API key:
  yes — mention velocity is the intended offline mode; all fixes are signal-independent.
- User requested the key from the official form (screenshot confirmed the 3 required fields);
  a 50+ word use case, endpoint list and request-volume answers were drafted.
- Loaded skills planning-with-files and pipeline-component-refactor; created this plan.
- Audit findings recorded in findings.md. Environment: /opt/anaconda3/bin/python3.
- Git repo is the home directory with many unrelated deletions; no git operations will be performed.

## 2026-11-27 — Phase 0/1 audit results (real execution)
- All six cutoff views validated via component5.common.CutoffView (leak flags, source SHA-256,
  counts, year bounds, crosswalk, endpoints all PASS): NLP 2021/2022/2023 (16k/20k/24k train
  papers) and COVID 2020/2021/2022 (400/600/800 train papers).
- All 30 C5 gap files contain 500 pairs and fusion_mode=score. Gap records carry the expected
  9 fields; IDs are cutoff-local canonical IDs.
- S2 live probe returned HTTP 429 "Too Many Requests ... apply for a key" on the shared
  unauthenticated pool. Mention velocity is therefore the only honest path available now.
- Created component6/common.py (shared config/API): verified by py_compile and a smoke import
  of velocity_window, mean_of_deltas, p95, citation_path and path helpers.
- Three stage rewrites (01+02, 03, 04) dispatched in parallel with disjoint file ownership;
  workers may only py_compile, not run the pipeline or delete outputs.

## Blocker found — review item "C6" relation F1 (component2 tree)
- REVIEWER_CHANGES_CODEWISE.md:225-238 names com2_using_3models/scripts/eval_scierc_relation_f1.py
  but that directory and script do NOT exist in this project.
- Actual tree: component2_entity_relation_extraction/scripts/eval_relation.py (no --model flag;
  hardcoded SciBERT checkpoint), and extract_entities_relations_multimodel.py (has --model and
  --step train-relation/f1).
- On disk: relation/model.pt exists ONLY for scibert_scierc. roberta_scierc/relation and
  pubmedbert_scierc/relation contain only labels.json + tokenizer files — no trained model.
  Their scierc_test_f1.json files are ENTITY F1 (0.5642 / 0.6082; SciBERT 0.5974), not relation F1.
- Consequence: relation F1 for RoBERTa/PubMedBERT cannot be measured without training relation
  models, which the no-retraining constraint forbids. Will be reported honestly, never fabricated.

## 2026-11-27 — Phase 4 integration (real execution)
- All three stage rewrites integrated: py_compile clean on all component6/*.py.
- Smoke run (NLP 2021) passed: fused 2/75, corrected 1/75, legacy 2/75 strict.
- Full rebuild into staging_full: 146 files (4 citations, 8 velocity + 8 logs, 60 reranked,
  60 reranked_legacy, 4 ablation, 2 top gaps). Runtime ~25s total.
- Verification gate (.planning/.../verify_outputs.py): 1,319 checks PASS on first full pass after
  correcting two verifier assumptions (comparisons keyed by test name with by_cutoff; random
  baseline pooled n=750 over 10 seeds). No output defect was found.
- User explicitly approved the destructive replacement. Old 79-file output deleted, staged
  146 files moved in, re-listed: zero stale year-named or flat velocity files remain.

## 2026-11-27 — Phase 5/6 downstream + reviewer follow-up
- dashboard/config.py: VEL_WINDOW scalar replaced by velocity_window(cutoff,k=3);
  C6_LATEST_CUTOFF={NLP:2023,COVID:2022}; ALPHA_CHOICES labeled demo-only.
- dashboard/gap_engine.py: rolling W(t)=[t-2,t] with fallback anchor when the CSV lacks year t.
- dashboard/export_real_citations.py: rewritten for per-cutoff uppercase files, metadata
  citation_path, uppercase FALLBACK flags; CSV values labeled display proxy from mention velocity.
- dashboard/data_loader.py: velocity path uses uppercase domain + latest cutoff; citation_path
  from metadata; FALLBACK flag uppercase. Smoke: 20,864 NLP / 5,837 COVID velocity rows load,
  label=mention, flag=mention; reranked gaps 371 / 258 rows.
- dashboard/app.py: default alpha 0.0 (headline), help text reflects P95 clamp + diversity cap.
- Wrote component2_entity_relation_extraction/reports/RELATION_F1_COMPARISON.md with the verified
  three-backbone evidence table, the blocker, and three explicit resolution options. No numbers fabricated.
