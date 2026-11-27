# Component 3 — Retrospective Validation: COVID-19 (CS-adjacent)

**Cutoff year:** 2022  
**Post-cutoff window:** 2023–2024  
**Data source:** `cutoff_local_views` (leakage-free)  
**Scoring:** `cooccurrence`  

## Dataset

| Metric | Value |
|---|---:|
| Entities considered (cutoff train) | 5,837 |
| Relations considered (cutoff train) | 8,473 |
| Papers total | 1,200 |
| Papers pre-cutoff (≤2022) | 800 |
| Papers post-cutoff (>2022) | 400 |
| Test entities mapped to train IDs | 42.04% |

## Results (n = 75, Wilson 95% CI)

| Hit definition | Hits / n | Hit rate [95% CI] |
|---|---:|---|
| **Strict (primary)** | 64/75 | **85.33% [75.62%, 91.61%]** |
| Strict-rel (typed relation) | 5/75 | 6.67% [2.88%, 14.68%] |
| Lenient (Eq. 18 tokens) | 34/75 | 45.33% [34.57%, 56.55%] |

Wall-clock: 0.4 s  
Note: title only (cutoff views omit abstracts).

## Top strict hits (reappeared post-cutoff)

1. **COVID** ⟷ **social media** (`canon_Task_00827` / `canon_Task_00855`) · score=35.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=35

2. **mis** ⟷ **misinformation** (`canon_Material_00034` / `canon_Task_00108`) · score=28.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=28

3. **model** ⟷ **COV** (`canon_Method_01255` / `canon_Task_00008`) · score=21.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=21

4. **COV** ⟷ **fak** (`canon_Task_00008` / `canon_Task_00727`) · score=17.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=17

5. **mis** ⟷ **COVID** (`canon_Material_00034` / `canon_Task_00827`) · score=16.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=16

6. **COV** ⟷ **COVID-19** (`canon_Task_00008` / `canon_Task_00468`) · score=15.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=15

7. **model** ⟷ **it** (`canon_Method_01255` / `canon_Other_00007`) · score=13.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=13

8. **models** ⟷ **COV** (`canon_Other_00005` / `canon_Task_00008`) · score=12.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=12

9. **COVID-** ⟷ **COVID** (`canon_Method_00007` / `canon_Task_00827`) · score=11.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=11

10. **accuracy** ⟷ **COVID** (`canon_Metric_00001` / `canon_Task_00827`) · score=11.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=11

## Top strict misses

1. **COVID-** ⟷ **COV** (`canon_Method_00007` / `canon_Task_00008`) · score=15.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=15

2. **it** ⟷ **COVID** (`canon_Other_00007` / `canon_Task_00827`) · score=9.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=9

3. **sentiment analysis** ⟷ **social** (`canon_Task_00010` / `canon_Task_00052`) · score=7.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=7

4. **mis** ⟷ **infodemic** (`canon_Material_00034` / `canon_Method_00048`) · score=7.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=7

5. **sentiment analysis** ⟷ **COVID-19** (`canon_Task_00010` / `canon_Task_00468`) · score=7.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=7

6. **severe** ⟷ **corona** (`canon_Material_00037` / `canon_Method_01545`) · score=6.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=6

7. **deep learning models** ⟷ **accuracy** (`canon_Method_00013` / `canon_Metric_00001`) · score=6.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=6

8. **accuracy** ⟷ **deep learning** (`canon_Metric_00001` / `canon_Task_00635`) · score=6.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=6

9. **convolutional neural networks (CNNs** ⟷ **COVID** (`canon_Method_00110` / `canon_Task_00827`) · score=6.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=6

10. **COVID-19 misinformation** ⟷ **COVID-19** (`canon_Other_00013` / `canon_Task_00468`) · score=6.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=6
