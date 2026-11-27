# Reviewer Changes — Code-wise List

**Manuscript:** Access-2026-52720, "Predicting Emerging Research Gaps in Scientific Literature via Dual-Channel Temporal Knowledge Graphs"
**Decision:** 18 Nov 2026, IEEE Access — revise and resubmit (one resubmission only). 6 reviewers.
**Project:** `/Users/anjan/Desktop/sdp/` (on the Mac; formerly `capstone_sep_15`)
**Paper:** `Temporal_Graph_Final_Paper__14_10_2026___1___2.pdf` (submitted version)
**Status of this file:** plan only — no pipeline code changed yet.
**Note:** a fuller work-package plan already exists in `sdp/changes/REVISION_IMPLEMENTATION_PLAN.md` and `sdp/changes/REVIEWER_COMMENT_CODE_CHANGE_PLAN.md` (22 Nov 2026, plan only). This file is the shorter, executable code-wise checklist built from the same reviewers, with every code location re-verified against the actual scripts in `sdp/` on 25 Nov 2026.

---

## 0. The one-sentence verdict

**The S1–S8 pipeline architecture stays exactly as it is.** No stage is added, removed, or reordered. What changes are the *constraints inside* the stages: what data each stage is allowed to see at a cutoff, how the two embedding channels are combined, how a "hit" is defined, which pool each baseline is drawn from, and how uncertainty is reported. Those five constraint changes answer R1, R3, R5 and R6 — the blocking reviews. Everything else is supporting evidence.

### What all 6 reviewers agree is broken (the blocking set)

| # | Problem | Reviewers | Paper place |
|---|---|---|---|
| 1 | **Temporal leakage** — velocity window 2022–2024 is used for cutoffs in 2021/2022, and canonical names/surface forms come from the full corpus | R1, R3, R5, R6 | §III-G, §III-H, §V-E, App. A, Eq. (19)–(21) |
| 2 | **Lenient hit** — Eq. (18): one shared ≥4-letter token per entity in any later abstract counts as a hit. It rewards name similarity, not a real relationship | R1, R3, R5, R6 | §III-H, Eq. (18), §V-C |
| 3 | **Unprincipled fusion** — Eq. (10): 128-d Node2Vec zero-padded to 768-d and added to SPECTER. The shared coordinates mean nothing | R1, R3, R6 | §III-E, Eq. (10)–(12), §VI |
| 4 | **Mismatched baselines, no uncertainty** — random baseline drawn from the α=0.5 top-500 pool, co-occurrence run at only some cutoffs, 3 seeds, no CIs, single run | R1, R3, R6 | §III-H, §V-C, §VI |

If only these four are fixed properly and re-run, the resubmission is defensible. Everything in §2 below is ordered so these four come first.

---

## 1. Constraints we CAN update (without touching the architecture)

| Constraint (current value) | New value | Where it lives | Reviewers |
|---|---|---|---|
| Cutoff visibility: canonicalisation + surface forms use the **full corpus** | Only papers with `year ≤ cutoff` may enter canonicalisation, slices, semantic input, and velocity | C2 normalise, C5 `01_build_slices.py`, `03_semantic_embeddings.py` | R1, R3 |
| Velocity window: fixed `(2022, 2024)` for every cutoff | Rolling window ending at the cutoff: `[cutoff−2, cutoff]` (K=3) | C6 `02_entity_velocity.py`, `03_rerank.py` | R1, R3, R5, R6 |
| Velocity signal: mention counts (citation lookup returned nothing) | Real citation counts when the S2 cache is non-empty; mention counts only as a flagged fallback | C6 `01_fetch_citations.py`, `02_entity_velocity.py` | R2, R3 |
| Fusion: padded vector addition, Eq. (10) | **Score fusion** as the primary mode; padded kept only as the legacy baseline; concat+projection as an optional second mode | C5 `04_fuse_and_rank.py` | R1, R3, R6 |
| Gap score: static cosine only, Eq. (12) | Static cosine stays the reported score; trajectory term is a **separate ablation**, not silently merged in | C5 `04_fuse_and_rank.py` (dashboard already has it — do not port blindly) | R2, R4 |
| Hit definition: lenient token overlap, Eq. (18) | Lenient kept as secondary metric; **strict hit is primary** (both entities extracted from the same later paper; stricter variant also requires a typed relation) | C5 `05_evaluate.py`, C6 `04_evaluate.py`, C3 | R1, R3, R5, R6 |
| Baseline pools: random from α=0.5 pool; co-occurrence at 3 cutoffs only | Every ranker draws from **its own** pool, at **all 6 cutoffs**, top-75 each | C5 `baselines.py` (new), `eval_all.py` (new) | R1, R3, R6 |
| Headline α: `α=0.5` everywhere | Headline is **α=0 (semantic-only)**; α=0.5 stays in the sweep as the fusion control | C5 `05_evaluate.py`, C6 `04_evaluate.py` | R5 |
| Statistics: 1 run, 3 seeds, no CIs | ≥10 seeds, Wilson 95% CI on every hit rate, McNemar for paired ranker comparisons | New shared `evaluation/validation_common.py` | R1, R3, R6 |
| Extraction evidence: relation F1 for SciBERT only | Relation F1 for **all three** backbones, same protocol, no retraining | `com2_using_3models/scripts/eval_scierc_relation_f1.py` (run only) | R1 |
| Canonicalisation threshold: `τ=0.85` fixed, never varied | Sensitivity at τ ∈ {0.75, 0.85, 0.95} + manual annotation on both corpora | C2 `normalize_entities.py` (both trees), new `annotation/` | R3, R4, R6 |
| Semantic input: entity name + `[type]` only, Eq. (9) | Name-only stays the reported channel; **context-enriched SPECTER2** is a Phase-2 ablation (see C8) | C5 `03_semantic_embeddings.py` | R2, R3, R6 |
| Corpus size: NLP 200/yr (1,400), COVID 140/yr (840) | Larger balanced sample from the **existing** pool — see C11. NLP pool is 25,832, COVID pool is 2,969; no new harvesting needed for the recommended size | C1 `06_preprocess_and_sample.py` | R3, R6 |

### What we do NOT change

- S1–S8 order, cumulative yearly graphs `G(t)`, FAISS `IndexFlatIP` top-20, `GAP_TOP_N=500`, `TOP_K_EVAL=75`.
- Node2Vec hyperparameters (d=128, walk 80, 10 walks, window 10, p=q=1, epochs 10, seed 42) — R2's "278-dimensional Node2Vec" is a reviewer error; the code is 128-d (`02_structural_embeddings.py:52`). Polite correction in the response letter, no code change.
- SciBERT as the production backbone — only the *evidence* for choosing it is completed (C6 below).
- No third domain in this resubmission (R4-3: defer with a written justification — one resubmission, the four blocking fixes bind first).
- No full mainstream TKGEM (e.g. RE-GCN / TComplEx) in this resubmission (R6-6: justify in text + add the cheap temporal link-prediction baseline in C5 instead).
- No dashboard Δ-term ported into the evaluated pipeline (see C4).

---

## 2. The changes, code-wise

### C1 — Cutoff-local canonicalisation and preprocessing (BLOCKING, largest change)

**Reviewers:** R1, R3. **Paper:** §III-B/C/H, §V-E.

**Current code (verified):**
- `com2_using_3models/scripts/normalize_entities.py:38` — `FUZZY_THRESHOLD=85.0`; `:51 cluster_domain`, run at `:111–130` over the **full** corpus; canonical IDs are propagated into `*_extracted.json` at `:124–130`.
- `component5/01_build_slices.py:90–109` — `build_slice` itself is cutoff-correct for edges (`if r_year > year: skip`), but its input `eid_to_canon` map comes from the whole-corpus `entities.json`. That is the leak: the graph edges are pre-cutoff, the node identities are not.
- `component5/03_semantic_embeddings.py:84,109,331–341` — representative surface form = most frequent form over the whole corpus; input text is `surface_form [type]`.

**Change — how we do it:**
1. New script `preprocessing/build_cutoff_views.py`. For each `(domain, cutoff)` in NLP {2021, 2022, 2023}, COVID {2020, 2021, 2022}:
   filter `*_extracted.json` / `*_entities.json` / `*_relations.json` to papers with `year ≤ cutoff`, then call the existing `cluster_domain` on the filtered set only, propagate the new canonical IDs, and write to `preprocessing/output/{DOMAIN}_{cutoff}/`.
2. Add `--canonical-source DIR` to `component5/01_build_slices.py`, `02_structural_embeddings.py`, `03_semantic_embeddings.py`, `04_fuse_and_rank.py`. Default stays the whole-corpus path, so old runs still reproduce.
3. Canonical IDs are **not stable across cutoffs** — write a per-cutoff crosswalk `canonical_id → most frequent surface form` so pairs can be compared across cutoffs by a stable label.

**Equation / rule (new constraint):**

$$D_c = \{\, m \mid \mathrm{year}(\mathrm{paper}(m)) \le c \,\}, \qquad \mathrm{can}_c = \mathrm{cluster\_domain}(D_c,\ \tau=0.85)$$

No mention, surface form, or relation with year `> c` may enter any input to the gap list at cutoff `c`.

**Acceptance:** for cutoff 2021, no file under `preprocessing/output/NLP_2021/` contains a paper with year > 2021; the crosswalk exists. **Decision gate:** this forces re-running C5/C6 from scratch. If time does not allow, the bounded fallback is a `leakage_report.json` quantifying (a) % of top-75 pairs whose canonical ID changes under cutoff-local clustering, and (b) hit rates with vs without post-cutoff surface forms — reported explicitly as partial compliance, not as a fix.

---

### C2 — Rolling, cutoff-local velocity + real citations (BLOCKING)

**Reviewers:** R1, R3, R5, R6. **Paper:** §III-G, App. A, Eq. (19)–(21).

**Current code (verified):**
- `component6/02_entity_velocity.py:45` — `VEL_WINDOW_DEFAULT=(2022, 2024)`; `:114–140 _compute_velocities` uses **only the two endpoints**; `:187` output path is a single `entity_velocity_{domain}.json` with no cutoff in the name.
- `component6/03_rerank.py:48 _velocity_path(domain)` — one velocity file for every year and cutoff.
- `component6/01_fetch_citations.py:64–80,115–121,232–244` — S2 title search exists; on failure it writes an empty cache + `FALLBACK.txt` and the pipeline falls back to mention counts. That fallback is why the submitted velocity is a mention velocity, not a citation velocity.

**Old equations (paper App. A):**

$$\mathrm{vel}(u)=\frac{n_{2024}(u)-n_{2022}(u)}{2024-2022}, \qquad \mathrm{VEL\_WINDOW}=(2022,2024)\ \text{for every cutoff}$$

$$\mathrm{priority}(u,v)=\mathrm{gap\_score}(u,v,t)\cdot \mathrm{mean}\big(\mathrm{vel}(u),\mathrm{vel}(v)\big) \tag{21}$$

**New equations:**

Let $n_y(u)$ be the per-year count for entity $u$ — citation-weighted if the cache is non-empty, mention count otherwise:

$$n_y(u)=\sum_{p:\ \mathrm{year}(p)=y,\ u\in E(p)} \mathrm{cit}(p) \quad \text{or} \quad n_y(u)=\big|\{p:\ \mathrm{year}(p)=y,\ u\in E(p)\}\big|$$

For cutoff $c$ and window length $K=3$, $W(c)=[c-K+1,\ c]$:

$$\mathrm{vel}_c(u)=\frac{1}{K-1}\sum_{y=c-K+2}^{c}\big(n_y(u)-n_{y-1}(u)\big) \;=\; \frac{n_c(u)-n_{c-K+1}(u)}{K-1}$$

(The mean-of-deltas telescopes to the endpoint difference; keep the mean form in code so missing intermediate years do not silently change the meaning.)

**Two further fixes inside this change:**
1. **Negative velocity inverts the ranking — fix it.** Current Eq. (21) multiplies by a possibly negative mean, so a *higher* gap score becomes *more* negative and ranks *worse*. Use the rule already in `dashboard/gap_engine.py` instead, with a cap against single-entity dominance (the paper notes 9 of the top-10 re-ranked NLP pairs contain the same entity, `XLT`):

$$\mathrm{vel}'_c(u)=\min\big(\max(\mathrm{vel}_c(u),0),\, P_{95,c}\big), \qquad \bar v=\mathrm{mean}\big(\mathrm{vel}'_c(u),\mathrm{vel}'_c(v)\big)$$

$$\mathrm{priority}_c(u,v)=\begin{cases} \mathrm{gap\_score}(u,v,c)\cdot \bar v, & \bar v>0 \\ \mathrm{gap\_score}(u,v,c), & \bar v=0 \end{cases}$$

   plus a diversity cap: at most 2 pairs per entity in the top-75.
2. **Retry the citation fetch first.** Re-run `01_fetch_citations.py --force` from the Mac (S2 was unreachable from the sandbox, not necessarily from the Mac). Only if the cache is still empty do we keep the mention fallback — and then the paper must keep calling it a *mention* velocity, never a citation velocity.

**Change — how we do it:** add `--cutoff-year` and `--window-years K` (default 3) to `02_entity_velocity.py`; write `entity_velocity_{domain}_cutoff{c}.json` with `vel_window` ending at `c`; keep the endpoint mode behind `--legacy-endpoint` for the before/after comparison. Change `_velocity_path(domain)` → `_velocity_path(domain, cutoff)` in `03_rerank.py`. Replace the scalar `VEL_WINDOW` in `dashboard/config.py:27` with `velocity_window(cutoff, k=3)`.

**Acceptance:** for cutoff 2021, `entity_velocity_NLP_cutoff2021.json` has `vel_window` ending at 2021; legacy vs corrected hit rates are both reported.

---

### C3 — Principled fusion: score fusion first (BLOCKING)

**Reviewers:** R1, R3, R6. **Paper:** §III-E, Eq. (10)–(12), §VI.

**Current code (verified):** `component5/04_fuse_and_rank.py:229–272 compute_fused_embeddings` — L2-normalise structural (128-d) and semantic (768-d), zero-pad structural to 768-d (`padded[:, :128] = norm_struct`), then `fused = α·padded + (1−α)·norm_sem`, re-normalise. Lines 264–272 are the exact code behind Eq. (10). The paper itself admits the shared first-128 coordinates have no meaning.

**Old equation (paper Eq. 10–11):**

$$\mathbf{z}_u(t)=\frac{\alpha\,\hat{\mathbf{s}}'_u(t)+(1-\alpha)\,\hat{\mathbf{e}}_u}{\|\alpha\,\hat{\mathbf{s}}'_u(t)+(1-\alpha)\,\hat{\mathbf{e}}_u\|}, \qquad \mathrm{sim}(u,v,t)=\mathbf{z}_u(t)^\top\mathbf{z}_v(t)$$

where $\hat{\mathbf{s}}'_u(t)$ is the 128-d Node2Vec vector zero-padded to 768-d.

**New equation — score fusion (primary, mandatory):**

$$\mathrm{score}(u,v,t;\alpha)=\alpha\cdot\cos\big(\mathbf{s}_u(t),\mathbf{s}_v(t)\big)+(1-\alpha)\cdot\cos\big(\mathbf{e}_u,\mathbf{e}_v\big)$$

with $\cos$ as in paper Eq. (6). No padding, no shared coordinates, no invented geometry. This is not a new invention: `dashboard/gap_engine.py:13 fused_sim` already implements exactly this (`α·cosine(un,vn) + (1−α)·cosine(us,vs)`), and `04_fuse_and_rank.py:395–404` already computes the two channel cosines separately per pair — reuse them.

**Optional second mode — concat + projection:**

$$\mathbf{z}_u(t)=\mathrm{PCA}_d\big([\hat{\mathbf{s}}_u(t);\ \hat{\mathbf{e}}_u]\big)\in\mathbb{R}^d,\quad d=128,\qquad \mathrm{sim}(u,v,t)=\cos(\mathbf{z}_u,\mathbf{z}_v)$$

PCA is fit on the cutoff slice's entities only (cutoff-local, per C1). Score fusion is mandatory; concat+projection is optional if time permits.

**Change — how we do it:** add `fusion_mode ∈ {padded, score, concat_proj}` to `compute_fused_embeddings` / `find_gaps_for_alpha`; `padded` is retained only as the legacy baseline from the submitted paper; write `fusion_mode` into the gap meta JSON (`04_fuse_and_rank.py:476–499`); keep the field name `fused_score` so C5/C6 evaluators need no change. Run all three modes × 5 α values × 6 cutoffs.

**Acceptance:** three modes produce gap files with distinct `fusion_mode` tags; the paper can state the result for each mode instead of defending padded addition.

---

### C4 — Gap score: keep static cosine; trajectory as a separate ablation only

**Reviewers:** R2 (future work), R4. **Paper:** §III-F Eq. (12), §VII.

**Current code (verified):** evaluated pipeline uses plain cosine (`04_fuse_and_rank.py`, Eq. 12 equivalent). The dashboard does something different — `dashboard/gap_engine.py:96–98`:

$$\mathrm{sim}_t,\ \Delta=\max(0,\ \mathrm{sim}_t-\mathrm{sim}_{t-1}), \qquad \mathrm{gs}=\mathrm{sim}_t\cdot\Delta$$

That Δ term was **never** in the evaluated runs. Do not port it silently and do not claim evaluated scores include it.

**New equation — trajectory ablation (only if run as its own setting):**

$$\mathrm{gap\_score_{traj}}(u,v,t)=\mathrm{sim}_t(u,v)\cdot\max\big(0,\ \mathrm{sim}_t(u,v)-\mathrm{sim}_{t-1}(u,v)\big)$$

where $\mathrm{sim}_t$ is the score-fusion similarity at year $t$ (C3) and $\mathrm{sim}_{t-1}$ is the same quantity at $t-1$ after Procrustes alignment. Report it as a separate row, never mixed into the main α sweep.

**Change — how we do it:** no edit to `04_fuse_and_rank.py`'s main path. If the trajectory row is run, implement it as a post-processing step over the per-year score matrices, or reuse `gap_engine.py:rank_gaps` with an explicit `trajectory=True` flag and a note that it is a dashboard path, not the paper's Eq. (12).

---

### C5 — Strict validation + the missing baselines + statistics (BLOCKING)

**Reviewers:** R1, R3, R5, R6. **Paper:** §III-H Eq. (18), §V-C, §VI.

**Current code (verified):** `component5/05_evaluate.py:137–200` — `_build_paper_index` (post-cutoff papers → tokens ≥4 chars) and `check_materialization` (`u_surf & p_tokens and v_surf & p_tokens`). Duplicated at `component6/04_evaluate.py:117` and in Component 3. `05_evaluate.py:86 RANDOM_SEEDS=[42,123,456]` (3 seeds); `:379` random baseline drawn from the α=0.5 gaps; `component6/04_evaluate.py:285–287` random baseline drawn from the *velocity* pool instead. Co-occurrence exists only in `component3/component3_retrospective_validation.py:298–359`, at 3 cutoffs, not 6.

**Old equation (paper Eq. 18, lenient):**

$$\exists\, p\ \text{post-cutoff}:\ W(u)\cap P_p\ne\emptyset \ \land\ W(v)\cap P_p\ne\emptyset$$

where $W(u)$ is the set of ≥4-letter tokens from all surface forms of $u$ and $P_p$ the same for paper $p$.

**New equations — report both, strict is primary:**

$$\mathrm{Hit_{lenient}}(u,v)=\text{Eq. (18) as above} \quad \text{(secondary metric, kept for comparability)}$$

$$\mathrm{Hit_{strict}}(u,v)=1 \iff \exists\, p\ \text{post-cutoff}:\ u\in E(p)\ \land\ v\in E(p)$$

$$\mathrm{Hit_{strict,rel}}(u,v)=1 \iff \exists\, p\ \text{post-cutoff}:\ (u,v,r)\in R(p),\ r\ne\texttt{no\_relation}$$

where $E(p)$ is the set of canonical entity IDs *extracted from* paper $p$ and $R(p)$ its typed relations. Before coding, verify the field names in `*_extracted.json` / `*_relations.json` (`canonical_id`, `paper_id`, `source`/`target`) — do not assume they match across the C2 trees.

**New baselines (all in one new file `component5/baselines.py`, all at all 6 cutoffs, same no-edge + near-duplicate filters as the main pipeline):**

| Ranker | Score | Why it matters |
|---|---|---|
| Token-overlap (lexical) | $\displaystyle J(u,v)=\frac{\|T(u)\cap T(v)\|}{\|T(u)\cup T(v)\|}$, $T$ = surface-form tokens ≥4 chars | The control a lexical metric demands. If this scores as high as SPECTER, the semantic advantage is a name-similarity artefact (R6-2). |
| Co-occurrence | $\displaystyle \mathrm{score_{cooc}}(u,v)=\big\|\{p:\ \mathrm{year}(p)\le c,\ u\in E(p)\land v\in E(p)\}\big\|$, prune entities with <3 papers | Lifted from Component 3; run at all 6 cutoffs, not 3. |
| Embedding-only | α=0 by name (already exists as a sweep row) | Expose it as a named ranker instead of hiding it in the ablation. |
| Temporal link-prediction | $\displaystyle \mathrm{score_{TLP}}(u,v,t)=\frac{\|N_t(u)\cap N_t(v)\|}{\|N_t(u)\cup N_t(v)\|}$, $N_t$ = neighbours in $G(t)$ | Cheap structural baseline; the empirical bridge for R6-6 instead of a full TKGEM. |

**Statistics — new shared module `evaluation/validation_common.py`:**

Wilson 95% CI for a hit rate $\hat p = \mathrm{hits}/n$, $n=75$, $z=1.96$:

$$\mathrm{CI}=\frac{\hat p+\frac{z^2}{2n}\ \pm\ z\sqrt{\frac{\hat p(1-\hat p)}{n}+\frac{z^2}{4n^2}}}{1+\frac{z^2}{n}}$$

McNemar (paired, same 75 pairs, ranker A vs B; $b$ = A hit / B miss, $c$ = A miss / B hit):

$$\chi^2=\frac{(|b-c|-1)^2}{b+c}, \qquad df=1$$

**Change — how we do it:** create `evaluation/validation_common.py` (`lenient_hit`, `strict_hit`, `wilson_ci`, `bootstrap_ci`, `mcnemar`, `annotated_examples`); refactor the three duplicated hit checks to import it; create `component5/baselines.py` and a single orchestrator `component5/eval_all.py` that, for each (domain, cutoff, setting), takes top-75 from **that setting's own** pool, uses ≥10 seeds, and writes `statistics.json` + `statistics.md`. Parameterise the pool in `evaluate_random_baseline` in both evaluators.

**Acceptance:** a pair that shares tokens with a later abstract but is never extracted from it scores lenient=1, strict=0 (unit test in `evaluation/test_validation_common.py`); no comparator cell comes from another setting's pool; every hit rate carries n=75 and a 95% CI.

---

### C6 — Extraction evidence: relation F1 for all backbones (no retraining)

**Reviewers:** R1 (Table 2). **Paper:** §III-B, §V-A, Table 2.

**Current state (verified in the Nov 22 plan):** relation F1 exists only for SciBERT (0.689, n=3248 pairs). Entity F1s: SciBERT 0.597, RoBERTa 0.564, PubMedBERT 0.608. Checkpoints for all three backbones exist, and `com2_using_3models/scripts/eval_scierc_relation_f1.py` supports `--model`.

**Change — how we do it (commands only, no code edit):**

```
/opt/anaconda3/bin/python3 com2_using_3models/scripts/eval_scierc_relation_f1.py --model roberta
/opt/anaconda3/bin/python3 com2_using_3models/scripts/eval_scierc_relation_f1.py --model pubmedbert
```

Record all three relation F1 / P / R values in `component2_entity_relation_extraction/reports/RELATION_F1_COMPARISON.md` and add the column to paper Table 2. This either justifies the SciBERT choice on accuracy as well as typed-share, or forces an honest correction of it — either outcome answers R1.

---

### C7 — Manual annotation + canonicalisation sensitivity (high value)

**Reviewers:** R3, R4, R6. **Paper:** §V-A/C/E.

**Current state:** no `annotation/` directory exists; `validate_extraction.py` reports aggregate counts only. Noise is therefore unmeasured: the paper itself lists noisy top pairs (`contrastive learning framework` vs `exemplar-wise contrastive learning`; `pla` / `other`; `ER)` / `LCG)`).

**Change — how we do it:**
1. New `annotation/schema.md` — what counts as a correct entity, a correct canonical merge, a meaningful relation; two-annotator protocol, Cohen's κ: $\kappa=(p_o-p_e)/(1-p_e)$.
2. New `annotation/sample_pairs.py` — stratified sample per domain: 200 entity mentions + 100 relation pairs + the top-75 gaps.
3. New `annotation/summarize.py` — canonicalisation pairwise P/R, relation P/R, κ, and **% of top-75 gaps containing ≥1 erroneous entity**. That last number is the one R6-5 actually asks for.
4. Threshold sensitivity: re-run `cluster_domain` with `FUZZY_THRESHOLD` ∈ {75, 85, 95} (currently 85.0) and report the effect on top-gap quality. Apply to **both** C2 trees (`component2_entity_relation_extraction/` and `com2_using_3models/` — they drift if edited separately).
5. The same annotation output feeds the good-vs-noisy examples table R5-3 asks for (Section V-C): ~8–10 pairs per domain with strict-hit status, human judgement, and reason. Generator: `evaluation/validation_common.py::annotated_examples`.

**Acceptance:** annotated files exist for both domains; κ is reported; the examples table is generated from annotation output, not hand-picked.

---

### C8 — Semantic channel: context enrichment (Phase 2 — do NOT block on this)

**Reviewers:** R2, R3, R6. **Paper:** §III-E Eq. (9), §VII future work.

**Current code (verified):** `component5/03_semantic_embeddings.py:331–341` — input text is `surface_form [type]`; output 768-d SPECTER v1. No paper text, no citation context. SPECTER2 and MiniLM are mentioned in the paper as future work / fallback; MiniLM (384-d) exists in the script as a fallback.

**Current equation (paper Eq. 9):**

$$\mathbf{e}_u=\mathrm{SPECTER}\big(\mathrm{surf}(u)\ [\mathrm{type}(u)]\big)\in\mathbb{R}^{768}$$

**New equation (ablation only, cutoff-local):**

$$\mathbf{e}^{\mathrm{ctx}}_u=\frac{1}{|P^c_u|}\sum_{p\in P^c_u}\mathrm{SPECTER2}\big(\mathrm{title}_p\oplus\mathrm{abstract}_p\big), \qquad P^c_u=\{p:\ \mathrm{year}(p)\le c,\ u\in E(p)\}$$

capped at 5 papers per entity (highest quality score first), then $\mathbf{e}^{\mathrm{new}}_u$ is the L2-normalised mean of the name vector and the context vector. This is the single most expensive change in this file — SPECTER2 encoding over paper text, not names — so run it as one extra α=0 row after C1–C5 are done, and report it as an ablation. If it cannot be run in this cycle, the honest paper text is: "semantic channel is name-only; context enrichment is future work" — which is already in §VII, but now backed by the token-overlap control (C5) that quantifies exactly how much of the semantic advantage is name similarity.

---

### C9 — Headline α and the α=0.5 question (cheap, high value)

**Reviewers:** R5. **Paper:** §V-C, §VI.

**Current code (verified):** `component5/05_evaluate.py:82,374` and `component6/04_evaluate.py:252,269` use α=0.5 as the headline/baseline pool. `dashboard/config.py:28` has `ALPHA_CHOICES=[0.3,0.5,0.7]` while `:54` has `REAL_ALPHAS=[0,0.25,0.5,0.75,1]` — two different alpha sets in the same file.

**Change — how we do it:** change the headline/default pool to α=0 in both evaluators; keep α=0.5 in the sweep as the fusion control. Align the dashboard alpha sets, or label the UI set demo-only. Paper text: α=0.5 was a neutral starting point, not a tuned optimum — and the sweep shows it is not the best setting.

---

### C10 — Reproducibility, zero-vectors, and sampling sensitivity

**Reviewers:** R3, R6. **Paper:** §III–IV.

1. **Zero vectors:** `component5/04_fuse_and_rank.py:220 l2_normalize` sets a zero norm to 1.0, so a zero vector stays a zero vector and its FAISS inner product is 0. Document this and **exclude zero-vector entities from candidate generation** (they can never rank, but they currently occupy neighbour slots).
2. **Sampling sensitivity:** `data_collection/scripts/06_preprocess_and_sample.py:41 RANDOM_SEED=42` is a module constant. Convert it to a `--seed` CLI argument (default 42) and run K alternative samples for a sensitivity table. Note honestly: a true sensitivity test requires regenerating downstream extraction/graphs for each seed — if that is too costly, report the limitation explicitly instead of pretending.
3. **Release:** new `run_all.sh` (one command, `/opt/anaconda3/bin/python3`, in WP order), `.gitignore` for checkpoints/large outputs, and `REPRODUCIBILITY.md` containing: the SciERC 7→4 relation mapping table (derive it by reading `component2_entity_relation_extraction/scripts/extract_relations_scibert.py` — do not guess it), the full hyperparameter table (τ=0.85, lev≥0.75, tsr≥0.90, FAISS top-20, GAP_TOP_N=500, TOP_K_EVAL=75, 12-entity cap, negative sampling 2×/min 6, 8 epochs, LR 3e-5/2e-5, batch 16, 256 tokens, seed 42), corpus statistics by source/year/topic, and a Data/Code Availability paragraph.
4. **Snapshot first:** branch `revision-2026-11`; never overwrite `component5/output/`, `component6/output/` in place — every change writes to `component5/output_v2/` / `component6/output_v2/` so submitted numbers and corrected numbers coexist and can be diffed.

---

### C11 — Increase the corpus size (user request, 25 Nov 2026)

**Reviewers:** R3 ("limited and highly sampled datasets", 1,400 + 840 papers), R6 ("small sampled corpus"). **Paper:** §III-A, §V-E.

**Current size (verified from `data_collection/SAMPLING_REPORT.md` and `06_preprocess_and_sample.py:41–50`):**

| Domain | Now | Per year | Available pool after hard filters + dedup | Now uses |
|---|---|---|---|---|
| NLP (2018–2024) | 1,400 | 200/yr | 25,832 total — 2,134 / 2,743 / 3,113 / 3,365 / 4,323 / 4,072 / 6,082 per year | 5.4% of pool |
| COVID (2019–2024) | 840 | 140/yr | 2,969 total — 238 / 508 / 597 / 690 / 268 / 668 per year | 28.3% of pool |
| **Total** | **2,240** | — | **28,801** | **7.8% of pool** |

**The sampler already supports this — no code edit needed to change the size.** `06_preprocess_and_sample.py:778–780` already has `--nlp-target`, `--covid-target` and `--seed` CLI arguments (defaults 200 / 140 / 42). The only code gap is COVID subtopics: `COVID_TARGET_PER_SUBTOPIC = 20` (`:50`) has no CLI argument, so raising `--covid-target` alone fills the extra slots by backfill (highest quality score, mostly misinformation) instead of by subtopic quota.

**How we do it:**
1. **Snapshot first.** `save_and_report` (`06_preprocess_and_sample.py:606–647`) overwrites `nlp_corpus_sampled.json`, `covid_corpus_sampled.json` and the per-year `*_sampled.json` files in place. Copy the current sampled files to `data_collection/data_v1/` before re-running.
2. **Re-sample from the existing pool, same seed (42), same quality scoring.** Because sampling is top-N by composite quality score within each year, the new sample is (up to dedup backfill) a **superset** of the old one — the original 2,240 papers stay in, the next-ranked papers are added. That keeps old and new results comparable.
3. **COVID subtopic quota:** add a `--covid-per-subtopic` CLI argument and set it to `ceil(target_per_year / 7)`. Note the hard limit: contact tracing has 0–2 papers/year and chatbots 0–3/year in the current pool (SAMPLING_REPORT §1), so those two quotas can never be filled — the backfill in `sample_covid_domain` (`:554–575`) will still top up from misinformation/health-informatics. Report the resulting subtopic table honestly; do not claim balance that does not exist.
4. **Re-run the whole downstream pipeline on the new corpus** — C2 extraction, C3, C4, C5, C6 — plus the C1 cutoff-local views. A bigger corpus with the old extraction/graphs is not a bigger result. Write everything to `output_v2/`, never overwrite the submitted outputs.
5. **Optionally raise `TOP_K_EVAL` from 75 to 150.** Corpus size alone does **not** narrow the hit-rate confidence interval — that width is set by n=75 evaluated pairs (Wilson 95% CI at p=0.64: 0.527–0.739, width 0.21). At n=150 the width is 0.15; at n=300 it is 0.11. If tighter CIs are the goal, evaluate more pairs, not just more papers.

**Recommended sizes (all from the existing pool, no new harvesting):**

| Option | NLP | COVID | Total | What it buys / costs |
|---|---|---|---|---|
| **A — recommended, ~2×** | 400/yr → 2,800 | 200/yr → 1,200 | **4,000** | +79% papers. NLP still only 11% of pool; COVID at 40% of pool. Post-cutoff check for NLP 2021 grows 600 → ~1,200 papers. Downstream re-run is ~1.6–1.8× the entity/relation volume. |
| **B — max balanced** | 600/yr → 4,200 | 238/yr → 1,428 | **5,628** | COVID is capped by its thinnest year (2019: 238 available). Beyond 238/yr COVID years become unbalanced. NLP still only 16% of pool. |
| **C — full pool (not recommended for this resubmission)** | 25,832 | 2,969 | **28,801** | 13× the corpus. Extraction + graphs become the bottleneck (SciBERT re-extraction over ~29k abstracts, ~2–3× entities); the hit-rate evaluation still only scores 75 pairs, so the paper gains little for the cost. |

**What a bigger corpus does and does not fix:**
- **Does fix:** R3/R6 "small sampled corpus" complaint; denser graphs (average total degree ~4.0 now — a denser graph is exactly what the weak Node2Vec structural channel needs, §VI); more entities with a velocity value; larger post-cutoff holdout (600 → ~1,200 papers for NLP 2021).
- **Does not fix:** source diversity. The final NLP sample is 100% ACL Anthology today because ACL main-conference papers score 35 vs arXiv 10, so top-200 (and top-400) by quality are all ACL — arXiv files exist on disk but score too low to enter. Likewise COVID stays OpenAlex + Semantic Scholar. Size alone does not change that; only a quota/weight change or fresh harvesting would, and that is a separate decision.
- **Does not fix by itself:** CI width (see step 5 above) or the lenient-hit problem (C5).

**Acceptance:** new `SAMPLING_REPORT.md` shows the new per-year counts and subtopic table; new sample is a superset of the old one (report overlap %); all downstream tables in §5 are regenerated from the new corpus.

---

## 3. Execution order

```
WP-0  snapshot + branch (C10.4)
  ├─ C11 corpus size — decide size first, it feeds everything below
  ├─ C1  cutoff-local views            ── decision gate ──┐
  ├─ C5  shared strict validation + stats (independent, start now)
  ├─ C6  relation F1 (run only, ~minutes)
  ├─ C7  annotation (needs 2 people; start sampling now)
  │       ↓                                              ↓
  │    C2  rolling velocity ─────────────────────────────┤
  │       ↓                                              ↓
  │    C3  score fusion, α=0 headline (C9) ──────────────┤
  │       ↓                                              ↓
  │    C5  baselines + CIs on the corrected pools ◄──────┘
  │       ↓
  ├─ C8  SPECTER2 context ablation (Phase 2, optional)
  └─ C10 reproducibility docs
        ↓
      Paper + point-by-point response letter (last — every number must trace to output_v2/)
```

**Why this order:** C1 changes the canonical ID space, so it must precede C2/C3/C5 if approved. C5's shared validation is independent and can start immediately. C6 needs no retraining. The paper is last because every number changes.

---

## 4. Paper-only items (no code can fix these)

These go in the manuscript / response letter only — do not spend code time on them first:

- **Title + claims:** retitle toward candidate-gap *ranking* ("Ranking Candidate Research Gaps…") unless the strict-hit evidence in C5 earns a stronger claim back; separate "temporal graph construction" from "demonstrated temporal prediction" and "future lexical co-occurrence" from "scientifically important gap" throughout (§I, §III-E/H, §VII). R1, R3.
- **Gap definition:** define research gap + its types (knowledge void / conflicting information / methodological limitation, after Patil et al.) in §I, and state the targeted type: relational knowledge voids between unconnected concepts. R2.
- **Recent literature:** add verified recent TKGR / GNN-LLM works only after checking each bibliographic record — several reviewer-suggested references have doubtful metadata; a fabricated citation is worse than an uncited gap. R2, R4.
- **References [4], [31], [36] and the placeholder DOI `10.1109/ACCESS.2017.DOI`:** fix the incomplete/malformed entries; remove template metadata. Note: [36] already reads "Levenshtein" correctly in the submitted PDF — verify, do not "correct" what is already correct. R1, R2, R3.
- **Unused references [24]–[26], [34], [35]:** give each a one-sentence role in §II rather than deleting them (satisfies both R2's removal suggestion and R3's expansion request). R2.
- **Practical implications (§VII):** when semantic-only ranking is preferable, and how a researcher would actually use the ranked list. R5.
- **Third domain + full TKGEM:** deferred, with written justification (see §1). R4, R6.

---

## 5. What to report in the resubmission (the new tables)

1. **Main results table:** hit rate (lenient *and* strict, strict-rel where available) × 6 cutoffs × settings {semantic-only α=0, score-fusion α=0.5, padded α=0.5 (legacy), token-overlap, co-occurrence, temporal-LP, random (own pool)} — every cell with n=75 and a Wilson 95% CI.
2. **Leakage before/after:** legacy velocity (2022–2024 window) vs corrected rolling velocity, same cutoffs, same metric.
3. **Fusion table:** padded vs score vs concat_proj × 5 α values.
4. **Extraction table:** Table 2 with relation F1 for all three backbones + annotation summary (canonicalisation P/R, relation P/R, κ, % top-75 gaps with ≥1 erroneous entity).
5. **Examples table:** good vs noisy top pairs (C7), with strict-hit status.

---

## Appendix — notation used above

- $G_D(t)$: cumulative directed graph for domain $D$ up to year $t$ (paper Eq. 4). $V_D(t)$, $E_D(t)$: its nodes/edges.
- $\mathbf{s}_u(t)\in\mathbb{R}^{128}$: Node2Vec vector; $\mathbf{e}_u\in\mathbb{R}^{768}$: SPECTER vector; hats denote L2-normalised versions.
- $\alpha\in[0,1]$: weight on the **structural** channel throughout (α=0 semantic-only, α=1 structural-only).
- $c$ / $t_{\mathrm{cutoff}}$: cutoff year. NLP cutoffs {2021, 2022, 2023}; COVID cutoffs {2020, 2021, 2022}. Top-75 evaluated per setting per cutoff.
- $E(p)$, $R(p)$: entities / typed relations extracted from paper $p$.
