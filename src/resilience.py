import os
import networkx as nx
import numpy as np
import pandas as pd


def load_graph(graph_path: str) -> nx.Graph:
    G = nx.read_graphml(graph_path)
    for _, _, data in G.edges(data=True):
        data["weight"] = float(data["weight"])
    for _, data in G.nodes(data=True):
        data["lat"] = float(data["lat"])
        data["lon"] = float(data["lon"])
    return G


def measure_network_state(G: nx.Graph, initial_n: int) -> tuple[float, float]:

    if G.number_of_nodes() == 0:
        return 0.0, 0.0

    largest_cc = max(nx.connected_components(G), key=len)
    giant_fraction = len(largest_cc) / initial_n
    efficiency = nx.global_efficiency(G)
    return giant_fraction, efficiency


def simulate_removal_sequence(G_orig: nx.Graph, removal_order: list[str]) -> list[dict]:

    G = G_orig.copy()
    initial_n = G.number_of_nodes()


    giant_frac, eff = measure_network_state(G, initial_n)
    records = [{
        "step": 0,
        "fraction_removed": 0.0,
        "giant_component_fraction": giant_frac,
        "global_efficiency": eff,
        "removed_station": None,
    }]

    for step, node in enumerate(removal_order, start=1):
        if node in G:
            G.remove_node(node)
        giant_frac, eff = measure_network_state(G, initial_n)
        records.append({
            "step": step,
            "fraction_removed": step / initial_n,
            "giant_component_fraction": giant_frac,
            "global_efficiency": eff,
            "removed_station": node,
        })

    return records


def simulate_adaptive_betweenness(G_orig: nx.Graph) -> pd.DataFrame:

    G = G_orig.copy()
    initial_n = G.number_of_nodes()

    giant_frac, eff = measure_network_state(G, initial_n)
    records = [{
        "strategy": "targeted_betweenness_adaptive",
        "step": 0,
        "fraction_removed": 0.0,
        "giant_component_fraction": giant_frac,
        "global_efficiency": eff,
        "removed_station": None,
    }]

    for step in range(1, initial_n + 1):
        if G.number_of_edges() > 0:
            bc = nx.betweenness_centrality(G, weight="weight", normalized=True)
            target = max(bc, key=bc.get)
        else:

            target = next(iter(G.nodes()))

        G.remove_node(target)
        giant_frac, eff = measure_network_state(G, initial_n)
        records.append({
            "strategy": "targeted_betweenness_adaptive",
            "step": step,
            "fraction_removed": step / initial_n,
            "giant_component_fraction": giant_frac,
            "global_efficiency": eff,
            "removed_station": target,
        })

    return pd.DataFrame(records)


def simulate_random_failures(
    G_orig: nx.Graph, n_runs: int = 100, seed: int = 42
) -> pd.DataFrame:

    rng = np.random.default_rng(seed)
    nodes = list(G_orig.nodes())
    initial_n = len(nodes)

    giant_matrix = np.zeros((n_runs, initial_n + 1))
    eff_matrix = np.zeros((n_runs, initial_n + 1))

    for run in range(n_runs):
        shuffled_nodes = list(rng.permutation(nodes))
        run_records = simulate_removal_sequence(G_orig, shuffled_nodes)
        for idx, rec in enumerate(run_records):
            giant_matrix[run, idx] = rec["giant_component_fraction"]
            eff_matrix[run, idx] = rec["global_efficiency"]

    steps = np.arange(initial_n + 1)
    return pd.DataFrame({
        "strategy": "random_failure",
        "step": steps,
        "fraction_removed": steps / initial_n,
        "giant_component_fraction": giant_matrix.mean(axis=0),
        "giant_component_std": giant_matrix.std(axis=0),
        "global_efficiency": eff_matrix.mean(axis=0),
        "global_efficiency_std": eff_matrix.std(axis=0),
        "removed_station": None,
    })


def run_resilience_experiments(
    graph_path: str, metrics_csv_path: str, out_csv_path: str, n_random_runs: int = 100
) -> pd.DataFrame:
    G = load_graph(graph_path)
    df_metrics = pd.read_csv(metrics_csv_path)


    print(f"Simulating random failures ({n_random_runs} Monte Carlo iterations)...")
    df_random = simulate_random_failures(G, n_runs=n_random_runs)


    print("Simulating targeted attack based on Betweenness (static)...")
    bc_order = df_metrics.sort_values("betweenness_weighted", ascending=False)["station"].tolist()
    df_bc_static = pd.DataFrame(simulate_removal_sequence(G, bc_order))
    df_bc_static["strategy"] = "targeted_betweenness_static"


    print("Simulating an adaptive targeted attack based on Betweenness (recalculated)...")
    df_bc_adaptive = simulate_adaptive_betweenness(G)


    print("Simulating targeted attack based on Degree...")
    deg_order = df_metrics.sort_values(
        ["degree", "betweenness_weighted"], ascending=[False, False]
    )["station"].tolist()
    df_deg = pd.DataFrame(simulate_removal_sequence(G, deg_order))
    df_deg["strategy"] = "targeted_degree"


    results = pd.concat([df_random, df_bc_static, df_bc_adaptive, df_deg], ignore_index=True)
    os.makedirs(os.path.dirname(out_csv_path), exist_ok=True)
    results.to_csv(out_csv_path, index=False)
    return results


def print_robustness_summary(df_results: pd.DataFrame) -> None:

    print("\n=== SUMMARY OF RESILIENCE (R-INDEX AND CRITICAL THRESHOLD < 50% RED) ===")
    for strategy, group in df_results.groupby("strategy"):
        group = group.sort_values("fraction_removed")

        r_index = np.trapezoid(group["giant_component_fraction"], group["fraction_removed"])

        collapsed = group[group["giant_component_fraction"] < 0.50]
        crit_frac = collapsed.iloc[0]["fraction_removed"] if not collapsed.empty else 1.0
        crit_steps = int(collapsed.iloc[0]["step"]) if not collapsed.empty else len(group)

        print(
            f"  {strategy:<30} | R-index: {r_index:.4f} | "
            f"Collapse (<50%): {crit_frac*100:5.1f}% ({crit_steps} stations)"
        )


if __name__ == "__main__":
    GRAPH_PATH = "Proj2_barcelona_metro_resilience/data/processed/bcn_metro.graphml"
    METRICS_CSV = "Proj2_barcelona_metro_resilience/data/processed/station_metrics.csv"
    OUT_CSV = "Proj2_barcelona_metro_resilience/data/processed/resilience_curves.csv"

    df_res = run_resilience_experiments(
        graph_path=GRAPH_PATH,
        metrics_csv_path=METRICS_CSV,
        out_csv_path=OUT_CSV,
        n_random_runs=100,
    )
    print_robustness_summary(df_res)