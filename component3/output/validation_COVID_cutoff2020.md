# Component 3 — Retrospective Validation: COVID-19 (CS-adjacent)

**Cutoff year:** 2020  
**Post-cutoff window:** 2021–2024  
**Data source:** `cutoff_local_views` (leakage-free)  
**Scoring:** `cooccurrence`  

## Dataset

| Metric | Value |
|---|---:|
| Entities considered (cutoff train) | 3,257 |
| Relations considered (cutoff train) | 3,730 |
| Papers total | 1,200 |
| Papers pre-cutoff (≤2020) | 400 |
| Papers post-cutoff (>2020) | 800 |
| Test entities mapped to train IDs | 37.05% |

## Results (n = 75, Wilson 95% CI)

| Hit definition | Hits / n | Hit rate [95% CI] |
|---|---:|---|
| **Strict (primary)** | 67/75 | **89.33% [80.34%, 94.50%]** |
| Strict-rel (typed relation) | 23/75 | 30.67% [21.39%, 41.83%] |
| Lenient (Eq. 18 tokens) | 23/75 | 30.67% [21.39%, 41.83%] |

Wall-clock: 0.2 s  
Note: title only (cutoff views omit abstracts).

## Top strict hits (reappeared post-cutoff)

1. **mis** ⟷ **misinformation** (`canon_Material_00031` / `canon_Task_00389`) · score=13.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=13

2. **corona** ⟷ **COV** (`canon_Material_00010` / `canon_Task_00072`) · score=11.0000
   - strict=True · strict_rel=True · lenient=False · pre-cutoff co-occurrences=11

3. **COV** ⟷ **misinformation** (`canon_Task_00072` / `canon_Task_00389`) · score=10.0000
   - strict=True · strict_rel=True · lenient=False · pre-cutoff co-occurrences=10

4. **corona** ⟷ **SAR** (`canon_Material_00010` / `canon_Method_00097`) · score=8.0000
   - strict=True · strict_rel=True · lenient=False · pre-cutoff co-occurrences=8

5. **social media** ⟷ **social** (`canon_Method_00053` / `canon_Task_00510`) · score=8.0000
   - strict=True · strict_rel=True · lenient=True · pre-cutoff co-occurrences=8

6. **mis** ⟷ **COVID** (`canon_Material_00031` / `canon_Method_00015`) · score=6.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=6

7. **mis** ⟷ **COVID-19 misinformation** (`canon_Material_00031` / `canon_Other_00010`) · score=6.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=6

8. **MER** ⟷ **corona** (`canon_Material_00007` / `canon_Material_00010`) · score=5.0000
   - strict=True · strict_rel=True · lenient=False · pre-cutoff co-occurrences=5

9. **corona** ⟷ **severe** (`canon_Material_00010` / `canon_Material_00019`) · score=5.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=5

10. **COVID-** ⟷ **COV** (`canon_Method_00048` / `canon_Task_00072`) · score=5.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=5

## Top strict misses

1. **non** ⟷ **COVID-** (`canon_Method_00024` / `canon_Method_00048`) · score=4.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=4

2. **coronavirus** ⟷ **COVID-** (`canon_Material_00067` / `canon_Method_00048`) · score=4.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=4

3. **Artificial Intelligence** ⟷ **non** (`canon_Method_00003` / `canon_Method_00024`) · score=3.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=3

4. **SAR** ⟷ **vaccine** (`canon_Method_00097` / `canon_Task_00010`) · score=3.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=3

5. **corona** ⟷ **infodemic** (`canon_Material_00010` / `canon_Method_00134`) · score=3.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=3

6. **Descriptive statistics** ⟷ **Facebook** (`canon_Method_00129` / `canon_Method_00135`) · score=3.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=3

7. **Facebook** ⟷ **COVID-19 misinformation** (`canon_Method_00135` / `canon_Other_00010`) · score=3.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=3

8. **basic reproductive number** ⟷ **COV** (`canon_Other_00206` / `canon_Task_00072`) · score=3.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=3
