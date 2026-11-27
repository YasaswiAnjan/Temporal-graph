# Project conventions

## Output lifecycle (standing rule, 25 Nov 2026)

When a processing step produces new outputs, **delete the old outputs and keep only the new ones**.

- Verify the new outputs first (counts, schema, a spot check), then remove the superseded files/folders.
- Applies to sampled corpora, extraction outputs, graphs, embeddings, gap lists, reports and evaluation results.
- This supersedes the earlier "keep `output_v2/` beside the old outputs so they can be diffed" suggestion in the revision plans. Do not keep both versions by default.
- Exception: raw harvested/source files are inputs, not outputs — keep them (they define the sampling pool).
- The previously generated numbers remain recorded in the submitted paper PDF and in the change log; a separate backup folder is not required.

Logged in `changes/DATA_COLLECTION_CHANGES.md` (Change 7) and `data_collection/SAMPLING_REVISION_NOTE.md`.
