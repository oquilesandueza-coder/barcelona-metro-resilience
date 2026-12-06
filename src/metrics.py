import os
import networkx as nx
import pandas as pd


def load_graph(graph_path: str) -> nx.Graph:
    G = nx.read_graphml(graph_path)
    for _, _, data in G.edges(data=True):
        data["weight"] = float(data["weight"])
    for node, data in G.nodes(data=True):
        if "lat" not in data or "lon" not in data:
            print(f"⚠️ Node without coordinates: {repr(node)}")
            data["lat"] = 0.0
            data["lon"] = 0.0
        else:
            data["lat"] = float(data["lat"])
            data["lon"] = float(data["lon"])
    return G

def compute_global_metrics(G: nx.Graph) -> dict:
    is_conn = nx.is_connected(G)

    largest_cc = G.subgraph(max(nx.connected_components(G), key=len)).copy()

    return {
        "num_stations": G.number_of_nodes(),
        "num_edges": G.number_of_edges(),
        "is_connected": is_conn,
        "largest_cc_size": largest_cc.number_of_nodes(),
        "avg_shortest_path_hops": nx.average_shortest_path_length(largest_cc),
        "avg_travel_time_sec": nx.average_shortest_path_length(largest_cc, weight="weight"),
        "diameter_hops": nx.diameter(largest_cc),
        "global_efficiency": nx.global_efficiency(G),
    }


def compute_node_centralities(G: nx.Graph) -> pd.DataFrame:
    degree_raw = dict(G.degree())
    degree_cent = nx.degree_centrality(G)

    betweenness_weighted = nx.betweenness_centrality(G, weight="weight", normalized=True)

    betweenness_topo = nx.betweenness_centrality(G, weight=None, normalized=True)

    closeness_weighted = nx.closeness_centrality(G, distance="weight")

    records = []
    for node, data in G.nodes(data=True):
        # Líneas que pasan por la estación
        lines_set = set()
        for _, _, edge_data in G.edges(node, data=True):
            lines_set.update(edge_data.get("lines", "").split(","))
        lines_str = ",".join(sorted(filter(None, lines_set)))

        records.append({
            "station": node,
            "lines": lines_str,
            "lat": data["lat"],
            "lon": data["lon"],
            "degree": degree_raw[node],
            "degree_centrality": degree_cent[node],
            "betweenness_weighted": betweenness_weighted[node],
            "betweenness_topo": betweenness_topo[node],
            "closeness_weighted": closeness_weighted[node],
        })

    df = pd.DataFrame(records).sort_values("betweenness_weighted", ascending=False)
    return df


if __name__ == "__main__":
    GRAPH_PATH = r"Proj2_barcelona_metro_resilience\data\processed\bcn_metro.graphml"
    OUT_CSV = r"Proj2_barcelona_metro_resilience\data\processed\station_metrics.csv"

    G = load_graph(GRAPH_PATH)
    global_stats = compute_global_metrics(G)

    print("=== OVERALL METRICS FOR THE BARCELONA METRO ===")
    for k, v in global_stats.items():
        print(f"  {k}: {v:.4f}" if isinstance(v, float) else f"  {k}: {v}")

    df_metrics = compute_node_centralities(G)
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    df_metrics.to_csv(OUT_CSV, index=False)

    print("\n=== TOP 10 STATIONS BY BETWEENNESS CENTRALITY ===")
    print(df_metrics[["station", "lines", "degree", "betweenness_weighted"]].head(10).to_string(index=False))