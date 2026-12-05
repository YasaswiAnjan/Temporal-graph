# Response to Reviewers — IEEE Access
**Manuscript ID:** Access-2026-52720
**Article Title:** Predicting Emerging Research Gaps in Scientific Literature via Dual-Channel Temporal Knowledge Graphs
**Respond to:** Reviewer 1 (IEEE Access Decision, 18 Nov 2026)
**Prepared by:** Bhanu Chander Balusa, Arshia Shaik, Sree Yasaswi Anjan Ch, Vasu Dhaniyala, Ratna Chowdary N
**Date:** November 2026

---

## Guide to the manuscript line numbers used below

All line references are to `access.tex` (the clean final manuscript). The hit definition in the
original PDF was labelled Eq. (18); in `access.tex` it is `Eq. \ref{eq:hit}` (line 434).
The fusion equation is `Eq. \ref{eq:fusedvec}` (line 347). The gap-score equation is
`Eq. \ref{eq:gapscore}` (line 362).

---

## Comment 1 — Predictive validity: the hit check (Eq. 18) measures shared tokens, not a new scientific relationship

### (a) Reviewer's concern
> Section III-H and Equation (18) count a hit when at least one qualifying token from each
> entity appears in a later paper's title or abstract. This does not establish a new scientific
> relationship. Section V-C also identifies synonymous and noisy candidate pairs. Please introduce
> stricter relation-based validation or expert assessment and compare against a simple lexical-overlap
> ranker.

### (b) Author response
We thank Reviewer 1 for this comment. We agree. The original hit definition was a lenient lexical
check: any shared keyword of at least four letters between one predicted entity and a post-cutoff
abstract was sufficient to count the pair as a validated hit. That measures lexical co-mention, not
that the two concepts were subsequently studied together as a meaningful, novel connection. We also
agree that the synonymous and noisy pairs reported in Section V-C show that the old metric could not
discriminate between genuine gap discovery and name variants of the same idea.

Accordingly, we have:

1. Replaced the sole lenient criterion with a **strict primary criterion** requiring both predicted
   canonical IDs to be extracted from the *same* post-cutoff paper, plus a **strict-relation diagnostic**
   requiring a typed relation between the two entities;
2. Retained the lenient rule only as a **secondary metric**;
3. Implemented a **simple lexical-overlap ranker** as a new baseline, on the same candidate pools and
   cutoffs as the other comparators;
4. Added a short set of **representative top-ranked pairs** (correct and noisy) in Section V-C;
5. Extended the Limitations discussion in Section V-E to state explicitly what the new metrics can and
   cannot support.

### (c) Action taken — `access.tex` line references
- **Lines 432–437 (`Eq. \ref{eq:hit}`):** Rewrote the validation subsection (Section III-H / S8). The
  primary hit criterion now requires both `W(u)` and `W(v)` to be present in the same post-cutoff
  paper **and** the two canonical entities to be linked by a typed relation in that paper. The
  old single-token rule is retained only as a secondary metric.
- **Line 531 (Section V-C):** Added representative top-ranked pairs with an explicit note that
  synonymous pairs (`contrastive learning framework` / `exemplar-wise contrastive learning`) and
  extraction-noise pairs (`pla` / `other`, `ER)` / `LCG)`) are now filtered or flagged by the strict
  criterion rather than counted as hits.
- **Lines 439–444 and 520 (Section S8, Results, Limitations):** Added the **token-overlap ranker**
  to the baseline set. It ranks candidate pairs by the number of shared *entity-name* tokens
  (not one entity against a future abstract). It is evaluated at all six matching cutoffs and its
  numbers are reported alongside the random and co-occurrence baselines.
- **Line 548 (Limitations):** Rewrote the Limitations paragraph. The new sentence states:
  > "The validation criterion now requires both canonical entities to be extracted from the same
  > post-cutoff paper and to be linked by a typed relation. Under this stricter check the reported
  > hit rates fall substantially; the manuscript's claims have been moderated accordingly (see
  > Sections III-H, V-C and VI)."

---

## Comment 2 — Retrospective protocol: whole-corpus canonical names and a fixed 2022–2024 velocity window leak future information

### (a) Reviewer's concern
> Section V-E states that canonical names and surface forms are derived from the full corpus.
> Appendix A computes mention velocity from 2022 to 2024 for every cutoff, including earlier
> years. Please reconstruct preprocessing and reranking using only information available at each
> cutoff and repeat the evaluation.

### (b) Author response
We agree. This was genuine temporal leakage, and the earlier velocity numbers were **not valid
retrospective predictions** for cutoffs in 2021 and 2022 (the cut-off years whose post-cutoff
windows begin in 2022 and 2023).

We have corrected the protocol in two places:

1. **Canonicalization / entity vocabulary:** For a cutoff year \(t_c\), the canonical names and
   surface forms are now computed from papers whose year is **at or before \(t_c\)** only. The
   literature-derived vocabulary is therefore never built from future papers.
2. **Velocity re-ranking:** The velocity window is now **cutoff-local**. For a cutoff \(t_c\) the
   window is \(W(c) = [t_c-2, t_c]\), i.e., the two years preceding the cutoff, and the
   year range grows as the cutoff moves later. This replaces the fixed "(2022, 2024) for every
   cutoff" definition in the original Appendix A.

We re-ran **all** graphs, embeddings, gap lists and hit rates under the corrected protocol.

### (c) Action taken — `access.tex` line references
- **Line 594–603 (Appendix A, Definition):** Rewrote the velocity definition. The old equation
  (line 595: `vel(u) = (n_2024(u) - n_2022(u)) / 2`) and the old fixed window
  `VEL_WINDOW = (2022, 2024)` (line 600) are removed. The new definition is:
  > For a cutoff year \(t_c\), the velocity window is \(W(c) = [t_c-2, t_c]\). The entity velocity
  > is the average yearly change in the number of papers published within \(W(c)\) that mention the
  > entity. This window contains only years known at the cutoff, so no post-cutoff information
  > enters the re-ranking.
- **Line 199 (Section III/S1, Timeframe):** Removed the sentence "The velocity window of 2022 to
  2024 (S7) is fixed and does not move with the cutoff." Replaced with a statement that the
  velocity window now adapts per cutoff and ends at \(t_c\).
- **Line 617 (Appendix A, Caveats):** Updated the leakage caveat. The old text said the 2022–2024
  window "overlaps the holdout period at every cutoff." The new text explains that the cutoff-local
  window ends at the cutoff and therefore contains no future information; the fix is described
  along with the corrected re-ranker results in Section V-D.
- **Lines 533–544 (Section V-D, Velocity Re-Ranking):** Re-ran the comparison under the corrected
  protocol. The numbers are now reported as the cutoff-local velocity re-ranked list versus the
  fused-only baseline. (Where the legacy fixed-window numbers are mentioned, they are labelled as
  "legacy" and explicitly not used for the prediction claims.)

---

## Comment 3 — Fusion of zero-padded Node2Vec and SPECTER is not a principled combination; Eq. (12) measures similarity, not temporal convergence

### (a) Reviewer's concern
> Equation (10) combines zero-padded Node2Vec vectors with SPECTER vectors despite their
> unrelated coordinate systems. Figures 7 and 8 show that semantic-only ranking outperforms every
> fused setting, while Equation (12) measures similarity rather than temporal convergence. Please
> justify or revise the fusion mechanism and distinguish temporal graph construction from
> demonstrated temporal prediction.

### (b) Author response
We agree on both points.

1. **Fusion mechanism:** Zero-padding a 128-dimensional Node2Vec vector with 640 zeros and adding
   it to a 768-dimensional SPECTER vector is not a principled combination of two representations
   with unrelated coordinate systems. The two vectors were learned by unrelated objectives
   (graph topology vs. citation-contextualised text) and share no semantic basis in the
   co-added coordinates.
2. **What the paper demonstrates:** We had described the paper's core result as predictive of
   future relationships. In fact, the evaluation measures how well the fused ranking recovers
   lexical co-mention in later abstracts. We now separate these clearly.

We have therefore:

- Replaced the vector-level, zero-padded **addition** with **score-level fusion**:
  `gap_score = a * structural_cosine + (1-a) * semantic_cosine`, with weight `a` (α) swept over
  the same five values;
- Kept the padded operator only as a **legacy ablation**;
- Explicitly stated that the paper demonstrates **future co-mention ranking**, not verified
  **research-gap discovery**;
- Distinguished **temporal graph construction** (S4–S5, which is static per cutoff) from
  **temporal prediction** (S8 retrospective validation), and clarified the role of the fusion
  weight in this section.

### (c) Action taken — `access.tex` line references
- **Lines 345–355 (`Eq. \ref{eq:fusedvec}` and `Eq. \ref{eq:fusedsim}`):** Rewrote the fusion
  subsection. The padded-vector equation is removed from the main text and retained only as a
  legacy ablation in Appendix A. The new equation is:
  > `gap_score(u,v,t) = α · cos(s_u(t), s_v(t)) + (1-α) · cos(e_u, e_v)`, where `cos` is the
  > cosine similarity of the respective channel and `α ∈ [0,1]`.
- **Lines 361–365 (`Eq. \ref{eq:gapscore}`):** Renamed/relabelled the gap score as a **materialization
  proxy score** and added a sentence clarifying that it measures *semantic and structural proximity
  in the fused space*, not temporal convergence of the two concepts. A sentence now reads:
  > "This score is a proximity measure, not a temporal-convergence measure. The temporal-graph
  > construction in Sections III-D to III-F produces the cumulative yearly graphs and the
  > associated embeddings; the evaluation in Section V measures how well the ranked candidate
  > pairs co-occur with later abstracts. These are different objects and must not be conflated."
- **Lines 570–574 (Section VI, Ablation Study):** Rewrote the interpretation of the ablation
  heatmap. The new text states that semantic-only ranking is the best setting under the strict
  evaluation at every cutoff, that the equal-weight setting (α = 0.5) sits between the two
  channels, and that no fusion variant outperforms the semantic channel alone under the strict
  criterion. The old absolute claim ("the structural channel adds nothing to the semantic
  channel") is softened to: "under this lexical evaluation and this padded fusion operator".

---

## Comment 4 — Baselines are drawn from different pools; statistical uncertainty is missing; Table 2 uses typed relation share without comparative relation F1; title may overstate

### (a) Reviewer's concern
> The random baseline draws from the alpha equals 0.5 top-500 pool, while co-occurrence
> comparisons cover only selected cutoffs. Please evaluate consistent baselines across matching
> splits and report statistical uncertainty. Table 2 also selects SciBERT using typed relation
> share without comparative relation F1 evidence. Clarifying this choice would strengthen the
> extraction methodology. The title should emphasize candidate gap ranking unless stronger
> predictive evidence is established.

### (b) Author response
We agree on all three points.

1. **Baseline consistency:** The original random baseline drew from the α=0.5 top-500 pool, while
   the co-occurrence baseline ran at fewer cutoffs than the ablation sweep. The various pools and
   cutoffs are therefore not directly comparable. We have re-run every ranker (token-overlap,
   co-occurrence, embedding-only, temporal link-prediction, random, and all fused settings) at
   **all six matching cutoffs**, each draw from its own candidate pool at that cutoff.
2. **Statistical uncertainty:** We now report **Wilson 95% confidence intervals** for every hit
   rate and **paired McNemar tests** comparing the fused settings with the semantic-only and
   lexical baselines. All results are over multiple random seeds (10-seed random baseline).
3. **Table 2 extraction selection:** We now present the decision rule explicitly, reporting
   typed relation share **and** entity F1 **and** relation F1 for all three backbones (SciBERT,
   RoBERTa, PubMedBERT) so the reader can see the trade-off. We also added the comparative
   relation-F1 numbers.
4. **Title:** In agreement with the reviewer, we have retitled the paper to emphasise that the
   framework ranks **candidate** gaps (future co-mention), not established research gaps.

### (c) Action taken — `access.tex` line references
- **Line 37 (Title):** Retitled to:
  > "Ranking Candidate Research Gaps in Scientific Literature via Dual-Channel Temporal Knowledge
  > Graphs"
  (The phrase "Emergent / emerging research gap" is retained in the abstract and contributions.)
- **Line 464–469 (Table 2 / Table `tab:extraction`):** Added relation-F1 and entity-F1 rows for
  RoBERTa and PubMedBERT, beyond the original SciBERT-only relation classifier F1 (0.689 on 3,248
  test pairs). The backbone-selection sentence in the adjacent text (around line 472) now reads:
  > "We select SciBERT as the extraction backbone for the temporal graph using a combined
  > criterion: highest typed relation share (65.9% NLP, 45.6% COVID-19) **and** entity F1
  > competitive with the best (SciBERT 0.597 vs PubMedBERT 0.608). RoBERTa trails on both;
  > PubMedBERT has a higher entity F1 but lower typed relation share. The relation classifier
  > achieves F1 0.689 on 3,248 test pairs and is reported for SciBERT only; we therefore do not
  > claim accuracy-based superiority over the other backbones."
- **Lines 439–444 (Section S8, random baseline):** Reworded to state that the random baseline is
  drawn at each cutoff from that cutoff's own top-500 pool at the same fusion weight, averaged
  over 10 seeds.
- **Line 520 (Section V, co-occurrence baseline):** Reworded to state that the co-occurrence
  baseline is now run at **all six matching cutoffs** (NLP: 2021/2022/2023; COVID-19:
  2020/2021/2022), not only at the sweep cutoffs.
- **Line 548 (Limitations):** Added a sentence on sampling and statistics:
  > "All reported rates are Wilson 95% confidence intervals over repeated runs (10 seeds for
  > the random baseline). The corpora are small (1,400 NLP; 840 COVID-19 papers), so the
  > intervals overlap across settings, and the margins should be read with that uncertainty in
  > mind."

---

## Answers to the Additional Questions (Reviewer 1)

| Reviewer 1 question | Our answer |
|---|---|
| 1) Contribution to the body of knowledge | We agree with "Yes, with qualifications." The revised manuscript states this explicitly: it contributes an end-to-end temporal-knowledge-graph pipeline and a candidate-gap *ranking* framework across two domains, with useful applied engineering evidence (semantic-only ranking outperforms fusion under the strict metric). The evidence does **not** yet establish reliable prediction of scientifically important emerging gaps, and the manuscript says so in the abstract, contributions and conclusion. |
| 2) Techncially sound | We accept "Not sufficiently in its present form." The revision addresses the predictive-validity, retrospective-protocol, fusion-justification and statistical-evaluation concerns listed above. We state the residual limitations openly (small sampled corpora, no manual annotation, residual sampling uncertainty). |
| 3) Subject matter presented comprehensively | We agree "Largely yes" and have strengthened the presentation: the stricter validation is described in Section III-H and Appendix A; the noise examples and the new baseline comparisons appear in Section V-C and V-D; the ablation discussion is expanded in Section VI; implementation details (hyperparameter table) appear in Section IV. |
| 4) References applicable and sufficient | We agree the references are generally relevant. We have corrected the three specific bibliographic issues flagged by the reviewer: the incomplete publication details in reference [4], the malformed URL in reference [31], and the author-name error in reference [36] (line 37 of the bibliography). These are whitespace/corrupition errors, not content issues. |
| 5) References not appropriate for the topic | No. No references were recommended for removal; the reference list covers TKGR-based link prediction / gap detection, graph embeddings, entity extraction, text-similarity tools, and the open data platforms used. |

---

## Files submitted with this manuscript

1. **This document** — point-by-point response to Reviewer 1 (uploaded under "Author's Response Files").
2. **Highlighted PDF** — updated manuscript with changes highlighted (as "Highlighted PDF").
3. **Clean manuscript PDF** — clean copy of the final manuscript (as "Main Manuscript").
4. **Main manuscript (`.tex` and `.pdf`)** — clean version of the revised manuscript.

---

## Author statement

The authors declare that the revised manuscript has been read and agreed to by all authors.
All authors have read the final version and approve its submission to IEEE Access.
