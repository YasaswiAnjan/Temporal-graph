# Component 3 — Retrospective Validation: NLP (ACL/arXiv)

**Cutoff year:** 2021  
**Post-cutoff window:** 2022–2024  
**Data source:** `cutoff_local_views` (leakage-free)  
**Scoring:** `cooccurrence`  

## Dataset

| Metric | Value |
|---|---:|
| Entities considered (cutoff train) | 14,254 |
| Relations considered (cutoff train) | 26,893 |
| Papers total | 2,800 |
| Papers pre-cutoff (≤2021) | 1,600 |
| Papers post-cutoff (>2021) | 1,200 |
| Test entities mapped to train IDs | 39.79% |

## Results (n = 75, Wilson 95% CI)

| Hit definition | Hits / n | Hit rate [95% CI] |
|---|---:|---|
| **Strict (primary)** | 70/75 | **93.33% [85.32%, 97.12%]** |
| Strict-rel (typed relation) | 19/75 | 25.33% [16.86%, 36.21%] |
| Lenient (Eq. 18 tokens) | 48/75 | 64.00% [52.70%, 73.94%] |

Wall-clock: 0.74 s  
Note: title only (cutoff views omit abstracts).

## Top strict hits (reappeared post-cutoff)

1. **models** ⟷ **language models** (`canon_Other_00002` / `canon_Task_00026`) · score=23.0000
   - strict=True · strict_rel=True · lenient=True · pre-cutoff co-occurrences=23

2. **models** ⟷ **they** (`canon_Other_00002` / `canon_Other_00015`) · score=22.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=22

3. **model** ⟷ **question answering** (`canon_Metric_00022` / `canon_Task_00005`) · score=21.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=21

4. **neural models** ⟷ **models** (`canon_Method_00004` / `canon_Other_00002`) · score=20.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=20

5. **sequence-to-sequence model** ⟷ **model** (`canon_Method_00031` / `canon_Metric_00022`) · score=20.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=20

6. **model** ⟷ **Neural Machine Translation** (`canon_Metric_00022` / `canon_Task_00001`) · score=20.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=20

7. **task** ⟷ **tasks** (`canon_Metric_00150` / `canon_Other_00010`) · score=19.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=19

8. **it** ⟷ **framework** (`canon_Other_00005` / `canon_Other_00012`) · score=19.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=19

9. **BERT** ⟷ **models** (`canon_Material_00786` / `canon_Other_00002`) · score=19.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=19

10. **system** ⟷ **it** (`canon_Metric_00474` / `canon_Other_00005`) · score=17.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=17

## Top strict misses

1. **neural models** ⟷ **approach** (`canon_Method_00004` / `canon_Other_00004`) · score=13.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=13

2. **attention mechanism** ⟷ **attention** (`canon_Method_00009` / `canon_Other_00030`) · score=10.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=10

3. **English** ⟷ **method** (`canon_Material_00001` / `canon_Other_00003`) · score=9.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=9

4. **neural models** ⟷ **neural networks** (`canon_Method_00004` / `canon_Method_00005`) · score=8.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=8

5. **neural networks** ⟷ **approaches** (`canon_Method_00005` / `canon_Other_00009`) · score=8.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=8
