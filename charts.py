"""
NR-01 — Módulo de Gráficos
Gera todas as visualizações do diagnóstico.
"""

import io
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
import seaborn as sns

from logic import RISK_COLORS, GRAV_COLORS, RISK_ORDER, TOPICS

sns.set_theme(style="whitegrid", font="DejaVu Sans")
plt.rcParams.update({"figure.dpi": 130, "axes.titlesize": 11, "axes.labelsize": 9})


def _short_topic(topic: str) -> str:
    """Abrevia o nome do tópico para exibição em gráficos."""
    return topic.replace("Tópico ", "T").split(" - ")[0] + "\n" + " - ".join(topic.split(" - ")[1:])


def chart_risk_matrix(result_df, title="Matriz de Risco por Tópico") -> bytes:
    """Gráfico de barras horizontal colorido pelo nível de risco."""
    fig, ax = plt.subplots(figsize=(10, 6))
    topics_short = [_short_topic(t) for t in result_df["Tópico"]]
    values       = result_df["Média Gravidade"].values
    colors       = [RISK_COLORS.get(r, "#95a5a6") for r in result_df["Nível de Risco"]]

    bars = ax.barh(topics_short, values, color=colors, edgecolor="white", height=0.65)
    ax.set_xlim(0, 3.5)
    ax.axvline(1.5, color="#7f8c8d", linestyle="--", linewidth=0.8, alpha=0.6)
    ax.axvline(2.5, color="#7f8c8d", linestyle="--", linewidth=0.8, alpha=0.6)
    ax.set_xlabel("Média de Gravidade (1-3)")
    ax.set_title(title, fontweight="bold", pad=12)

    for bar, val, risk in zip(bars, values, result_df["Nível de Risco"]):
        ax.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height() / 2,
                f"{val:.2f}  [{risk}]", va="center", fontsize=8.5)

    legend_patches = [mpatches.Patch(color=c, label=l) for l, c in RISK_COLORS.items()]
    ax.legend(handles=legend_patches, loc="lower right", fontsize=8, title="Risco", title_fontsize=8)
    ax.invert_yaxis()
    fig.tight_layout()
    return _fig_to_bytes(fig)


def chart_gravity_by_sector(corrected_df, topic_map) -> bytes:
    """Heatmap de gravidade média por setor × tópico."""
    from logic import TOPIC_MAP, classify_gravity
    sectors = sorted(corrected_df["Setor"].unique())
    data = []
    for sector in sectors:
        sub = corrected_df[corrected_df["Setor"] == sector]
        row = {}
        for topic, info in topic_map.items():
            cols = [f"C_Q{(qi+1):02d}" for qi in info["questions"]]
            available = [c for c in cols if c in sub.columns]
            vals = sub[available].values.flatten()
            vals = vals[~np.isnan(vals)]
            row[topic.split(" - ")[0]] = round(float(np.mean(vals)), 2) if len(vals) > 0 else np.nan
        data.append(row)

    heat = np.array([[r.get(t.split(" - ")[0], np.nan) for t in topic_map] for r in data])
    topic_labels = [t.split(" - ")[0] for t in topic_map]

    fig, ax = plt.subplots(figsize=(14, max(5, len(sectors) * 0.65 + 2)))
    im = ax.imshow(heat, cmap="RdYlGn_r", vmin=1, vmax=3, aspect="auto")
    ax.set_xticks(range(len(topic_labels))); ax.set_xticklabels(topic_labels, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(sectors))); ax.set_yticklabels(sectors, fontsize=9)
    ax.set_title("Gravidade Média por Setor × Tópico", fontweight="bold", pad=10)

    for i in range(len(sectors)):
        for j in range(len(topic_labels)):
            val = heat[i, j]
            if not np.isnan(val):
                color = "white" if val > 2.3 else "black"
                ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=7.5, color=color)

    cb = fig.colorbar(im, ax=ax, shrink=0.7)
    cb.set_label("Média Gravidade", fontsize=8)
    fig.tight_layout()
    return _fig_to_bytes(fig)


def chart_general_gravity(corrected_df, topic_map) -> bytes:
    """Radar/spider chart da gravidade geral da empresa."""
    from logic import TOPIC_MAP
    labels = [t.split(" - ")[0] for t in topic_map]
    values = []
    for topic, info in topic_map.items():
        cols = [f"C_Q{(qi+1):02d}" for qi in info["questions"]]
        available = [c for c in cols if c in corrected_df.columns]
        vals = corrected_df[available].values.flatten()
        vals = vals[~np.isnan(vals)]
        values.append(float(np.mean(vals)) if len(vals) > 0 else 1.0)

    N = len(labels)
    angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
    values_plot = values + [values[0]]
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
    ax.fill(angles, values_plot, color="#e74c3c", alpha=0.25)
    ax.plot(angles, values_plot, color="#e74c3c", linewidth=2)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels, size=8)
    ax.set_ylim(0, 3)
    ax.set_yticks([1, 1.5, 2, 2.5, 3])
    ax.set_yticklabels(["1", "1.5", "2", "2.5", "3"], size=7, color="grey")
    ax.axhline(y=1.5, color="#2ecc71", linewidth=0.8, linestyle="--", alpha=0.6)
    ax.axhline(y=2.5, color="#e74c3c", linewidth=0.8, linestyle="--", alpha=0.6)
    ax.set_title("Gravidade Geral da Empresa — Radar por Tópico", fontweight="bold", pad=20)
    fig.tight_layout()
    return _fig_to_bytes(fig)


def chart_risk_distribution(result_df, sector_label="") -> bytes:
    """Pizza com distribuição dos níveis de risco."""
    counts = result_df["Nível de Risco"].value_counts()
    order  = [r for r in RISK_ORDER if r in counts.index]
    vals   = [counts[r] for r in order]
    colors = [RISK_COLORS[r] for r in order]

    fig, ax = plt.subplots(figsize=(6, 5))
    wedges, texts, autotexts = ax.pie(
        vals, labels=order, colors=colors, autopct="%1.0f%%",
        startangle=140, pctdistance=0.8,
        wedgeprops=dict(edgecolor="white", linewidth=2)
    )
    for t in autotexts:
        t.set_fontsize(10); t.set_color("white"); t.set_fontweight("bold")
    label = f"Distribuição do Risco — {sector_label}" if sector_label else "Distribuição do Risco Geral"
    ax.set_title(label, fontweight="bold")
    fig.tight_layout()
    return _fig_to_bytes(fig)


def chart_sector_comparison(corrected_df, topic_map) -> bytes:
    """Barras agrupadas: média geral de gravidade por setor."""
    sectors = sorted(corrected_df["Setor"].unique())
    means   = []
    for sector in sectors:
        sub  = corrected_df[corrected_df["Setor"] == sector]
        vals = []
        for topic, info in topic_map.items():
            cols = [f"C_Q{(qi+1):02d}" for qi in info["questions"]]
            available = [c for c in cols if c in sub.columns]
            vals.extend(sub[available].values.flatten().tolist())
        vals = [v for v in vals if not np.isnan(v)]
        means.append(float(np.mean(vals)) if vals else np.nan)

    colors = [GRAV_COLORS.get(
        "Alta" if m > 2.5 else ("Média" if m > 1.5 else "Baixa"), "#95a5a6"
    ) for m in means]

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(sectors, means, color=colors, edgecolor="white", width=0.6)
    ax.axhline(1.5, color="#2ecc71", linestyle="--", linewidth=1, alpha=0.7, label="Limiar Baixa/Média")
    ax.axhline(2.5, color="#e74c3c", linestyle="--", linewidth=1, alpha=0.7, label="Limiar Média/Alta")
    ax.set_ylim(0, 3.5)
    ax.set_ylabel("Média de Gravidade")
    ax.set_title("Comparação de Gravidade Geral por Setor", fontweight="bold")
    ax.tick_params(axis="x", rotation=30)
    ax.legend(fontsize=8)
    for bar, val in zip(bars, means):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.05,
                f"{val:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    fig.tight_layout()
    return _fig_to_bytes(fig)


def _fig_to_bytes(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.read()
