# Component 6 Development Log

## Scope

Two revisions are recorded here. The 2026-11-27 migration rebuilt Component 6 on cutoff-local Component 5 outputs and the reviewer's revised methodology (change-packages C2 / C5 / C9 in `REVIEWER_CHANGES_CODEWISE.md:85-124,178-221,277-283`). The second 2026-11-27 pass completed the reviewer's C2 "retry the citation fetch first" item using a now-available Semantic Scholar API key, replacing mention velocity with citation-weighted velocity.

User decisions in force (`.planning/2026-11-27-component6/task_plan.md:9-17`): no model changes or retraining; verify new outputs then delete old per `CONVENTIONS.md:3-12`; honest (possibly negative) corrected numbers are the deliverable.

## What was done (citation-weighted rebuild, this session)

1. **`01_fetch_citations.py` upgraded** — added a batch-by-external-id primary path (`POST /graph/v1/paper/batch`, 50 ids/call): `ACL:<paper_id>` for NLP and `DOI:<doi>` for COVID. Bounded 429 retry/backoff, a second retry pass for failed chunks, a batch-based reachability probe, and a `{domain}_citation_coverage.json` provenance sidecar. The title-search path remains as `--title-fallback`, and the empty-cache + `FALLBACK.txt` behaviour is unchanged for a genuinely unreachable API.
2. **Two failed fetch attempts were diagnosed and corrected** — the first used `--title-fallback` while `/paper/search` was throttled; the second exposed a control-flow bug where one all-retries-failed chunk aborted the whole loop (NLP stopped at 750/2,800). Both were fixed before the accepted run; see `.planning/2026-11-27-component6-citations/progress.md`.
3. **Accepted fetch** — `01 --force --max-requests 0` into a staged output dir with the key loaded from `~/.config/semantic-scholar/api_key`. Caches: NLP 1,806/2,800 (64.5%), COVID 931/1,194 (78.0%). No fallback flags. Full log in the planning folder.
4. **Rebuilt all stages** in the same staging dir: `02` corrected + legacy, `03` corrected + legacy, `04` single strict evaluation. Every velocity/build-log/rerank artifact declares `citation_path: Semantic Scholar API (citation-weighted)`.
5. **Verified, replaced, re-verified** — 1,703 checks passed on the staged tree (146 files), including recomputation of sampled velocities from raw train records + the citation cache; superseded tree removed; gate re-run on the live output.

## Verification (1,703 checks passed)

- All six cutoff views validated (leak flags, source SHA-256, counts, year bounds, crosswalk, endpoints).
- Citation caches non-empty, no `FALLBACK.txt` flags, coverage sidecars consistent with cache sizes, `api_key_used: true`.
- Velocity files: 6 corrected + 2 legacy, each with a matching build log and `vel_window`; every canonical ID in the matching train view present; sampled velocities recomputed independently from records + cache match to 1e-6.
- Reranks: 30 payloads + 30 metas in `reranked/` and the same in `reranked_legacy/`; diversity retention verified per file; priority formula and P95 clamp rechecked on the top 10.
- Evaluation: 5 settings × 3 cutoffs × 2 domains, strict hits primary, Wilson 95% CIs, 10 seeds, own-pool random baseline, McNemar in `_metadata.comparisons`.
- Output tree counted on disk: **146 files** = 4 citations + 16 velocity/build logs + 60 `reranked/` + 60 `reranked_legacy/` + 4 ablation + 2 top gaps.

## Results (as produced, not tuned)

Final strict hits / 75 (full Wilson CIs in `component6/output/ablation_velocity_{NLP,COVID}.md`):

| Setting | NLP 2021 / 2022 / 2023 | COVID 2020 / 2021 / 2022 |
|---|---|---|
| fused alpha=0 (headline) | 2 / 0 / 0 | 10 / 10 / 11 |
| velocity corrected | 4 / 1 / 0 | 9 / 7 / 3 |
| velocity legacy | 1 / 1 / 0 | 5 / 4 / 4 |
| random (pooled n=750) | 0 / 0 / 0 | 0 / 0 / 1 |

Corrected re-ranking **does not beat fused-only overall** under strict hits; neither does legacy. Paired McNemar (`ablation_velocity_{domain}.json` → `_metadata.comparisons`): corrected-vs-fused and legacy-vs-fused both `b=0`, `c=0`, `p=1.0` in each domain at every cutoff. NLP 2021's 4/75 vs 2/75 is a raw-count difference with zero discordant pairs and is not significant. Top-10 corrected gaps are at the latest evaluated cutoff (NLP 2023, COVID 2022), not 2024. No result was re-run or selected for a favourable sign.

## Blockers / honest non-results

- **Coverage is partial and year-skewed.** NLP 2018–2019 are 0% covered because S2 does not resolve old-style ACL Anthology ids via `ACL:`; only 1,806/2,800 papers were resolved. COVID resolved 931/1,194 (106 have no DOI). Unresolved papers contribute zero to their year's count. NLP cutoff 2021 (`W=[2019,2021]`) is therefore provisional — its velocity is effectively 2021 citation volume. A bounded targeted title-search fill was attempted but the throttled `/paper/search` endpoint made it too slow; it was stopped before writing, so the accepted cache is exactly the batch result. Do not claim a complete citation-impact evaluation.
- **Relation F1 — CLOSED by user decision (2026-11-27).** RoBERTa/PubMedBERT relation F1 is **not required**; no retraining or evaluator work will be done. The reported relation result is SciBERT only: F1 **0.6890** (`checkpoints/scibert_scierc/relation/scierc_relation_test_f1.json`), or **0.6757** against the newer handoff bundle — both with provenance recorded in `component2_entity_relation_extraction/reports/RELATION_F1_COMPARISON.md`. Their `scierc_test_f1.json` values are entity F1, never reported as relation F1.

## HISTORICAL numbers (superseded — do not reuse)

- **HISTORICAL** — the mention-velocity build: empty caches + `NLP_FALLBACK.txt`/`COVID_FALLBACK.txt`, strict hits NLP `1/0/1` and COVID `6/3/3` (corrected), legacy `2/1/0` and `3/1/4`, 79-file output tree, all labels "mention velocity". Current source of truth: `component6/README.md` and the 146-file tree under `component6/output/`.
- **HISTORICAL** — old whole-corpus `entity_velocity_{NLP,COVID}.json`, fixed window `(2022, 2024)` as the default, alpha=0.5 headline, lenient co-mention hit rates, 3 seeds `[42,123,456]`. Those numbers remain only in the submitted paper PDF and change log, per `CONVENTIONS.md:11`.
- **HISTORICAL** — earlier "S2 API unreachable (institutional access)" and "no key available" framing. The key now exists and the batch path works; the residual 429s are intermittent rate limiting, not an access block.

## Follow-ups

1. Improve coverage: resolve old-style ACL Anthology ids (title search or an Anthology id crosswalk), then re-run `01 → 02 → 03 → 04`. Report coverage before and after. Optional — the user confirmed the current citation-weighted run is acceptable.
