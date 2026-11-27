#!/usr/bin/env python3
"""Rebuild paper Figures 3-8 from the CURRENT /sdp pipeline artifacts.

Run:  env -u PYTHONPATH /opt/anaconda3/bin/python3 figures/build_figures.py

Every value plotted is read from a file under /Users/anjan/Desktop/sdp. The exact
values used are written to figures/figure_data.json so each number is traceable.
The old 1,400/840-corpus numbers are included only where explicitly marked
"old corpus" (they are not re-runnable from the active pipeline).
"""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

C5 = "component5/output"
C6 = "component6/output"
C2 = "component2_entity_relation_extraction"


def jload(rel: str):
    p = ROOT / rel
    if not p.exists():
        raise FileNotFoundError(f"required artifact missing: {p}")
    with p.open(encoding="utf-8") as fh:
        return json.load(fh)


def pct(x: float) -> str:
    return f"{100 * x:.1f}"


def save(fig, name: str):
    path = FIG / name
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", path.relative_to(ROOT))


DATA: dict = {}

# ---------------------------------------------------------------------------
# Figure 3 - extraction backbones
# ---------------------------------------------------------------------------
def build_fig3():
    ckpt = f"{C2}/scripts/checkpoints"
    f1 = {
        "SciBERT (current)": jload(f"c2_full_bundle/{ckpt}/scibert_scierc/scierc_test_f1.json")["f1"],
        "RoBERTa": jload(f"{ckpt}/roberta_scierc/scierc_test_f1.json")["f1"],
        "PubMedBERT": jload(f"{ckpt}/pubmedbert_scierc/scierc_test_f1.json")["f1"],
    }
    f1_old_scibert = jload(f"{ckpt}/scibert_scierc/scierc_test_f1.json")["f1"]

    # current non-dominant ("typed", non-generic) share, computed from the
    # active 2,800/1,200 extraction rather than quoted from a report
    current = {}
    for dom in ("NLP", "COVID"):
        rels = jload(f"{C2}/output/{dom}_relations.json")
        method = jload(f"{C2}/output/{dom}_relation_method.json")
        assert method["method"] == "scibert_relation_finetuned", method
        counts = collections.Counter(r["relation_type"] for r in rels)
        total = sum(counts.values())
        dominant, n_dom = counts.most_common(1)[0]
        current[dom] = {
            "total": total,
            "dominant_type": dominant,
            "dominant_n": n_dom,
            "non_dominant_share_pct": round(100 * (total - n_dom) / total, 1),
            "type_counts": dict(counts),
        }

    # old-corpus typed shares from the model-comparison report on disk
    report = (ROOT / f"{C2}/reports/COMPONENT2_MODEL_COMPARISON.md").read_text(encoding="utf-8")
    old = {}
    for block in re.split(r"\n## ", report)[1:]:
        name = block.splitlines()[0].strip().strip("`").split("  ")[0]
        vals = re.findall(r"Typed-relation share \(non-generic\): \*\*([\d.]+)%\*\*", block)
        if len(vals) == 2:
            old[name] = [float(v) for v in vals]
    # spaCy baseline exists only in the supplied old paper (Table 2)
    old["spaCy baseline"] = [4.3, 2.6]

    DATA["fig3"] = {"entity_f1": f1, "scibert_f1_old_checkpoint": f1_old_scibert,
                    "current_relation_mix": current, "old_corpus_typed_share": old}

    labels = ["SciBERT\n(current)", "SciBERT\n(old ckpt)", "RoBERTa", "PubMedBERT", "spaCy\n(no score)"]
    f1vals = [f1["SciBERT (current)"], f1_old_scibert, f1["RoBERTa"], f1["PubMedBERT"], np.nan]

    fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.4))
    ax = axes[0]
    bars = ax.bar(labels, f1vals, color=["#2b6cb0", "#a0aec0", "#718096", "#718096", "#e2e8f0"],
                  edgecolor="black", linewidth=0.6)
    for b, v in zip(bars[:4], f1vals[:4]):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.012, f"{v:.4f}", ha="center", fontsize=9)
    ax.text(4, 0.02, "n/a", ha="center", fontsize=10, color="#555")
    ax.set_ylabel("Entity F1 (SciERC test, n=551 sentences)")
    ax.set_ylim(0, 0.7)
    ax.set_title("Entity F1 — SciBERT current F1 from the new bundle")
    ax.grid(axis="y", alpha=0.25)

    ax = axes[1]
    groups = ["SciBERT\ncurrent corpus", "SciBERT\nold corpus", "RoBERTa\nold corpus",
              "PubMedBERT\nold corpus", "spaCy\nold corpus"]
    nlp = [current["NLP"]["non_dominant_share_pct"], old["SciBERT"][0], old["RoBERTa"][0],
           old["PubMedBERT"][0], old["spaCy baseline"][0]]
    cov = [current["COVID"]["non_dominant_share_pct"], old["SciBERT"][1], old["RoBERTa"][1],
           old["PubMedBERT"][1], old["spaCy baseline"][1]]
    x = np.arange(len(groups)); w = 0.37
    b1 = ax.bar(x - w / 2, nlp, w, label="NLP", color="#3182ce", edgecolor="black", linewidth=0.5)
    b2 = ax.bar(x + w / 2, cov, w, label="COVID-19", color="#ed8936", edgecolor="black", linewidth=0.5,
                hatch="//")
    for bs in (b1, b2):
        for b in bs:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f"{b.get_height():.1f}",
                    ha="center", fontsize=8)
    ax.set_xticks(x, groups, fontsize=8)
    ax.set_ylabel("Non-dominant (typed) relation share, %")
    ax.set_ylim(0, 78)
    ax.set_title("Relation-type diversity — current vs old corpus")
    ax.legend(); ax.grid(axis="y", alpha=0.25)
    fig.suptitle("Figure 3 — Extraction backbones, rebuilt from current /sdp artifacts", fontsize=13, y=1.0)
    fig.text(0.5, -0.02,
             "Current shares computed from component2_entity_relation_extraction/output/*_relations.json "
             "(NLP 49,563 / COVID 14,295 relations, scibert_relation_finetuned). "
             "Hatched/old bars are the submitted 1,400/840-corpus values (COMPONENT2_MODEL_COMPARISON.md; "
             "spaCy from the supplied PDF).", ha="center", fontsize=7.5)
    save(fig, "fig3_extraction_backbones.png")


# ---------------------------------------------------------------------------
# Figure 4 - cumulative graph growth (cutoff-local, leakage-free)
# ---------------------------------------------------------------------------
def build_fig4():
    graphs = jload("component4/graph_summary.json")["graphs"]
    series = {}
    for dom, key in (("NLP", "NLP_2023"), ("COVID", "COVID_2022")):
        cy = graphs[key]["cumulative_by_year"]
        years = sorted(int(y) for y in cy)
        series[dom] = {
            "source_graph": key,
            "years": years,
            "nodes": [cy[str(y)]["nodes"] for y in years],
            "edges": [cy[str(y)]["edges"] for y in years],
        }
    DATA["fig4"] = series
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.0))
    for ax, (dom, s) in zip(axes, series.items()):
        yrs = s["years"]
        c1, c2 = "#2b6cb0", "#dd6b20"
        ax.plot(yrs, s["nodes"], "-o", color=c1, label="Nodes", linewidth=2)
        ax.plot(yrs, s["edges"], "-s", color=c2, label="Edges (cumulative)", linewidth=2)
        for yy, nn, ee in zip(yrs, s["nodes"], s["edges"]):
            ax.annotate(f"{nn:,}", (yy, nn), textcoords="offset points", xytext=(0, 8),
                        ha="center", fontsize=8, color=c1)
            ax.annotate(f"{ee:,}", (yy, ee), textcoords="offset points", xytext=(0, -13),
                        ha="center", fontsize=8, color=c2)
        ax.set_title(f"{dom} — cutoff-local cumulative graph ({s['source_graph']})")
        ax.set_xlabel("Year"); ax.set_ylabel("Count"); ax.set_xticks(yrs)
        ax.legend(); ax.grid(alpha=0.25)
    fig.suptitle("Figure 4 — Growth of the cumulative yearly knowledge graphs (current /sdp)", fontsize=13)
    fig.text(0.5, -0.02,
             "Source: component4/graph_summary.json → cumulative_by_year of the deepest cutoff-local graph "
             "(NLP_2023, COVID_2022). These are cutoff-local, leakage-free views on the 2,800/1,200 corpus; "
             "they supersede the old 1,400/840 whole-corpus series.", ha="center", fontsize=7.5)
    save(fig, "fig4_graph_growth.png")


_STATS5 = None


def c5_setting(dom: str, cutoff: int, setting: str):
    """Ablation JSON is primary; extra baselines live in statistics.json."""
    global _STATS5
    d = jload(f"{C5}/ablation_{dom}.json")[str(cutoff)]
    if setting in d:
        return d[setting]
    if _STATS5 is None:
        _STATS5 = jload(f"{C5}/statistics.json")
    return _STATS5["domains"][dom][str(cutoff)]["settings"][setting]


CUTS = {"NLP": [2021, 2022, 2023], "COVID": [2020, 2021, 2022]}


def grouped_grid(settings, title, filename, note, strict_ylim=None, lenient_ylim=None):
    """settings: list of (label, domain, cutoff->stat dict)."""
    fig, axes = plt.subplots(2, 2, figsize=(12.8, 9.0))
    stats_dump = {}
    for row, (metric, field) in enumerate((("strict (PRIMARY)", "hit_rate"),
                                           ("lenient (SECONDARY)", "lenient_hit_rate"))):
        for col, dom in enumerate(("NLP", "COVID")):
            ax = axes[row][col]
            cuts = CUTS[dom]
            x = np.arange(len(cuts)); width = 0.8 / len(settings)
            for i, (label, getter, color, hatch) in enumerate(settings):
                vals, ns, txt = [], [], []
                for c in cuts:
                    s = getter(dom, c)
                    vals.append(100 * s[field])
                    ns.append(s["n"])
                    txt.append(f"{pct(s[field])}%" if s["hits"] == 0
                               else f"{pct(s[field])}%\n({s['hits']}/{s['n']})")
                bs = ax.bar(x + (i - (len(settings) - 1) / 2) * width, vals, width,
                            label=label, color=color, hatch=hatch, edgecolor="black", linewidth=0.5)
                for b, t in zip(bs, txt):
                    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.0, t,
                            ha="center", va="bottom", fontsize=6.8)
                stats_dump.setdefault(f"{dom}_{metric}", {})[label] = {
                    str(c): {"hits": getter(dom, c)["hits"], "n": getter(dom, c)["n"],
                             "strict_pct": round(100 * getter(dom, c)["hit_rate"], 2),
                             "lenient_pct": round(100 * getter(dom, c)["lenient_hit_rate"], 2)}
                    for c in cuts}
            ax.set_xticks(x, [str(c) for c in cuts])
            ax.set_ylabel(f"Hit rate % — {metric}")
            ax.set_title(f"{dom} — {metric}")
            ax.grid(axis="y", alpha=0.25)
            ylim = (strict_ylim if row == 0 else lenient_ylim)
            if ylim: ax.set_ylim(*ylim)
            if row == 0 and col == 0: ax.legend(fontsize=7, ncol=2)
    fig.suptitle(title, fontsize=14)
    fig.text(0.5, 0.005, note, ha="center", fontsize=7.6)
    save(fig, filename)
    return stats_dump


# ---------------------------------------------------------------------------
# Figure 5 - fused alpha=0.5 vs random & co-occurrence
# ---------------------------------------------------------------------------
def build_fig5():
    settings = [
        ("Fused α=0.5", lambda d, c: c5_setting(d, c, "0.5"), "#3182ce", ""),
        ("Random (own pool)", lambda d, c: c5_setting(d, c, "random_baseline"), "#a0aec0", "\\\\"),
        ("Co-occurrence", lambda d, c: c5_setting(d, c, "cooccurrence"), "#ed8936", "//"),
    ]
    DATA["fig5"] = grouped_grid(
        settings,
        "Figure 5 — Hit rate at α=0.5 vs random and co-occurrence baselines (current /sdp)",
        "fig5_hitrate_alpha05_baselines.png",
        "Source: component5/output/ablation_{NLP,COVID}.json. Strict = both canonical IDs extracted from one "
        "post-cutoff paper (primary); lenient = token co-mention (secondary). Random n=750 pooled (≥10 seeds, "
        "own pool); co-occurrence pools are tiny (n=4–19 per cutoff) — read the hit counts in each bar label.",
        strict_ylim=(0, 22), lenient_ylim=(0, 105),
    )


# ---------------------------------------------------------------------------
# Figure 6 - velocity re-ranking
# ---------------------------------------------------------------------------
def build_fig6():
    c6 = {dom: jload(f"{C6}/ablation_velocity_{dom}.json") for dom in ("NLP", "COVID")}
    settings = [
        ("Fused α=0 (headline)", lambda d, c: c6[d][str(c)]["fused_only_alpha0"], "#2b6cb0", ""),
        ("Fused α=0.5 (control)", lambda d, c: c6[d][str(c)]["fusion_control_alpha05"], "#90cdf4", ""),
        ("Velocity corrected", lambda d, c: c6[d][str(c)]["velocity_corrected"], "#38a169", ""),
        ("Velocity legacy", lambda d, c: c6[d][str(c)]["velocity_legacy"], "#d69e2e", "//"),
        ("Random (own pool)", lambda d, c: c6[d][str(c)]["random_baseline"], "#a0aec0", "\\\\"),
    ]
    DATA["fig6"] = grouped_grid(
        settings,
        "Figure 6 — Mention/citation-velocity re-ranking vs fused ranking (current /sdp)",
        "fig6_velocity_reranking.png",
        "Source: component6/output/ablation_velocity_{NLP,COVID}.json (strict primary, lenient secondary). "
        "Corrected velocity = rolling cutoff-local W(c)=[c-2,c], K=3, P95-clamped priority; legacy = fixed "
        "2022–2024 endpoint (leaky). Citation coverage: NLP 1,806/2,800 (64.5%), COVID 931/1,194 (78.0%) — "
        "component6/output/citations/*_citation_coverage.json. Paired McNemar, corrected velocity vs fused "
        "α=0: p = 1.0 in both domains (not significant).",
        strict_ylim=(0, 22), lenient_ylim=(0, 105),
    )


# ---------------------------------------------------------------------------
# Figure 7 - alpha heatmap
# ---------------------------------------------------------------------------
def build_fig7():
    alphas = ["0.0", "0.25", "0.5", "0.75", "1.0"]
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.4))
    dump = {}
    for row, (metric, field, cmap) in enumerate((("strict (PRIMARY)", "hit_rate", "Blues"),
                                                 ("lenient (SECONDARY)", "lenient_hit_rate", "Oranges"))):
        im = None
        for col, dom in enumerate(("NLP", "COVID")):
            ax = axes[row][col]
            cuts = CUTS[dom]
            mat = np.array([[100 * c5_setting(dom, c, a)[field] for c in cuts] for a in alphas])
            im = ax.imshow(mat, cmap=cmap, vmin=0, vmax=(22 if row == 0 else 100), aspect="auto")
            ax.set_xticks(range(len(cuts)), [str(c) for c in cuts])
            ax.set_yticks(range(len(alphas)), alphas)
            for i in range(len(alphas)):
                for j in range(len(cuts)):
                    s = c5_setting(dom, cuts[j], alphas[i])
                    ax.text(j, i, f"{pct(s[field])}\n({s['hits']}/{s['n']})", ha="center", va="center",
                            fontsize=8, color="black" if mat[i, j] > (11 if row == 0 else 50) else "#333")
            ax.set_title(f"{dom} — {metric}")
            ax.set_xlabel("Cutoff year"); ax.set_ylabel("α (structural weight)")
            dump[f"{dom}_{metric}"] = {
                a: {str(c): {"hits": c5_setting(dom, c, a)["hits"], "n": c5_setting(dom, c, a)["n"],
                             "strict_pct": round(100 * c5_setting(dom, c, a)["hit_rate"], 2),
                             "lenient_pct": round(100 * c5_setting(dom, c, a)["lenient_hit_rate"], 2)}
                    for c in cuts} for a in alphas}
        fig.colorbar(im, ax=axes[row, :], fraction=0.02, pad=0.03, label="hit rate %")
    fig.suptitle("Figure 7 — Hit rate (%) by fusion weight α at each cutoff (current /sdp)", fontsize=14)
    fig.text(0.5, 0.005,
             "Source: component5/output/ablation_{NLP,COVID}.json, top-75 per cell. Strict primary, lenient "
             "secondary. Every setting draws its own candidate pool. α=0 = SPECTER-only, α=1 = Node2Vec-only.",
             ha="center", fontsize=7.8)
    DATA["fig7"] = dump
    save(fig, "fig7_alpha_heatmap.png")


# ---------------------------------------------------------------------------
# Figure 8 - alpha curves with random baseline
# ---------------------------------------------------------------------------
def build_fig8():
    alpha_labels = ["0.0", "0.25", "0.5", "0.75", "1.0"]
    alphas = [0.0, 0.25, 0.5, 0.75, 1.0]
    fig, axes = plt.subplots(2, 2, figsize=(12.4, 9.0))
    dump = {}
    for row, (metric, field) in enumerate((("strict (PRIMARY)", "hit_rate"),
                                           ("lenient (SECONDARY)", "lenient_hit_rate"))):
        for col, dom in enumerate(("NLP", "COVID")):
            ax = axes[row][col]
            colors = ["#2b6cb0", "#ed8936", "#38a169"]
            seen = {i: [] for i in range(len(alphas))}
            for k, c in enumerate(CUTS[dom]):
                vals = [100 * c5_setting(dom, c, a)[field] for a in alpha_labels]
                ax.plot(alphas, vals, "-o", color=colors[k], linewidth=2, label=f"cutoff {c}")
                for i, (a, v) in enumerate(zip(alphas, vals)):
                    # skip annotations that would overprint a near-identical value
                    if any(abs(v - u) < (1.0 if row == 0 else 2.0) for u in seen[i]):
                        continue
                    seen[i].append(v)
                    ax.annotate(f"{v:.1f}", (a, v), textcoords="offset points",
                                xytext=(0, 7 + 9 * len(seen[i])), ha="center", fontsize=7, color=colors[k])
            rand = np.mean([100 * c5_setting(dom, c, "random_baseline")[field] for c in CUTS[dom]])
            ax.axhline(rand, ls="--", color="#718096", linewidth=1.5)
            ax.text(0.02, rand + (0.8 if row == 0 else 3.0), f"random ≈{rand:.1f}% (pooled)",
                    fontsize=7.5, color="#4a5568", va="bottom")
            ax.set_xticks(alphas, ["0", "0.25", "0.5", "0.75", "1"])
            ax.set_xlabel("α (structural weight)"); ax.set_ylabel(f"Hit rate % — {metric}")
            ax.set_title(f"{dom} — {metric}")
            ax.grid(alpha=0.25)
            if row == 0 and col == 0: ax.legend(fontsize=7.5)
            yl = (0, 22) if row == 0 else (0, 105)
            ax.set_ylim(*yl)
            dump[f"{dom}_{metric}"] = {"random_baseline_mean_pct": round(float(rand), 2),
                                       "cutoffs": {str(c): [round(100 * c5_setting(dom, c, a)[field], 2)
                                                            for a in alpha_labels]
                                                   for c in CUTS[dom]}}
    fig.suptitle("Figure 8 — Hit rate vs fusion weight α (current /sdp)", fontsize=14)
    fig.text(0.5, 0.005,
             "Source: component5/output/ablation_{NLP,COVID}.json. α=0 semantic-only is the headline; "
             "α=1 structural-only. Dashed random baseline is pooled over the three cutoffs of each domain "
             "(own-pool random, n=750 per cutoff).", ha="center", fontsize=7.8)
    DATA["fig8"] = dump
    save(fig, "fig8_alpha_curves.png")


# ---------------------------------------------------------------------------
def build_pdf():
    pngs = ["fig3_extraction_backbones.png", "fig4_graph_growth.png",
            "fig5_hitrate_alpha05_baselines.png", "fig6_velocity_reranking.png",
            "fig7_alpha_heatmap.png", "fig8_alpha_curves.png"]
    out = FIG / "figures_3_8.pdf"
    with PdfPages(out) as pdf:
        cover = plt.figure(figsize=(11, 8.5))
        cover.text(0.08, 0.92, "Figures 3–8 — rebuilt from the current /sdp pipeline",
                   fontsize=20, weight="bold", va="top")
        lines = [
            "",
            "Scope: the old PDF (1,400 NLP / 840 COVID papers, lenient hit check) is superseded by the",
            "active corpus (2,800 / 1,200) with cutoff-local views, strict hits as the primary metric,",
            "and citation-weighted rolling velocity. Every plotted value is read from an artifact in",
            "/Users/anjan/Desktop/sdp; the exact values are in figures/figure_data.json.",
            "",
            "Figure 3  Extraction backbones — F1 and relation-type share",
            "Figure 4  Cumulative graph growth, cutoff-local leakage-free views",
            "Figure 5  Hit rate at α=0.5 vs random and co-occurrence",
            "Figure 6  Velocity re-ranking vs fused ranking",
            "Figure 7  Hit-rate heatmap over α × cutoff",
            "Figure 8  Hit rate vs α with random baseline",
            "",
            "Caveats: strict hits are both canonical IDs extracted from one post-cutoff paper; lenient",
            "co-mention is shown only as the comparable secondary metric. Co-occurrence pools are tiny.",
            "Citation coverage for velocity: NLP 64.5%, COVID 78.0%. Old-corpus values are marked as such.",
        ]
        cover.text(0.08, 0.87, "\n".join(lines), fontsize=11.5, va="top", family="monospace")
        cover.patch.set_alpha(0.0)
        pdf.savefig(cover); plt.close(cover)
        for name in pngs:
            img = plt.imread(FIG / name)
            h, w = img.shape[:2]
            f = plt.figure(figsize=(12, 12 * h / w))
            plt.imshow(img); plt.axis("off")
            pdf.savefig(f, bbox_inches="tight"); plt.close(f)
    print("wrote", out.relative_to(ROOT))


def main():
    build_fig3()
    build_fig4()
    build_fig5()
    build_fig6()
    build_fig7()
    build_fig8()
    with (FIG / "figure_data.json").open("w", encoding="utf-8") as fh:
        json.dump(DATA, fh, indent=2)
    print("wrote", (FIG / "figure_data.json").relative_to(ROOT))
    build_pdf()


if __name__ == "__main__":
    main()
