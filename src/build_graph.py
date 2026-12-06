import os
import pandas as pd
import networkx as nx


def time_to_seconds(t_str: str) -> int:

    h, m, s = map(int, str(t_str).split(":"))
    return h * 3600 + m * 60 + s


def load_metro_trips(raw_dir: str) -> tuple[pd.DataFrame, dict]:
    routes = pd.read_csv(os.path.join(raw_dir, "routes.txt"), dtype={"route_id": str})
    metro_routes = routes[routes["route_type"] == 1].copy()
    
    metro_route_ids = set(metro_routes["route_id"].str.strip())
    route_names = dict(zip(metro_routes["route_id"].str.strip(), metro_routes["route_short_name"].str.strip()))

    trips = pd.read_csv(os.path.join(raw_dir, "trips.txt"), dtype={"trip_id": str, "route_id": str})
    trips["trip_id"] = trips["trip_id"].str.strip()
    trips["route_id"] = trips["route_id"].str.strip()
    
    metro_trips = trips[trips["route_id"].isin(metro_route_ids)].copy()

    subset_cols = ["route_id", "direction_id"] if "direction_id" in metro_trips.columns else ["route_id"]
    rep_trips = metro_trips.drop_duplicates(subset=subset_cols)

    return rep_trips, route_names


def unify_stations(raw_dir: str) -> tuple[pd.DataFrame, dict]:

    stops = pd.read_csv(os.path.join(raw_dir, "stops.txt"), dtype={"stop_id": str})
    stops["stop_id"] = stops["stop_id"].str.strip()
    stops["clean_name"] = stops["stop_name"].str.strip()

    station_info = (
        stops.groupby("clean_name", as_index=False)
        .agg({"stop_lat": "mean", "stop_lon": "mean"})
    )
    stop_id_to_name = dict(zip(stops["stop_id"], stops["clean_name"]))

    return station_info, stop_id_to_name


def extract_metro_edges(
    raw_dir: str,
    rep_trips: pd.DataFrame,
    route_names: dict,
    stop_id_to_name: dict,
) -> pd.DataFrame:

    rep_trip_ids = set(rep_trips["trip_id"])
    trip_to_route = dict(zip(rep_trips["trip_id"], rep_trips["route_id"]))

    chunks = [
        chunk[chunk["trip_id"].str.strip().isin(rep_trip_ids)]
        for chunk in pd.read_csv(
            os.path.join(raw_dir, "stop_times.txt"),
            dtype={"stop_id": str, "trip_id": str},
            chunksize=200_000,
        )
    ]
    st = pd.concat([c for c in chunks if not c.empty], ignore_index=True)

    st["trip_id"] = st["trip_id"].str.strip()
    st["stop_id"] = st["stop_id"].str.strip()
    st["station"] = st["stop_id"].map(stop_id_to_name)

    st = st.dropna(subset=["station"]).copy()
    st = st.sort_values(["trip_id", "stop_sequence"])

    st["arr_sec"] = st["arrival_time"].apply(time_to_seconds)
    st["dep_sec"] = st["departure_time"].apply(time_to_seconds)
    st["next_station"] = st.groupby("trip_id")["station"].shift(-1)
    st["next_arr_sec"] = st.groupby("trip_id")["arr_sec"].shift(-1)
    st["line"] = st["trip_id"].map(trip_to_route).map(route_names)

    edges_df = st.dropna(subset=["next_station"]).copy()
    edges_df = edges_df[edges_df["station"] != edges_df["next_station"]]
    edges_df["travel_time"] = (edges_df["next_arr_sec"] - edges_df["dep_sec"]).clip(lower=30)

    return edges_df[["station", "next_station", "travel_time", "line"]]


def assemble_networkx_graph(station_info: pd.DataFrame, edges_df: pd.DataFrame) -> nx.Graph:

    G = nx.Graph()

    for _, row in station_info.iterrows():
        G.add_node(
            row["clean_name"],
            lat=float(row["stop_lat"]),
            lon=float(row["stop_lon"]),
        )

    for _, row in edges_df.iterrows():
        u, v = row["station"], row["next_station"]
        w, line = float(row["travel_time"]), str(row["line"])

        if G.has_edge(u, v):
            G[u][v]["weight"] = (G[u][v]["weight"] + w) / 2.0
            lines = set(G[u][v]["lines"].split(",")) | {line}
            G[u][v]["lines"] = ",".join(sorted(lines))
        else:
            G.add_edge(u, v, weight=w, lines=line)

    G.remove_nodes_from(list(nx.isolates(G)))
    return G


def build_metro_graph(
    raw_dir: str = r"Proj2_barcelona_metro_resilience\data\raw",
    output_path: str = r"Proj2_barcelona_metro_resilience\data\processed\bcn_metro.graphml",
) -> nx.Graph:

    rep_trips, route_names = load_metro_trips(raw_dir)
    station_info, stop_id_to_name = unify_stations(raw_dir)
    edges_df = extract_metro_edges(raw_dir, rep_trips, route_names, stop_id_to_name)
    G = assemble_networkx_graph(station_info, edges_df)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    nx.write_graphml(G, output_path)

    print(f"Graph saved in {output_path}: {G.number_of_nodes()} stations and {G.number_of_edges()} lines.")
    return G


if __name__ == "__main__":
    build_metro_graph()