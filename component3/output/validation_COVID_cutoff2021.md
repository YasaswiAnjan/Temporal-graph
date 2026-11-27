# Component 3 — Retrospective Validation: COVID-19 (CS-adjacent)

**Cutoff year:** 2021  
**Post-cutoff window:** 2022–2024  
**Data source:** `cutoff_local_views` (leakage-free)  
**Scoring:** `cooccurrence`  

## Dataset

| Metric | Value |
|---|---:|
| Entities considered (cutoff train) | 4,515 |
| Relations considered (cutoff train) | 5,729 |
| Papers total | 1,200 |
| Papers pre-cutoff (≤2021) | 600 |
| Papers post-cutoff (>2021) | 600 |
| Test entities mapped to train IDs | 40.60% |

## Results (n = 75, Wilson 95% CI)

| Hit definition | Hits / n | Hit rate [95% CI] |
|---|---:|---|
| **Strict (primary)** | 67/75 | **89.33% [80.34%, 94.50%]** |
| Strict-rel (typed relation) | 16/75 | 21.33% [13.58%, 31.88%] |
| Lenient (Eq. 18 tokens) | 27/75 | 36.00% [26.06%, 47.30%] |

Wall-clock: 0.2 s  
Note: title only (cutoff views omit abstracts).

## Top strict hits (reappeared post-cutoff)

1. **mis** ⟷ **misinformation** (`canon_Material_00046` / `canon_Task_00427`) · score=21.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=21

2. **COVID** ⟷ **social media** (`canon_Method_00009` / `canon_Method_00085`) · score=14.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=14

3. **social media** ⟷ **social** (`canon_Method_00085` / `canon_Task_00114`) · score=13.0000
   - strict=True · strict_rel=True · lenient=True · pre-cutoff co-occurrences=13

4. **mis** ⟷ **COVID** (`canon_Material_00046` / `canon_Method_00009`) · score=12.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=12

5. **COVID-** ⟷ **COV** (`canon_Method_00007` / `canon_Task_00017`) · score=10.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=10

6. **infodemic** ⟷ **social media** (`canon_Method_00033` / `canon_Method_00085`) · score=10.0000
   - strict=True · strict_rel=True · lenient=True · pre-cutoff co-occurrences=10

7. **fak** ⟷ **COV** (`canon_Method_01391` / `canon_Task_00017`) · score=10.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=10

8. **model** ⟷ **COV** (`canon_Method_01179` / `canon_Task_00017`) · score=9.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=9

9. **model** ⟷ **it** (`canon_Method_01179` / `canon_Other_00006`) · score=8.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=8

10. **social media** ⟷ **COVID-19** (`canon_Method_00085` / `canon_Task_00443`) · score=8.0000
   - strict=True · strict_rel=True · lenient=True · pre-cutoff co-occurrences=8

## Top strict misses

1. **severe** ⟷ **corona** (`canon_Material_00025` / `canon_Method_01482`) · score=6.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=6

2. **mis** ⟷ **corona** (`canon_Material_00046` / `canon_Method_01482`) · score=5.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=5

3. **dis** ⟷ **disinformation** (`canon_Material_00092` / `canon_Method_00203`) · score=5.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=5

4. **coronavirus disease** ⟷ **COV** (`canon_Material_00101` / `canon_Task_00017`) · score=5.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=5

5. **infodemic** ⟷ **info** (`canon_Method_00033` / `canon_Task_00009`) · score=5.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=5

6. **COVID-19 misinformation** ⟷ **COVID-19** (`canon_Other_00012` / `canon_Task_00443`) · score=5.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=5

7. **COVID-** ⟷ **non** (`canon_Method_00007` / `canon_Method_00045`) · score=4.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=4

8. **English** ⟷ **COV** (`canon_Material_00030` / `canon_Task_00017`) · score=4.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=4
