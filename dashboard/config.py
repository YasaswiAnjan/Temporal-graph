"""Central paths & constants — single source of truth."""
from pathlib import Path

CAPPRO_ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = CAPPRO_ROOT / "data_collection" / "data"
EXPORT_DIR = Path(__file__).resolve().parent / "exports"     # cached embeddings/citations

DOMAINS = {
    "NLP (ACL/arXiv)": {
        "dir": DATA_ROOT / "nlp",
        "sampled": "nlp_corpus_sampled.json",    # authoritative active corpus (2,800)
        "patterns": ["acl_anthology_{year}_sampled.json",
                     "acl_anthology_{year}.json", "arxiv_cscl_{year}.json"],
        "years": range(2018, 2025),
    },
    "COVID-19 (CS-adjacent)": {
        "dir": DATA_ROOT / "covid",
        "sampled": "covid_corpus_sampled.json",  # authoritative active corpus (1,200)
        # prefer sampled files when both exist; fall back to full
        "patterns": ["covid_harvested_{year}_sampled.json",
                     "covid_harvested_{year}.json",
                     "cord19_filtered_{year}.json"],
        "years": range(2019, 2025),
    },
}

YEARS_ALL = list(range(2018, 2025))
T_LATEST = 2024          # scoring time t
T_PREV = 2023            # t−1 for Δsim
# Reviewer C2: the dashboard must use the same rolling cutoff-local window as C6.
# VEL_WINDOW was a fixed (2022,2024) pair that leaked into the holdout.
def velocity_window(cutoff: int, k: int = 3) -> tuple[int, int]:
    """W(c) = [c-k+1, c] — matches component6/common.py::velocity_window."""
    if k < 2:
        raise ValueError(f"window length k must be >= 2, got {k}")
    return cutoff - k + 1, cutoff


# ALPHA_CHOICES is the DEMO-only set for synthetic embeddings in exports/.
# The real pipeline uses REAL_ALPHAS below; app.py's gap selector uses that set.
ALPHA_CHOICES = [0.3, 0.5, 0.7]
EMB_DIM = 128

# ── Real pipeline outputs (Components 5 & 6) ───────────────────────────
# The dashboard reads ranked gaps from the real pipeline rather than
# re-deriving them from the synthetic demo embeddings in exports/.
# These are produced by:
#   component5/04_fuse_and_rank.py  ->  COMP5_GAPS_DIR
#   component6/03_rerank.py         ->  COMP6_RERANKED_DIR
COMP5_GAPS_DIR = CAPPRO_ROOT / "component5" / "output" / "gaps"
COMP6_RERANKED_DIR = CAPPRO_ROOT / "component6" / "output" / "reranked"
COMP6_VELOCITY_DIR = CAPPRO_ROOT / "component6" / "output"

# Dashboard domain label -> pipeline domain short name used in gap filenames
DOMAIN_SHORT = {
    "NLP (ACL/arXiv)": "NLP",
    "COVID-19 (CS-adjacent)": "COVID",
}

# Years each domain actually has gap files for
DOMAIN_GAP_YEARS = {
    "NLP (ACL/arXiv)": list(range(2018, 2025)),
    "COVID-19 (CS-adjacent)": list(range(2019, 2025)),
}

# Alphas the real pipeline was run with (component5/04 ALPHAS)
REAL_ALPHAS = [0.0, 0.25, 0.5, 0.75, 1.0]

# Latest evaluated CUTOFF per domain (NOT year 2024). C6 writes per-cutoff files.
C6_LATEST_CUTOFF = {"NLP": 2023, "COVID": 2022}

# All evaluated cutoffs. Mirrors component3.CUTOFFS; used by the per-cutoff
# embedding/velocity exports and both validation tabs in app.py.
VALIDATION_CUTOFFS = {"NLP": [2021, 2022, 2023], "COVID": [2020, 2021, 2022]}

# C1 cutoff-local train views (exact canonical-ID space of C5's per-cutoff artifacts).
C1_VIEWS_DIR = CAPPRO_ROOT / "preprocessing" / "output"

# ── Component 3: retrospective validation ──────────────────────────────
# Cutoff year: gaps are scored using data from <= this year only,
# then checked against co-occurrences in publications from
# (cutoff+1)..T_LATEST to measure how many predicted gaps "materialize".
VALIDATION_CUTOFF = 2021
