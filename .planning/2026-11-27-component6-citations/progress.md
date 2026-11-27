# Progress — Component 6 citation-weighted rebuild

## 2026-11-27 — session start
- User reported the S2 API key is now configured and asked to complete the work left undone
  because no key was available (component6 working_log.md:50 follow-up 1).
- Loaded skills `pipeline-component-refactor` and `planning-with-files`.
- Audit complete; see findings.md for every on-disk probe and its result.

## 2026-11-27 — Phase 1/2 (real execution)
- Added batch-by-external-ID path to `01_fetch_citations.py` (`ACL:` NLP, `DOI:` COVID),
  bounded 429 retry, 2-pass retry for failed chunks, coverage sidecar, batch-based probe.
- First full run (with `--title-fallback`) was KILLED: `/paper/search` stayed 429 and the
  script burned ~4 min on retries before falling into 1,500 title searches.
- After a 240s cooldown, `/paper/batch` worked (200) while `/paper/search` stayed 429 →
  relaunched batch-only (`--force --max-requests 0`, no title fallback). Probe via batch.
- Second run exposed a control-flow bug: one all-retries-failed chunk hit `break`, dropping
  all later chunks (NLP stopped at 750/2,800). Fixed to `continue` and retry in pass 2.
- Accepted run: 1,806/2,800 NLP (64.5%) and 931/1,194 COVID (78.0%), no FALLBACK flags.
- Coverage-by-year analysis: NLP 2018/2019 = 0% (old-style Anthology ids unresolvable);
  COVID 56–98%. Targeted title-search fill for NLP 2019/2022 was attempted but throttled
  `/paper/search` made it too slow; killed before it wrote anything. Caveat disclosed in docs.

## 2026-11-27 — Phase 3/4 (real execution)
- Full rebuild in staging: 02 corrected + legacy, 03 corrected + legacy, 04 strict eval.
- Verification gate (1,703 checks) PASS on staged tree; superseded tree deleted; staged tree
  moved into `component6/output/`; gate re-run on live output PASS. 146 files, zero stale flags.

## 2026-11-27 — Phase 5/6 (real execution)
- Docs rewritten: `component6/README.md`, `component6/working_log.md`, root `README.md`,
  `PROJECT_REPORT_SECTIONS.md`. Final grep: no remaining current-state "no key / mention
  velocity / path never ran" claims in those files.
- Dashboard: `app.py` label fixed; `export_real_citations.py` header corrected; CSVs
  regenerated (41,728 NLP + 11,674 COVID rows); `data_loader` reports `api` path for both.
- Final strict hits / 75: NLP fused 2/0/0, corrected 4/1/0, legacy 1/1/0;
  COVID fused 10/10/11, corrected 9/7/3, legacy 5/4/4. All McNemar b=c=0, p=1.0.

## 2026-11-27 — scope closure
- User confirmed RoBERTa/PubMedBERT relation F1 is not required. Closed the item as a scope
  decision (not a blocker) in `component6/README.md`, `component6/working_log.md`,
  `.planning/.../task_plan.md`, and rewrote `RELATION_F1_COMPARISON.md` as a closed evidence
  record. Reported relation F1 remains SciBERT-only (0.6890 / 0.6757).

## Errors encountered and resolutions
| Error | Attempt | Resolution |
|---|---|---|
| `--title-fallback` run burned minutes on throttled `/paper/search` | 1 | Killed; switched to batch-only and cooldown |
| One failed batch chunk aborted the whole loop (28.5% NLP coverage) | 2 | Changed `break` → `continue`; pass 2 retries failed chunks |
| Verifier looked for `citation_cache_size` in payload metadata | 1 | Read it from the build log instead |
| Verifier used `.name` on a loaded dict | 2 | Replaced with a plain label string |
| Targeted title fill too slow under 429s | 1 | Killed before write; disclosed coverage caveat instead |
