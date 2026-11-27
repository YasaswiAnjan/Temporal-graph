# Component 3 — Retrospective Validation: NLP (ACL/arXiv)

**Cutoff year:** 2022  
**Post-cutoff window:** 2023–2024  
**Data source:** `cutoff_local_views` (leakage-free)  
**Scoring:** `cooccurrence`  

## Dataset

| Metric | Value |
|---|---:|
| Entities considered (cutoff train) | 17,556 |
| Relations considered (cutoff train) | 33,953 |
| Papers total | 2,800 |
| Papers pre-cutoff (≤2022) | 2,000 |
| Papers post-cutoff (>2022) | 800 |
| Test entities mapped to train IDs | 43.53% |

## Results (n = 75, Wilson 95% CI)

| Hit definition | Hits / n | Hit rate [95% CI] |
|---|---:|---|
| **Strict (primary)** | 68/75 | **90.67% [81.97%, 95.41%]** |
| Strict-rel (typed relation) | 11/75 | 14.67% [8.39%, 24.38%] |
| Lenient (Eq. 18 tokens) | 41/75 | 54.67% [43.45%, 65.43%] |

Wall-clock: 0.7 s  
Note: title only (cutoff views omit abstracts).

## Top strict hits (reappeared post-cutoff)

1. **models** ⟷ **language models** (`canon_Other_00002` / `canon_Task_00016`) · score=37.0000
   - strict=True · strict_rel=True · lenient=True · pre-cutoff co-occurrences=37

2. **models** ⟷ **they** (`canon_Other_00002` / `canon_Other_00015`) · score=28.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=28

3. **it** ⟷ **framework** (`canon_Other_00005` / `canon_Other_00012`) · score=25.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=25

4. **task** ⟷ **tasks** (`canon_Metric_00095` / `canon_Other_00008`) · score=22.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=22

5. **methods** ⟷ **approaches** (`canon_Other_00006` / `canon_Other_00010`) · score=22.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=22

6. **neural models** ⟷ **models** (`canon_Method_00004` / `canon_Other_00002`) · score=21.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=21

7. **model** ⟷ **Neural Machine Translation** (`canon_Metric_00022` / `canon_Task_00003`) · score=21.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=21

8. **methods** ⟷ **framework** (`canon_Other_00006` / `canon_Other_00012`) · score=21.0000
   - strict=True · strict_rel=False · lenient=True · pre-cutoff co-occurrences=21

9. **methods** ⟷ **language models** (`canon_Other_00006` / `canon_Task_00016`) · score=20.0000
   - strict=True · strict_rel=True · lenient=True · pre-cutoff co-occurrences=20

10. **BERT** ⟷ **models** (`canon_Metric_00503` / `canon_Other_00002`) · score=20.0000
   - strict=True · strict_rel=False · lenient=False · pre-cutoff co-occurrences=20

## Top strict misses

1. **sequence-to-sequence model** ⟷ **model** (`canon_Method_00043` / `canon_Metric_00022`) · score=21.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=21

2. **model** ⟷ **knowledge graph** (`canon_Metric_00022` / `canon_Other_00051`) · score=15.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=15

3. **neural models** ⟷ **approach** (`canon_Method_00004` / `canon_Other_00004`) · score=13.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=13

4. **Transformer-based models** ⟷ **models** (`canon_Method_00063` / `canon_Other_00002`) · score=13.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=13

5. **NLP tasks** ⟷ **approach** (`canon_Material_02107` / `canon_Other_00004`) · score=11.0000
   - strict=False · strict_rel=False · lenient=False · pre-cutoff co-occurrences=11

6. **attention mechanism** ⟷ **attention** (`canon_Method_00012` / `canon_Other_00033`) · score=10.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=10

7. **BERT** ⟷ **natural language processing** (`canon_Metric_00503` / `canon_Task_00006`) · score=10.0000
   - strict=False · strict_rel=False · lenient=True · pre-cutoff co-occurrences=10
