# Component 6 — citation-weighted rebuild (2026-11-27) — COMPLETE

## Goal
Use the now-available S2 API key to complete the reviewer's C2 "retry the citation fetch first"
item: populate the citation caches, rebuild all four stages with real citation-weighted velocity,
verify, replace the superseded mention-velocity outputs, and update every downstream doc/consumer.

## Decisions
- No model changes or retraining. Frozen: SciBERT / SPECTER / Node2Vec, all constants from the
  2026-11-27 revision (K=3, alpha=0 headline, strict hit top-75, 10 seeds, P95 clamp, diversity cap).
- Batch-by-external-ID (`ACL:` NLP, `DOI:` COVID) is the primary fetch path; single title search
  is a fallback for unresolved IDs. Bounded retry on 429; no fabricated counts.
- Outputs: staged via `COMP6_OUTPUT_DIR`, verified, old tree deleted, only new kept (CONVENTIONS.md).
- Honest numbers, including low hit rates and **disclosed partial coverage**, are the deliverable.

## Phase 0 — Audit (COMPLETE)
- [x] Read reviewer C2, both C6 docs, all four scripts, all planning files.
- [x] Verified key presence/format, 429 behaviour, batch endpoints, ID-space overlap, data scale.

## Phase 1 — Fetch code (COMPLETE)
- [x] Rewrote `01_fetch_citations.py`: external-ID batch path + bounded 429 retry + 2-pass retry
      + coverage sidecar + batch-based probe; title-search fallback retained.
- [x] py_compile + live smoke test (10/10 resolved).
- [x] Fixed two real defects found during live runs: title fallback used while search was
      throttled; one failed chunk aborted the whole loop, silently dropping later chunks.

## Phase 2 — Fetch (COMPLETE)
- [x] Accepted run: `01 --force --max-requests 0` into staging with the key loaded from its file.
- [x] Caches: NLP 1,806/2,800 (64.5%), COVID 931/1,194 (78.0%). No FALLBACK flags.
- [x] Coverage by year recorded; NLP 2018–2019 are 0% (old-style ACL ids unresolvable) and are
      disclosed as a caveat for cutoff 2021. Bounded title-search fill attempted and stopped
      (throttled search) before writing; accepted cache is exactly the batch result.

## Phase 3 — Rebuild (COMPLETE)
- [x] `02 --force` corrected + legacy, `03 --force` corrected + legacy, `04 --force`, all staged.
- [x] Every artifact declares `citation_path: Semantic Scholar API (citation-weighted)`.

## Phase 4 — Verify (COMPLETE)
- [x] Reloaded every artifact; 1,703 checks PASS on staged tree (146 files), including
      recomputing sampled velocities from raw train records + cache (not just metadata).
- [x] Superseded 146-file tree verified, deleted, staged tree moved in; gate re-run on live
      output: 1,703 checks PASS, no flat legacy velocity files, no FALLBACK flags.

## Phase 5 — Docs + downstream (COMPLETE)
- [x] Rewrote `component6/README.md` + `working_log.md` with coverage, new formulas' input
      description, run order, new strict-hit numbers and honest limitations.
- [x] Updated root `README.md` and `PROJECT_REPORT_SECTIONS.md` (all "no key / mention velocity"
      current-state claims removed; historical numbers explicitly marked HISTORICAL).
- [x] `dashboard/app.py` label "Min mention velocity" → "Min velocity"; corrected
      `dashboard/export_real_citations.py` header.
- [x] Dashboard smoke: py_compile clean; CSVs regenerated (53,402 rows); data_loader reports
      path_label `api` and `fallback_active: False` for both domains.

## Phase 6 — Replace (COMPLETE)
- [x] Old output tree deleted after verification; staged tree moved into `component6/output/`.
- [x] Final gate on live output: PASS.

## Out of scope
- Relation F1 — CLOSED by user decision: SciBERT-only is the reported result; RoBERTa/PubMedBERT are not required.
- Any model swap or retraining; C8 context enrichment; corpus re-harvest.
- Full title-search fill for 994 unresolved NLP papers (search endpoint throttled; documented).
