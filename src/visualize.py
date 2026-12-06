import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.lines as mlines
import networkx as nx
import numpy as np
import pandas as pd

TMB_LINE_COLORS = {
    "L1": "#E20613",
    "L2": "#9B368E",
    "L3": "#009A44",
    "L4": "#FBB800",
    "L5": "#0072CE",
    "L9N": "#F39200",
    "L9S": "#F39200",
    "L10N": "#00A3E0",
    "L10S": "#00A3E0",
    "L11": "#97D700",
}

CUSTOM_OFFSETS = {
        "Plaça de Sants": (-88, -12),
        "Diagonal": (10, -4),
        "Verdaguer": (10, 4),
        "Sants Estació": (-85, 6),
        "Hospital Clínic": (-95, 4),
        "Torrassa": (-65, -14),
        "Entença": (-65, 6),
        "Mercat Nou": (10, -8),
        "Santa Eulàlia": (10, -10),
        "La Sagrera": (10, 4),
    }

def load_graph(graph_path: str) -> nx.Graph:
    G = nx.read_graphml(graph_path)
    for _, _, data in G.edges(data=True):
        data["weight"] = float(data["weight"])
    for _, data in G.nodes(data=True):
        data["lat"] = float(data["lat"])
        data["lon"] = float(data["lon"])
    return G


def plot_metro_centrality(
    G: nx.Graph, metrics_df: pd.DataFrame, out_path: str, top_n_labels: int = 10
) -> None:
    fig, ax = plt.subplots(figsize=(13, 10))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#F8F9FA")

    drawn_lines = set()
    for u, v, data in G.edges(data=True):
        x1, y1 = G.nodes[u]["lon"], G.nodes[u]["lat"]
        x2, y2 = G.nodes[v]["lon"], G.nodes[v]["lat"]

        lines = [l.strip() for l in data.get("lines", "").split(",") if l.strip()]
        drawn_lines.update(lines)

        dx, dy = x2 - x1, y2 - y1
        length = np.hypot(dx, dy) or 1.0
        nx_perp, ny_perp = -dy / length, dx / length
        offset_step = 0.00045

        for idx, line in enumerate(lines):
            shift = (idx - (len(lines) - 1) / 2.0) * offset_step
            color = TMB_LINE_COLORS.get(line, "#7F8C8D")
            ax.plot(
                [x1 + nx_perp * shift, x2 + nx_perp * shift],
                [y1 + ny_perp * shift, y2 + ny_perp * shift],
                color=color,
                linewidth=2.3,
                alpha=0.85,
                zorder=2,
            )

    bc_map = dict(zip(metrics_df["station"], metrics_df["betweenness_weighted"]))
    nodes = list(G.nodes())
    lons = [G.nodes[n]["lon"] for n in nodes]
    lats = [G.nodes[n]["lat"] for n in nodes]
    bc_vals = np.array([bc_map.get(n, 0.0) for n in nodes])
    sizes = 35 + (bc_vals / (bc_vals.max() or 1.0)) * 285

    scatter = ax.scatter(
        lons,
        lats,
        s=sizes,
        c=bc_vals,
        cmap="YlOrRd",
        edgecolors="#1F2937",
        linewidths=0.9,
        zorder=4,
    )

    cbar = plt.colorbar(scatter, ax=ax, fraction=0.03, pad=0.02)
    cbar.set_label("Weighted Betweenness Centrality", fontsize=10, fontweight="bold")

    top_stations = metrics_df.sort_values("betweenness_weighted", ascending=False).head(top_n_labels)
    for rank, (_, row) in enumerate(top_stations.iterrows(), start=1):
        st = row["station"]
        if st not in G:
            continue
        x, y = G.nodes[st]["lon"], G.nodes[st]["lat"]
        dx_pt, dy_pt = CUSTOM_OFFSETS.get(st, (6, 6))
        ax.annotate(
            f"{rank}. {st}",
            xy=(x, y),
            xytext=(dx_pt, dy_pt),
            textcoords="offset points",
            fontsize=8.2,
            fontweight="bold",
            color="#111827",
            arrowprops=dict(arrowstyle="-", color="#6B7280", lw=0.7),
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#D1D5DB", alpha=0.92),
            zorder=5,
        )

    ordered_lines = [l for l in TMB_LINE_COLORS if l in drawn_lines]
    legend_handles = [
        mlines.Line2D([], [], color=TMB_LINE_COLORS[l], linewidth=3, label=l)
        for l in ordered_lines
    ]
    ax.legend(
        handles=legend_handles,
        title="TMB Metro Lines",
        loc="lower right",
        frameon=True,
        facecolor="white",
        edgecolor="#D1D5DB",
        ncol=2,
        fontsize=8.5,
        title_fontsize=9,
    )

    ax.set_title(

        fontsize=14,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Longitude (°E)", fontsize=10)
    ax.set_ylabel("Latitude (°N)", fontsize=10)
    ax.set_aspect(1.0 / np.cos(np.radians(41.38)))
    ax.grid(True, linestyle="--", alpha=0.35, color="#9CA3AF")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Mapa guardado en: {out_path}")


def plot_percolation_curves(resilience_df: pd.DataFrame, out_path: str) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(15, 6), sharex=True)
    fig.patch.set_facecolor("white")

    styles = {
        "random_failure": {
            "label": "Random Failure (Monte Carlo, n=100)",
            "color": "#2563EB",
            "ls": "-",
            "lw": 2.4,
        },
        "targeted_degree": {
            "label": "Targeted Attack: Degree",
            "color": "#F59E0B",
            "ls": "--",
            "lw": 2.2,
        },
        "targeted_betweenness_static": {
            "label": "Targeted Attack: Betweenness (Static)",
            "color": "#EA580C",
            "ls": "-.",
            "lw": 2.2,
        },
        "targeted_betweenness_adaptive": {
            "label": "Targeted Attack: Betweenness (Adaptive)",
            "color": "#DC2626",
            "ls": "-",
            "lw": 2.5,
        },
    }

    metrics_cfg = [
        (
            axes[0],
            "giant_component_fraction",
            "giant_component_std",
            "Relative Giant Component Size ($S / N_0$)",
            "Structural Integrity (Connectedness)",
        ),
        (
            axes[1],
            "global_efficiency",
            "global_efficiency_std",
            "Global Network Efficiency ($E_{glob}$)",
            "Routing Efficiency Degradation",
        ),
    ]

    for ax, col_mean, col_std, ylabel, title in metrics_cfg:
        ax.set_facecolor("#F9FAFB")

        for strategy, cfg in styles.items():
            sub = resilience_df[resilience_df["strategy"] == strategy].sort_values("fraction_removed")
            if sub.empty:
                continue

            x = sub["fraction_removed"].values * 100
            y = sub[col_mean].values

            r_val = np.trapezoid(y, sub["fraction_removed"].values)
            legend_label = f"{cfg['label']} [R={r_val:.3f}]" if col_mean == "giant_component_fraction" else cfg["label"]

            ax.plot(
                x,
                y,
                label=legend_label,
                color=cfg["color"],
                linestyle=cfg["ls"],
                linewidth=cfg["lw"],
            )

            if strategy == "random_failure" and col_std in sub.columns:
                std = sub[col_std].fillna(0).values
                ax.fill_between(
                    x,
                    np.clip(y - std, 0, None),
                    y + std,
                    color=cfg["color"],
                    alpha=0.16,
                )

        if col_mean == "giant_component_fraction":
            ax.axhline(0.5, color="#4B5563", linestyle=":", linewidth=1.3, label="50% Collapse Threshold")

        ax.set_title(title, fontsize=12, fontweight="bold", pad=10)
        ax.set_xlabel("Fraction of Removed Stations (%)", fontsize=10.5)
        ax.set_ylabel(ylabel, fontsize=10.5)
        ax.set_xlim(0, 100)
        ax.set_ylim(0, None)
        ax.grid(True, linestyle="--", alpha=0.4, color="#9CA3AF")
        ax.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="white", edgecolor="#D1D5DB")

    fig.suptitle(

        fontsize=14,
        fontweight="bold",
        y=1.02,
    )

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Percolation curve saved to: {out_path}")


if __name__ == "__main__":
    GRAPH_PATH = "Proj2_barcelona_metro_resilience/data/processed/bcn_metro.graphml"
    METRICS_CSV = "Proj2_barcelona_metro_resilience/data/processed/station_metrics.csv"
    RESILIENCE_CSV = "Proj2_barcelona_metro_resilience/data/processed/resilience_curves.csv"

    G = load_graph(GRAPH_PATH)
    df_metrics = pd.read_csv(METRICS_CSV)
    df_resilience = pd.read_csv(RESILIENCE_CSV)

    plot_metro_centrality(G, df_metrics, "Proj2_barcelona_metro_resilience/figures/metro_centrality.png", top_n_labels=10)
    plot_percolation_curves(df_resilience, "Proj2_barcelona_metro_resilience/figures/percolation_curve.png")