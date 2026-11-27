# Component 6 revision — on-disk findings (2026-11-27)

## Governing requirements (file:line)
- REVIEWER_CHANGES_CODEWISE.md:85-124 — change-package "C2" is the Component 6 folder:
  fixed (2022,2024) window -> rolling W(c)=[c-K+1,c], K=3; per-cutoff velocity files;
  negative-velocity inversion fix; P95 cap; <=2 pairs per entity in top-75; retry S2 first.
- REVIEWER_CHANGES_CODEWISE.md:178-221 — strict hit primary, lenient secondary, own-pool baselines,
  Wilson CI, McNemar; component6/04_evaluate.py:117 duplicated hit check, :285-287 wrong random pool.
- REVIEWER_CHANGES_CODEWISE.md:277-283 — headline alpha=0; component6/04_evaluate.py:252,269 use 0.5.
- REVIEWER_CHANGES_CODEWISE.md:225-238 — change-package "C6" is component2 relation F1, two commands.
- CONVENTIONS.md:3-12 — verify new outputs, delete old, no output_v2 (supersedes C10 item 4).
- README.md:279 — C6 still reads old whole-corpus C5 gap filenames and fixed window.

## Current C6 code (verified by grep)
- 01_fetch_citations.py:38 reads S2_API_KEY; :39 /graph/v1/paper/search; :40 REQUEST_DELAY=1.0 with key else 3.5.
- 02_entity_velocity.py:45 VEL_WINDOW_DEFAULT=(2022,2024); :187 single per-domain output.
- 03_rerank.py:48 _velocity_path(domain); :241 priority = fused * vel_mean (negative allowed).
- 04_evaluate.py:58 TOP_K_EVAL=75; :59 seeds [42,123,456]; :117 lenient co-mention; :252/:269 alpha 0.5.
- C6 ablation NLP md shows XLT in 6/6 top rows (single-entity dominance).

## New upstream source of truth (verified by reading files, not docs)
- component5/output/gaps/{DOMAIN}_{CUTOFF}_alpha{alpha}.json + _meta.json + _traj.json.
  cutoffs: NLP 2021/2022/2023, COVID 2020/2021/2022. meta has fusion_mode=score.
  gap record keys: entity_a, entity_b, surface_form_a, surface_form_b, structural_score,
  semantic_score, fused_score, alpha, year. IDs are cutoff-local canonical IDs.
- preprocessing/output/{DOMAIN}_{CUTOFF}_train/{DOMAIN}_entities.json carries the same ID space;
  C6 velocity MUST be computed from these views, not whole-corpus component2 entities.
- component5/common.py::CutoffView validates leak flags, source SHA-256, counts, year bounds,
  crosswalk completeness and relation endpoints; reuse it rather than re-implementing.
- evaluation/validation_common.py exposes lenient_hit, strict_hit, strict_rel_hit, wilson_ci,
  mcnemar, build_paper_entity_index, build_paper_relation_index.

## Scale / credentials
- 3,994 unique paper_ids in whole-corpus C2 entities (2,800 NLP + 1,194 COVID).
- S2_API_KEY present: False (checked as boolean only; value never printed).
- S2 docs: key emailed after form, no SLA; 1 RPS introductory. Community reports range minutes to weeks.
