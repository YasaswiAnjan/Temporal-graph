# Component 3 — Retrospective Validation: NLP (ACL/arXiv)

**Cutoff year:** 2023  
**Post-cutoff window:** 2024–2024  
**Data source:** `cutoff_local_views` (leakage-free)  
**Scoring:** `cooccurrence`  

## Dataset

| Metric | Value |
|---|---:|
| Entities considered (cutoff train) | 20,864 |
| Relations considered (cutoff train) | 41,508 |
| Papers total | 2,800 |
| Papers pre-cutoff (≤2023) | 2,400 |
| Papers post-cutoff (>2023) | 400 |
| Test entities mapped to train IDs | 45.48% |

## Results (n = 75, Wilson 95% CI)

| Hit definition | Hits / n | Hit rate [95% CI] |
|---|---:|---|
| **Strict (primary)** | 49/75 | **65.33% [54.05%, 75.12%]** |
| Strict-rel (typed relation) | 4/75 | 5.33% [2.09%, 12.93%] |
| Lenient (Eq. 18 tokens) | 43/75 | 57.33% [46.05%, 67.90%] |

Wall-clock: 0.81 s  
Note: title only (cutoff views omit abstracts).

## Top strict hits (reappeared post-cutoff)

1. **models** ⟷ **they** (`canon_Other_00002` / `canon_Other_00015`) · score=35.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=35

2. **it** ⟷ **framework** (`canon_Other_00005` / `canon_Other_00011`) · score=32.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=32

3. **task** ⟷ **tasks** (`canon_Metric_00106` / `canon_Other_00009`) · score=28.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=28

4. **methods** ⟷ **approaches** (`canon_Other_00006` / `canon_Other_00010`) · score=28.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=28

5. **methods** ⟷ **framework** (`canon_Other_00006` / `canon_Other_00011`) · score=26.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=26

6. **method** ⟷ **framework** (`canon_Other_00003` / `canon_Other_00011`) · score=24.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=24

7. **neural models** ⟷ **models** (`canon_Method_00006` / `canon_Other_00002`) · score=23.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=23

8. **datasets** ⟷ **dataset** (`canon_Material_00357` / `canon_Metric_00364`) · score=22.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=22

9. **method** ⟷ **they** (`canon_Other_00003` / `canon_Other_00015`) · score=21.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=21

10. **approach** ⟷ **they** (`canon_Other_00004` / `canon_Other_00015`) · score=21.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=21

## Top strict misses

1. **Neural Machine Translation** ⟷ **model** (`canon_Material_02866` / `canon_Metric_00026`) · score=21.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=21

2. **sequence-to-sequence model** ⟷ **model** (`canon_Method_00055` / `canon_Metric_00026`) · score=21.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=21

3. **pre-trained language models** ⟷ **it** (`canon_Method_00004` / `canon_Other_00005`) · score=21.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=21

4. **task** ⟷ **systems** (`canon_Metric_00106` / `canon_Other_00016`) · score=16.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=16

5. **NLP tasks** ⟷ **natural language processing** (`canon_Material_02149` / `canon_Task_00006`) · score=15.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=15

6. **methods** ⟷ **named entity recognition** (`canon_Other_00006` / `canon_Task_00009`) · score=14.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=14

7. **Transformer-based models** ⟷ **model** (`canon_Method_00039` / `canon_Metric_00026`) · score=14.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=14

8. **model** ⟷ **question answering task** (`canon_Metric_00026` / `canon_Task_00005`) · score=14.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=14

9. **Neural Machine Translation** ⟷ **models** (`canon_Material_02866` / `canon_Other_00002`) · score=13.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=13

10. **neural models** ⟷ **approach** (`canon_Method_00006` / `canon_Other_00004`) · score=13.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=13
