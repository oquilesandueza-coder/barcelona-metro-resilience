# Barcelona Metro Network Topology & Resilience Analysis (`barcelona-metro-resilience`)

A complex network science project analyzing the topological structure, bottleneck stations, and percolation robustness of the **Barcelona Metro (TMB)** network using official GTFS schedule data.

## Key Findings

* **Network Scale & Efficiency:** The TMB subway network comprises **133 connected stations** and **149 track segments** across 10 lines (`L1–L5`, `L9N/S`, `L10N/S`, `L11`), with an average shortest path of **11.43 stops** (**15.7 minutes** of in-vehicle travel time) and a diameter of **32 hops**.
* **Structural Bottlenecks:** Unlike purely radial networks centered on a single hub, Barcelona's diagonal **Line 5 (L5)** acts as the primary transversal backbone. Consequently, **Plaça de Sants** ($BC = 0.418$), **Diagonal** ($BC = 0.411$), and **Verdaguer** ($BC = 0.350$) exhibit higher weighted betweenness centrality than central hubs like *Catalunya* or *Passeig de Gràcia*, as they bridge southern/western branches (`L1`, `L9S`, `L10S`) with the urban core.
* **Robust-Yet-Fragile Behavior:**
  * **Random Failures (Monte Carlo, $n=100$):** High resilience ($R = 0.2113$). The network withstands up to **22 simultaneous random station closures (16.5%)** before the giant connected component drops below 50% of its original size.
  * **Targeted Centrality Attacks:** Extreme vulnerability ($R = 0.0684$ under adaptive betweenness removal). Removing just **6 critical bottleneck stations (4.5%)** fragments the network below the 50% connectivity threshold—more than a **3x reduction** in robustness compared to random failures.

---

## Visual Results

| Spatial Bottleneck Centrality | Percolation & Efficiency Curves |
| :---: | :---: |
| ![Metro Centrality](figures/metro_centrality.png) | ![Percolation Curve](figures/percolation_curve.png) |

---

## Project Architecture

```text
Proj2_barcelona_metro_resilience/
├── data/
│   ├── raw/                     # Official TMB GTFS files (routes, trips, stops, stop_times)
│   └── processed/
│       ├── bcn_metro.graphml    # Weighted spatial NetworkX graph
│       ├── station_metrics.csv  # Node-level degree, betweenness & closeness centralities
│       └── resilience_curves.csv# Percolation simulation results across 4 strategies
├── figures/
│   ├── metro_centrality.png     # Geographic topology & weighted betweenness map
│   └── percolation_curve.png    # Giant component & global efficiency degradation curves
├── notebooks/
│   └── exploration.ipynb        # Executive narrative notebook & interactive exploration
├── src/
│   ├── build_graph.py           # GTFS ingestion, platform unification & GraphML export
│   ├── metrics.py               # Global diagnostics & node centrality computation
│   ├── resilience.py            # Monte Carlo random failure & targeted attack simulations
│   └── visualize.py             # High-resolution TMB map & percolation plotting
├── requirements.txt
└── README.md

---

## How to Reproduce

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt

---

## Data Source & Attribution

* **Source:** [TMB Developer Portal / Open Data Barcelona](https://developer.tmb.cat/) — Official GTFS static transit feed for the Barcelona Metro network (`routes.txt`, `trips.txt`, `stops.txt`, `stop_times.txt`).
* **Scope:** Includes all TMB-operated metro lines (`L1`, `L2`, `L3`, `L4`, `L5`, `L9N`, `L9S`, `L10N`, `L10S`, `L11`). Suburban rail lines operated by FGC (`L6`, `L7`, `L8`) are excluded from this dataset.
* **License:** Open data provided by Transports Metropolitans de Barcelona (TMB) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).