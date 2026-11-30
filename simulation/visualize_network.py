"""
Generates a static visualization of the Dehradun network graph,
color-coded by congestion level (travel_time / free_flow_time ratio),
for baseline conditions and for the road-closure scenario.
"""
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

from network.dehradun_network import build_network
from simulation.traffic_sim import assign_baseline_demand, compute_travel_times, apply_scenario


def congestion_color(ratio):
    if ratio == float("inf"):
        return "black"
    if ratio < 1.15:
        return "#2ecc71"   # green - free flowing
    if ratio < 1.5:
        return "#f1c40f"   # yellow - moderate
    if ratio < 2.5:
        return "#e67e22"   # orange - heavy
    return "#e74c3c"       # red - severe


def plot_network(G, title, outfile):
    pos = nx.get_node_attributes(G, "pos")
    fig, ax = plt.subplots(figsize=(10, 7))

    for u, v, d in G.edges(data=True):
        ratio = d["travel_time_min"] / d["free_flow_time_min"] if d["free_flow_time_min"] else 1
        color = congestion_color(ratio)
        width = 5 if d["status"] == "closed" else max(1.5, min(6, d["lanes"] * 1.5))
        style = "dashed" if d["status"] == "closed" else "solid"
        x = [pos[u][0], pos[v][0]]
        y = [pos[u][1], pos[v][1]]
        ax.plot(x, y, color=color, linewidth=width, linestyle=style, zorder=1, alpha=0.85)

    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    ax.scatter(xs, ys, s=90, color="#2c3e50", zorder=2)
    for node, (x, y) in pos.items():
        ax.annotate(node.replace("_", " "), (x, y), textcoords="offset points",
                    xytext=(6, 6), fontsize=8, color="#2c3e50")

    legend_items = [
        ("Free-flowing", "#2ecc71"), ("Moderate", "#f1c40f"),
        ("Heavy", "#e67e22"), ("Severe", "#e74c3c"), ("Closed", "black"),
    ]
    for label, color in legend_items:
        ax.plot([], [], color=color, linewidth=4, label=label)
    ax.legend(loc="lower left", fontsize=8, framealpha=0.9)

    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    ax.grid(alpha=0.2)
    plt.tight_layout()
    plt.savefig(outfile, dpi=150)
    plt.close()
    print(f"Saved: {outfile}")


if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "outputs")
    os.makedirs(out_dir, exist_ok=True)

    G = build_network()
    G = assign_baseline_demand(G, base_volume_ratio=0.6)
    compute_travel_times(G)
    plot_network(G, "Baseline Peak-Hour Congestion — Dehradun Network Model",
                 os.path.join(out_dir, "network_baseline.png"))

    scenario = {
        "close_edges": [("Rajpur_Road_S", "Rajpur_Road_N")],
        "reroute_multiplier": [
            (("Ballupur_Chowk", "Sahastradhara_Rd"), 1.4),
            (("Rajpur_Road_N", "Sahastradhara_Rd"), 1.5),
        ],
    }
    G_scenario = apply_scenario(G, scenario)
    plot_network(G_scenario, "Scenario: Rajpur Road Closed (Construction) — Rerouted Congestion",
                 os.path.join(out_dir, "network_scenario_closure.png"))
