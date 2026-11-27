"""Reads the actual data_collection JSON outputs.

Expected paper-record schema (tolerant of missing keys):
{
  "paper_id": "...",        # or "id" / falls back to title hash
  "title": "...",
  "abstract": "...",
  "year": 2021,
  "authors": [...],         # optional
  "citation_count": 42      # optional; else fetched from exports/citations.csv
}
"""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

import config


def _norm_record(rec: dict, default_year: int) -> dict | None:
    abstract = rec.get("abstract") or rec.get("abstractText") or ""
    if len(str(abstract).strip()) < 40:
        return None                      # skip records without usable abstracts
    pid = (rec.get("paper_id") or rec.get("id") or rec.get("anthology_id")
           or hashlib.md5(str(rec.get("title", "")).encode()).hexdigest()[:16])
    return {
        "paper_id": pid,
        "title": rec.get("title", ""),
        "abstract": abstract,
        "year": int(rec.get("year") or default_year),
        "citation_count": int(rec.get("citation_count")
                              or rec.get("citationCount") or 0),
    }


def load_papers(domain_key: str) -> pd.DataFrame:
    """Load the active sampled corpus for a domain (2,800 NLP / 1,200 COVID).

    Falls back to merging per-year JSON files only when the consolidated sampled
    corpus is absent, so the overview never silently reports the harvesting pool.
    """
    cfg = config.DOMAINS[domain_key]
    sampled = cfg["dir"] / cfg["sampled"]
    paths = [sampled] if sampled.exists() else [
        cfg["dir"] / pattern.format(year=year)
        for year in cfg["years"] for pattern in cfg["patterns"]
    ]
    rows = []
    for path in paths:
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):                       # {"papers": [...]} wrapper
            data = data.get("papers", [])
        for rec in data:
            r = _norm_record(rec, cfg["years"][0])  # records carry their own year
            if r:
                rows.append(r)
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.drop_duplicates(subset="paper_id").reset_index(drop=True)
    return df


def load_citation_history(domain_key: str) -> pd.DataFrame:
    """entity_id, year, citations — produced by Component 6 / S2 dump.
    Falls back to paper-level citation counts mapped through entity links."""
    p = config.EXPORT_DIR / f"citations_{domain_key.split()[0].lower()}.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def load_entity_embeddings(domain_key: str, cutoff: int | None = None):
    """Return {channel: {year: DataFrame indexed by entity_id}}.

    Reads the C5 cutoff-local artifacts exported by export_real_embeddings.py:
        exports/node2vec_{short}_cutoff{c}_{year}.csv
        exports/specter2_{short}_cutoff{c}.csv
    Semantic vectors are time-independent, so the single per-cutoff file is
    replicated across every structural year available at that cutoff.
    Defaults to the latest evaluated cutoff for the domain.
    """
    short = config.DOMAIN_SHORT.get(domain_key)
    if not short:
        return {"node2vec": {}, "specter2": {}}
    cutoff = cutoff or config.C6_LATEST_CUTOFF[short]
    file_short = domain_key.split()[0].lower()   # nlp / covid-19

    structural: dict[int, pd.DataFrame] = {}
    for path in sorted(config.EXPORT_DIR.glob(
            f"node2vec_{file_short}_cutoff{cutoff}_*.csv")):
        year = int(path.stem.rsplit("_", 1)[1])
        structural[year] = pd.read_csv(path).set_index("entity_id")

    semantic: dict[int, pd.DataFrame] = {}
    sem_path = config.EXPORT_DIR / f"specter2_{file_short}_cutoff{cutoff}.csv"
    if sem_path.exists():
        frame = pd.read_csv(sem_path).set_index("entity_id")
        semantic = {year: frame for year in structural}
    return {"node2vec": structural, "specter2": semantic}


def load_cutoff_entities(domain_key: str, cutoff: int) -> pd.DataFrame:
    """Entity labels for the exact C5 cutoff-local canonical-ID space.

    The whole-corpus entities CSV does not label every cutoff-local ID, so the
    demo validation path reads the matching C1 train view instead.
    """
    short = config.DOMAIN_SHORT.get(domain_key)
    cols = ["entity_id", "label", "type", "first_year"]
    if not short:
        return pd.DataFrame(columns=cols)
    path = (config.C1_VIEWS_DIR / f"{short}_{cutoff}_train"
            / f"{short}_entities.json")
    if not path.exists():
        return pd.DataFrame(columns=cols)

    groups: dict[str, list[dict]] = defaultdict(list)
    for rec in json.loads(path.read_text(encoding="utf-8")):
        cid = rec.get("canonical_id")
        if cid:
            groups[cid].append(rec)

    rows = []
    for cid, recs in groups.items():
        surfaces = Counter(str(r.get("surface_form")) for r in recs
                           if r.get("surface_form"))
        types = Counter(r.get("type") or "Other" for r in recs)
        years = [int(r["year"]) for r in recs if r.get("year")]
        rows.append({
            "entity_id": cid,
            "label": surfaces.most_common(1)[0][0] if surfaces else cid,
            "type": types.most_common(1)[0][0],
            "first_year": min(years) if years else 0,
        })
    return pd.DataFrame(rows, columns=cols)


def load_entities(domain_key: str) -> pd.DataFrame | None:
    """Component 4 output: entity_id, label, type, first_year."""
    p = config.EXPORT_DIR / f"entities_{domain_key.split()[0].lower()}.csv"
    return pd.read_csv(p) if p.exists() else None


def load_edges(domain_key: str) -> pd.DataFrame | None:
    """Component 4 output triples: source, relation, target, first_observed."""
    p = config.EXPORT_DIR / f"edges_{domain_key.split()[0].lower()}.csv"
    return pd.read_csv(p) if p.exists() else None


# ── Real pipeline gaps (Components 5 & 6) ──────────────────────────────────
# These are the authoritative ranked gap lists: real Node2Vec + SPECTER
# embeddings, FAISS retrieval, real entity names. The demo embeddings in
# exports/ are synthetic (np.random.randn) and are NOT used here.

GAP_COLUMNS = [
    "entity_a", "entity_b", "surface_form_a", "surface_form_b",
    "structural_score", "semantic_score", "fused_score", "alpha", "year",
]


def _alpha_str(alpha: float) -> str:
    """Match the filename convention in component5/04: 0.5 -> '0.5', 0.0 -> '0'."""
    return f"{alpha:.2f}".rstrip("0").rstrip(".")


def available_gap_years(domain_key: str) -> list[int]:
    """Years that actually have a gap file on disk for this domain + alpha."""
    short = config.DOMAIN_SHORT.get(domain_key)
    if not short:
        return []
    out = []
    for y in config.DOMAIN_GAP_YEARS.get(domain_key, []):
        if _gap_path(short, y, 0.5, reranked=False).exists():
            out.append(y)
    return out


def _gap_path(short: str, year: int, alpha: float, reranked: bool) -> Path:
    base = config.COMP6_RERANKED_DIR if reranked else config.COMP5_GAPS_DIR
    return base / f"{short}_{year}_alpha{_alpha_str(alpha)}.json"


def load_real_gaps(domain_key: str, year: int, alpha: float,
                   reranked: bool = False) -> pd.DataFrame | None:
    """Load ranked candidate gaps from the real pipeline (Component 5 or 6).

    Component 5 files carry the FAISS fused ranking. Component 6 files add
    vel_u / vel_v / priority from mention- or citation-velocity re-ranking.
    Returns None if the file does not exist.
    """
    short = config.DOMAIN_SHORT.get(domain_key)
    if not short:
        return None
    path = _gap_path(short, year, alpha, reranked)
    if not path.exists():
        return None
    try:
        records = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    if not records:
        return pd.DataFrame(columns=GAP_COLUMNS)
    df = pd.DataFrame(records)
    for col in GAP_COLUMNS:
        if col not in df.columns:
            df[col] = None
    # Stable display ordering: fused ranking for C5, priority for C6.
    sort_col = "priority" if (reranked and "priority" in df.columns) else "fused_score"
    df = df.sort_values(sort_col, ascending=False).reset_index(drop=True)
    return df


def load_entity_velocity(domain_key: str) -> tuple[pd.DataFrame | None, str]:
    """canonical_id -> velocity, from component6/02_entity_velocity.py.

    The file nests the actual values under a "velocities" key alongside
    metadata (vel_window, path). Returns (DataFrame, path_label) where
    path_label is 'mention' or 'api'; (None, 'unknown') if unavailable.
    """
    short = config.DOMAIN_SHORT.get(domain_key)   # already uppercase: NLP / COVID
    if not short:
        return None, "unknown"
    cutoff = config.C6_LATEST_CUTOFF.get(short)
    if cutoff is None:
        return None, "unknown"
    path = config.COMP6_VELOCITY_DIR / f"entity_velocity_{short}_cutoff{cutoff}.json"
    if not path.exists():
        return None, "unknown"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None, "unknown"
    if not isinstance(data, dict):
        return None, "unknown"

    meta = data.get("metadata", {})
    label = str(meta.get("citation_path", data.get("path", ""))).lower()
    path_label = "api" if "api" in label and "fallback" not in label else "mention"

    values = data.get("velocities")
    if not isinstance(values, dict):
        # Older/flat shape: {canonical_id: velocity}
        values = {k: v for k, v in data.items() if isinstance(v, (int, float))}
    rows = [{"canonical_id": k, "velocity": v} for k, v in values.items()
            if isinstance(v, (int, float))]
    return (pd.DataFrame(rows) if rows else None), path_label
