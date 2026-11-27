# Component 6 — S2 citation fetch (2026-11-27, key available)

## Governing requirement
- `REVIEWER_CHANGES_CODEWISE.md:85-124` change-package C2: "Retry the citation fetch first. Re-run
  `01_fetch_citations.py --force` from the Mac. Only if the cache is still empty do we keep the
  mention fallback."
- `component6/working_log.md:50` follow-up 1: with S2_API_KEY, delete both FALLBACK.txt flags and
  re-run `01 --force → 02 --force → 03 --force → 04 --force`; only then may results be described
  as citation-weighted.
- `CONVENTIONS.md:3-12`: verify new outputs, delete old, keep only new, no output_v2/.

## Verified on disk (real probes, 2026-11-27)
- Key at `~/.config/semantic-scholar/api_key` (0600), 44 chars, prefix `s2k-c`. `S2_API_KEY`
  is NOT inherited by non-login subprocesses in this runtime — must be loaded explicitly.
- `component6/.s2_api_key` is NOT a key (24-byte leftover note, starts `chmod`).
- Unauthenticated probe: 5/6 requests 429. Authenticated single search: 2/5 200, 3/5 429 —
  key works but is heavily rate-limited. Probe in `01` treats a single 429 as fatal → false
  fallback with a working key. Per-paper 429 path sleeps 30s once and returns None (no retry).
- Batch-by-title endpoint (`/graph/v1/paper/search/batch`) → HTTP 405 (does not exist).
- Batch-by-ID endpoint (`POST /graph/v1/paper/batch`) WORKS with retries:
  - `ACL:<paper_id>`: 10 ids → 6 resolved, 25 → 22 (88%), 50 → 47 (92%).
  - `DOI:<doi>` (DOI stripped from `https://doi.org/`): 10 → 8, 25 → 20, 50 → 44 (88%).
  - `OpenAlex:<W…>` and `ACL:` old-style IDs often return null / "No valid paper ids given".
- Unique paper ids: NLP 2,800 (all in `component2/.../NLP_extracted.json`, all have titles);
  COVID 1,194 (1,092 have DOI = 91%). All cutoff-view paper_ids are a subset of C2 paper ids
  (NLP 1,600/2,000/2,400; COVID 394/594/794 — 100% overlap), so a populated cache genuinely
  drives corrected velocity.
- No citation-count field exists anywhere else in the project outputs (full JSON scan: 0 hits).
  The S2 fetch is the only source.

## Post-fetch findings
- Accepted batch run coverage: NLP 1,806/2,800 (64.5%), COVID 931/1,194 (78.0%).
- Coverage by year (real counts from cache + extracted.json):
  NLP 2018 0/400, 2019 0/400, 2020 399/400, 2021 398/400, 2022 352/400, 2023 399/400,
  2024 258/400. COVID 2019 128/200, 2020 112/200, 2021 161/200, 2022 141/200,
  2023 193/200, 2024 196/200.
- Consequence: NLP cutoff 2021 window [2019,2021] has n_2019 = 0 → velocity is effectively
  2021 citation volume, not a growth rate. Disclosed as provisional in README/working_log.
- `/paper/search` stayed throttled throughout; the bounded targeted fill for NLP 2019/2022
  was stopped before writing, so the accepted cache is exactly the batch result.

## Decisions
- Add a batch-by-external-ID path to `01_fetch_citations.py` with bounded 429 retry/backoff;
  keep title search as fallback for IDs the batch cannot resolve. Never fabricate counts.
- Coverage percentage will be recorded in the cache metadata and stated in docs; papers with no
  resolved citation count contribute 0 (the producer's existing rule), so partial coverage is
  disclosed, not hidden.
- Stage all outputs via `COMP6_OUTPUT_DIR`; verify; then delete superseded tree and move new in.
